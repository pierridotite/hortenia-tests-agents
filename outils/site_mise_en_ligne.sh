#!/usr/bin/env bash
# Mise en ligne du site (dépôt privé Hortenia-site, projet Netlify « hortenia ») construite sur
# la machine gratuite de ce dépôt public, puis envoyée à Netlify par sa CLI : aucune minute de
# build Netlify ni aucune minute Actions du dépôt privé.
#
# Deux temps, appelés par .github/workflows/site-mise-en-ligne.yml :
#   bash outils/site_mise_en_ligne.sh decider   commit à envoyer, ou rien à faire
#   bash outils/site_mise_en_ligne.sh envoyer   construction et brouillon, vérifications du
#                                               brouillon, puis construction et production
#
# Variables : SITE_REPO_TOKEN (lecture du dépôt du site), NETLIFY_AUTH_TOKEN (jeton personnel
# Netlify), REF (branche du site, main par défaut), FORCER et BROUILLON (oui ou non), EVENEMENT
# (schedule ou workflow_dispatch).
#
# Tout ce que sortent git, npm, la construction et la CLI Netlify va dans
# resultats/site-mise-en-ligne.log, chiffré ensuite par outils/chiffrer.sh. Le journal public ne
# reçoit que les phrases de dire() : OK ou ÉCHEC, une étape, des nombres, le commit en 7 signes.
#
# La CLI construit et envoie dans la même commande : l'extension Next.js de Netlify range le
# dossier publié pendant la construction et le remet en place à la fin, si bien qu'un envoi
# lancé après coup (« --no-build ») partirait avec le mauvais dossier. D'où deux constructions,
# une pour le brouillon, une pour la production.
set -uo pipefail

ETAPE=${1:?decider ou envoyer}
ICI=$(pwd)
RESUME=${GITHUB_STEP_SUMMARY:-/dev/null}
SORTIES=${GITHUB_OUTPUT:-/dev/null}
mkdir -p resultats
LOG="$ICI/resultats/site-mise-en-ligne.log"
touch "$LOG"
BASE=${RUNNER_TEMP:-/tmp}
ETAT="$BASE/mise-en-ligne"
SITE_DIR="$BASE/site"
mkdir -p "$ETAT"

DEPOT=pierridotite/Hortenia-site
PROJET=hortenia
PROD_URL=https://vernelia.com
CLI_VERSION=27.22.0
AGENT="site-mise-en-ligne/1.0"
REF=${REF:-main}
FORCER=${FORCER:-non}
BROUILLON=${BROUILLON:-non}
EVENEMENT=${EVENEMENT:-workflow_dispatch}
export NEXT_TELEMETRY_DISABLED=1

dire() { builtin echo "$1"; builtin echo "$1" >> "$RESUME"; }
noter() { builtin echo "== $1 ($(date -u +%FT%TZ))" >> "$LOG"; }
echec() { dire "Mise en ligne : ÉCHEC à l'étape « $1 » (détail dans le journal chiffré)"; exit 1; }

# Appels d'API : la réponse va dans un fichier, jamais dans le journal public.
netlify_api() { curl -sS --fail --max-time 60 -A "$AGENT" -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" -o "$2" "https://api.netlify.com/api/v1/$1" 2>> "$LOG"; }
github_api() { curl -sS --fail --max-time 60 -A "$AGENT" -H "Authorization: Bearer $SITE_REPO_TOKEN" -H "Accept: application/vnd.github+json" -o "$2" "https://api.github.com/repos/$DEPOT/$1" 2>> "$LOG"; }
code_http() { curl -sS -o /dev/null -w "%{http_code}" --max-time 90 -A "$AGENT" "$1" 2>> "$LOG" || true; }
champ() { node -e 'const o=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));const v=process.argv[2].split(".").reduce((a,k)=>a==null?a:a[k],o);process.stdout.write(v==null?"":String(v))' "$1" "$2" 2>> "$LOG"; }

# Une branche seulement (pas un commit ni une étiquette), avec des signes simples.
if ! [[ "$REF" =~ ^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$ ]]; then
  dire "Mise en ligne : ÉCHEC (nom de branche refusé)"; exit 1
fi
PRODUCTION=non
if [ "$REF" = main ] && [ "$BROUILLON" != oui ]; then PRODUCTION=oui; fi

decider() {
  : > "$LOG"
  noter "décision (ref $REF, forcer $FORCER, brouillon $BROUILLON)"

  # Projet Netlify : identifiant et déploiement publié.
  netlify_api "sites?name=$PROJET&filter=all&per_page=100" "$ETAT/sites.json" || echec "lecture du projet Netlify (jeton ?)"
  SITE_ID=$(node -e 'const l=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));const s=l.find(x=>x.name===process.argv[2]);process.stdout.write(s?s.id:"")' "$ETAT/sites.json" "$PROJET" 2>> "$LOG")
  [ -n "$SITE_ID" ] || echec "lecture du projet Netlify (projet introuvable)"
  netlify_api "sites/$SITE_ID" "$ETAT/site.json" || echec "lecture du projet Netlify"
  PROD_REF=$(champ "$ETAT/site.json" published_deploy.commit_ref)
  PROD_TITRE=$(champ "$ETAT/site.json" published_deploy.title)
  if [ -z "$PROD_REF$PROD_TITRE" ] && netlify_api "sites/$SITE_ID/deploys?production=true&state=ready&per_page=1" "$ETAT/deploys.json"; then
    PROD_REF=$(champ "$ETAT/deploys.json" 0.commit_ref)
    PROD_TITRE=$(champ "$ETAT/deploys.json" 0.title)
  fi
  PROD_SHA=""
  if [[ "$PROD_REF" =~ ^[0-9a-f]{40}$ ]]; then PROD_SHA=$PROD_REF; fi
  if [ -z "$PROD_SHA" ] && [[ "$PROD_TITRE" =~ main@([0-9a-f]{40}) ]]; then PROD_SHA=${BASH_REMATCH[1]}; fi

  # Dernier commit de la branche du site.
  github_api "git/ref/heads/$REF" "$ETAT/ref.json" || echec "lecture de la branche du site (jeton SITE_REPO_TOKEN ?)"
  SHA=$(champ "$ETAT/ref.json" object.sha)
  [[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || echec "lecture de la branche du site"
  noter "projet $SITE_ID, production ${PROD_SHA:-inconnue}, branche $SHA"

  A_FAIRE=oui
  if [ "$EVENEMENT" = schedule ] && [ -z "$PROD_SHA" ]; then
    # Passage automatique : sans savoir ce que porte la production, ne rien envoyer (pas de boucle).
    A_FAIRE=non
    dire "Mise en ligne : rien envoyé, commit de la production inconnu (lancer à la main)"
  elif [ "$PRODUCTION" = oui ] && [ "$FORCER" != oui ] && [ -n "$PROD_SHA" ]; then
    if [ "$PROD_SHA" = "$SHA" ]; then
      A_FAIRE=non
      dire "Mise en ligne : rien à faire, la production porte déjà le dernier commit de main (\`${SHA:0:7}\`)"
    elif github_api "compare/$PROD_SHA...$SHA" "$ETAT/compare.json"; then
      # Rien à reconstruire quand main n'a changé que des documents ou des workflows.
      NEUTRE=$(node -e '
        const c=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));
        const f=(c.files||[]).map(x=>x.filename);
        const ok=c.status==="ahead" && f.length>0 && f.length<300 && f.every(n=>/^(docs|\.github)\//.test(n));
        process.stdout.write(ok?"oui":"non")' "$ETAT/compare.json" 2>> "$LOG")
      if [ "$NEUTRE" = oui ]; then
        A_FAIRE=non
        dire "Mise en ligne : rien à faire, main n'a changé que des documents depuis la production (\`${SHA:0:7}\`)"
      fi
    fi
  fi

  printf '%s\n' "$SITE_ID" > "$ETAT/site_id"
  printf '%s\n' "$SHA" > "$ETAT/sha"
  printf '%s\n' "$PROD_SHA" > "$ETAT/prod_sha"
  EMPREINTE=$(printf '%s' "$REF@$SHA" | sha256sum | cut -c1-16)
  { echo "a_faire=$A_FAIRE"; echo "empreinte=$EMPREINTE"; } >> "$SORTIES"
}

# Une construction et un envoi par la CLI ; la réponse JSON va dans $1.
construire_et_envoyer() {
  local sortie=$1 message=$2; shift 2
  noter "netlify deploy $* (construction comprise)"
  ( cd "$SITE_DIR" && netlify deploy --context production --site "$SITE_ID" --message "$message" --json "$@" ) > "$sortie" 2>> "$LOG"
  local code=$?
  cat "$sortie" >> "$LOG"
  noter "code de sortie : $code"
  return $code
}

# Adresse et identifiant du déploiement dans la réponse de la CLI.
lire_envoi() {
  node -e '
    const t=require("fs").readFileSync(process.argv[1],"utf8");
    const id=(t.match(/"deploy_id"\s*:\s*"([0-9a-f]{24})"/)||[])[1]||"";
    const url=(t.match(/"deploy_url"\s*:\s*"(https:\/\/[^"]+)"/)||[])[1]||"";
    process.stdout.write((id||"x")+" "+(url||"x"))' "$1" 2>> "$LOG"
}

envoyer() {
  SITE_ID=$(cat "$ETAT/site_id"); SHA=$(cat "$ETAT/sha")
  DEBUT=$(date +%s)
  noter "envoi de $REF@$SHA"

  # Code du site, sans jeton dans l'adresse ni dans les journaux.
  AUTH=$(printf 'x-access-token:%s' "$SITE_REPO_TOKEN" | base64 -w0)
  echo "::add-mask::$AUTH"
  rm -rf "$SITE_DIR"
  git -c http.extraHeader="Authorization: Basic $AUTH" clone --quiet --depth 1 --branch "$REF" \
    "https://github.com/$DEPOT.git" "$SITE_DIR" >> "$LOG" 2>&1 || echec "lecture du code du site"
  SHA=$(git -C "$SITE_DIR" rev-parse HEAD)
  printf '%s\n' "$SHA" > "$ETAT/sha"
  dire "Commit envoyé : \`${SHA:0:7}\` (branche $REF)"
  # Le jeton GitHub ne sert plus : rien de ce qui suit (dépendances, construction) ne le voit.
  unset SITE_REPO_TOKEN AUTH

  # Les scripts d'installation des paquets tournent sans le jeton Netlify.
  noter "npm ci"
  ( cd "$SITE_DIR" && env -u NETLIFY_AUTH_TOKEN npm ci --no-audit --no-fund ) >> "$LOG" 2>&1 || echec "installation des dépendances du site"
  noter "netlify-cli@$CLI_VERSION"
  env -u NETLIFY_AUTH_TOKEN npm install -g "netlify-cli@$CLI_VERSION" --no-audit --no-fund >> "$LOG" 2>&1 || echec "installation de la CLI Netlify"

  # 1. Brouillon (adresse à part, hors production, non indexé).
  construire_et_envoyer "$ETAT/brouillon.json" "Essai $REF@$SHA (dépôt public)" || echec "construction et brouillon"
  read -r BROUILLON_ID BROUILLON_URL <<< "$(lire_envoi "$ETAT/brouillon.json")"
  [[ "$BROUILLON_URL" == https://* ]] || echec "adresse du brouillon introuvable"
  noter "brouillon $BROUILLON_ID $BROUILLON_URL"

  # Aucun article daté dans le futur ne doit sortir (PUBLIER_FUTURS d'un autre contexte).
  node -e '
    const a=(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).articles)||[];
    const limite=Date.now()+3600e3;
    const futurs=a.filter(x=>x.date && Date.parse(x.date)>limite);
    if(futurs.length){console.log("articles datés dans le futur : "+futurs.map(x=>x.slug).join(" "));process.exit(1)}
    console.log(a.length+" articles publiés dans la construction")' "$SITE_DIR/public/articles.json" >> "$LOG" 2>&1 \
    || echec "vérification des dates d'articles"

  # 2. Vérifications du brouillon.
  KO=0
  for chemin in / /articles /calendrier-semis /en /de /es /api/sitemap.xml /articles.json; do
    c=$(code_http "$BROUILLON_URL$chemin"); noter "brouillon $chemin -> $c"
    [ "$c" = 200 ] || KO=$((KO+1))
  done
  c=$(code_http "$BROUILLON_URL/articles/verification-mise-en-ligne-inexistante"); noter "brouillon page absente -> $c"
  [ "$c" = 404 ] || KO=$((KO+1))
  if [ "$KO" -gt 0 ]; then echec "vérifications du brouillon ($KO adresse(s) en défaut)"; fi

  # Articles : rien de perdu par rapport à la production, et liste des articles qui sortent.
  curl -sS --fail --max-time 90 -A "$AGENT" -o "$ETAT/brouillon-articles.json" "$BROUILLON_URL/articles.json" 2>> "$LOG" || echec "liste des articles du brouillon"
  curl -sS --fail --max-time 90 -A "$AGENT" -o "$ETAT/prod-articles.json" "$PROD_URL/articles.json" 2>> "$LOG" || echec "liste des articles en production"
  node -e '
    const fs=require("fs");
    const lire=f=>new Set(((JSON.parse(fs.readFileSync(f,"utf8")).articles)||[]).map(x=>x.slug));
    const b=lire(process.argv[1]), p=lire(process.argv[2]);
    const perdus=[...p].filter(s=>!b.has(s)), neufs=[...b].filter(s=>!p.has(s));
    fs.writeFileSync(process.argv[3], neufs.map(x=>x+"\n").join(""));
    console.log("brouillon "+b.size+", production "+p.size+", neufs "+neufs.length+", absents "+perdus.length+(perdus.length?" : "+perdus.join(" "):""));
    if(perdus.length>5) process.exit(1)' "$ETAT/brouillon-articles.json" "$ETAT/prod-articles.json" "$ETAT/neufs.txt" >> "$LOG" 2>&1 \
    || echec "articles : plus de cinq articles de la production absents du brouillon"
  NEUFS=$(grep -c . "$ETAT/neufs.txt" || true)

  if [ "$PRODUCTION" != oui ]; then
    dire "Mise en ligne : brouillon OK, vérifié, sans production ($(( ($(date +%s)-DEBUT)/60 )) min ; adresse dans le journal chiffré)"
    return 0
  fi

  # 3. Production : même commit, construit de nouveau (voir l'en-tête). La première construction
  # a laissé ses fichiers (public/_next des pages statiques, .next, .netlify), que Next refuse :
  # repartir d'un dossier propre, comme une construction Netlify, en gardant node_modules.
  { git -C "$SITE_DIR" reset --hard -q && git -C "$SITE_DIR" clean -fdxq -e node_modules; } >> "$LOG" 2>&1 \
    || echec "nettoyage avant la production"
  construire_et_envoyer "$ETAT/prod.json" "main@$SHA (dépôt public)" --prod || echec "construction et production"
  read -r PROD_ID PROD_DEPLOY_URL <<< "$(lire_envoi "$ETAT/prod.json")"
  noter "production $PROD_ID $PROD_DEPLOY_URL"
  [[ "$PROD_ID" =~ ^[0-9a-f]{24}$ ]] || echec "production : identifiant du déploiement introuvable"
  PUBLIE=""
  for i in 1 2 3 4 5 6; do
    netlify_api "sites/$SITE_ID" "$ETAT/site-apres.json" && PUBLIE=$(champ "$ETAT/site-apres.json" published_deploy.id)
    [ "$PUBLIE" = "$PROD_ID" ] && break
    sleep 10
  done
  noter "déploiement publié : $PUBLIE"
  [ "$PUBLIE" = "$PROD_ID" ] || echec "production : le déploiement publié n'est pas celui envoyé"
  c=$(code_http "$PROD_URL/"); noter "production / -> $c"
  [ "$c" = 200 ] || echec "production : l'accueil ne répond pas 200"

  # 4. IndexNow pour les articles qui viennent de sortir (même script que publication.yml).
  ANNONCES=0
  if [ "$NEUFS" -gt 0 ]; then
    PRETS=()
    while read -r slug || [ -n "$slug" ]; do
      [ -n "$slug" ] || continue
      c=$(code_http "$PROD_URL/articles/$slug"); noter "article $slug -> $c"
      [ "$c" = 200 ] && PRETS+=("$slug")
    done < "$ETAT/neufs.txt"
    if [ "${#PRETS[@]}" -gt 0 ]; then
      ( cd "$SITE_DIR" && node scripts/publier.js --indexnow "${PRETS[@]}" ) >> "$LOG" 2>&1 && ANNONCES=${#PRETS[@]}
    fi
  fi
  dire "Mise en ligne : OK, production à jour ($(( ($(date +%s)-DEBUT)/60 )) min ; $NEUFS article(s) neuf(s), $ANNONCES annoncé(s) à IndexNow)"
}

case "$ETAPE" in
  decider) decider ;;
  envoyer) envoyer ;;
  *) echo "étape inconnue : $ETAPE"; exit 1 ;;
esac
