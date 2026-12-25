#!/usr/bin/env bash
# Mise en ligne de l'appli web (app.vernelia.com, projet Netlify « hortenia-app »), construite sur
# la machine gratuite de ce dépôt public puis envoyée à Netlify par sa CLI : aucune minute de build
# Netlify, aucune minute Actions du dépôt privé. Même principe que site_mise_en_ligne.sh.
#
# Appelé par .github/workflows/appli-web-mise-en-ligne.yml, à la main seulement :
#   bash outils/appli_web_mise_en_ligne.sh construire   le dossier à envoyer, sans aucun jeton
#   bash outils/appli_web_mise_en_ligne.sh envoyer      brouillon, ou production
#   bash outils/appli_web_mise_en_ligne.sh revenir      republie un déploiement d'avant
#
# Variables : ETAPE (brouillon, production ou revenir), COMMIT (40 signes, code de l'appli déjà lu
# dans app/), VERSION (x.y.z), EMPREINTE (production : celle qu'a donnée le brouillon contrôlé),
# DEPLOIEMENT (revenir : 24 signes), NETLIFY_AUTH_TOKEN (envoyer et revenir seulement).
#
# Le dossier envoyé a une empreinte. Le brouillon la dit ; la production n'accepte de partir que si
# sa propre construction donne la même : ce qui sort est, au fichier près, ce qui a été contrôlé.
#
# Tout ce que sortent npm, l'export et la CLI va dans resultats/, chiffré ensuite par
# outils/chiffrer.sh. Le journal public ne reçoit que les phrases de dire().
set -uo pipefail

QUOI=${1:?construire, envoyer ou revenir}
ICI=$(pwd)
RESUME=${GITHUB_STEP_SUMMARY:-/dev/null}
mkdir -p resultats
LOG="$ICI/resultats/appli-web-mise-en-ligne.log"
touch "$LOG"
APP="$ICI/app"
ENVOI="${RUNNER_TEMP:-/tmp}/appli-web"
DIST="$ENVOI/Frontend/dist"

SITE_ID=3d0cfcb6-48f6-4a29-ae06-9efe31061886
ADRESSES=${ADRESSES:-https://app.vernelia.com https://app.hortenia.com}
CLI_VERSION=27.22.0
AGENT="appli-web-mise-en-ligne/1.0"
API="${NETLIFY_API_URL:-https://api.netlify.com}/api/v1"
ETAPE=${ETAPE:-brouillon}; COMMIT=${COMMIT:-}; VERSION=${VERSION:-}; EMPREINTE=${EMPREINTE:-}; DEPLOIEMENT=${DEPLOIEMENT:-}

dire() { builtin echo "$1"; builtin echo "$1" >> "$RESUME"; }
noter() { builtin echo "== $1 ($(date -u +%FT%TZ))" >> "$LOG"; }
echec() { dire "Appli web : ÉCHEC à l'étape « $1 » (détail dans le journal chiffré)"; exit 1; }
champ() { node -e 'const o=JSON.parse(require("fs").readFileSync(process.argv[1],"utf8"));const v=process.argv[2].split(".").reduce((a,k)=>a==null?a:a[k],o);process.stdout.write(v==null?"":String(v))' "$1" "$2" 2>> "$LOG"; }
lire() { curl -sS --fail --max-time 90 -A "$AGENT" -o "$2" "$1" 2>> "$LOG"; }
netlify_api() {
  local corps=(); [ "$1" != POST ] || corps=(--data '')
  curl -sS --fail --max-time 60 -A "$AGENT" -X "$1" "${corps[@]}" -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" -o "$3" "$API/$2" 2>> "$LOG"
}

# Rien d'autre que des signes attendus dans ce que l'on a tapé au lancement
verifier_entrees() {
  case "$ETAPE" in brouillon|production|revenir) ;; *) echec "étape inconnue" ;; esac
  if [ "$ETAPE" = revenir ]; then
    [[ "$DEPLOIEMENT" =~ ^[0-9a-f]{24}$ ]] || echec "identifiant du déploiement (24 signes)"
    return
  fi
  [[ "$COMMIT" =~ ^[0-9a-f]{40}$ ]] || echec "commit de l'appli (40 signes)"
  [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || echec "version de l'appli (x.y.z)"
  [ "$ETAPE" = brouillon ] || [[ "$EMPREINTE" =~ ^[0-9a-f]{64}$ ]] || echec "empreinte du brouillon contrôlé (64 signes)"
}

# Le contenu du dossier envoyé, fichier par fichier, sans date ni ordre de lecture
empreinte() { (cd "$ENVOI" && find Frontend -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -c1-64); }

construire() {
  : > "$LOG"
  verifier_entrees
  noter "construction de $COMMIT, version $VERSION"
  [ "$(git -C "$APP" rev-parse HEAD 2>> "$LOG")" = "$COMMIT" ] || echec "lecture du code de l'appli"
  dire "Appli web : version $VERSION, commit \`${COMMIT:0:7}\`"
  rm -rf "$ENVOI"; mkdir -p "$ENVOI/Frontend" "$ENVOI/tmp"
  cd "$APP" || echec "lecture du code de l'appli"

  noter "npm ci"
  (cd Frontend && npm ci --no-audit --no-fund) >> "$LOG" 2>&1 || echec "installation des paquets"

  noter "nom et version"
  node tools/renommage/bascule-vernelia.mjs --partie appli --appliquer >> "$LOG" 2>&1 || echec "nom de l'appli"
  # Le passage depuis l'ancienne adresse vit dans index.html ; renommé, il recharge la page sans fin
  grep -q "location.hostname === 'app.hortenia.com'" Frontend/scripts/web-apres-export.js || echec "passage depuis l'ancienne adresse"
  node -e '
    const fs=require("fs"), f="Frontend/app.json";
    const n=fs.readFileSync(f,"utf8").replace(/("expo": \{[\s\S]*?"version": ")[^"]+/, (_, a)=>a+process.argv[1]);
    if(JSON.parse(n).expo.version!==process.argv[1]) process.exit(1);
    fs.writeFileSync(f,n)' "$VERSION" >> "$LOG" 2>&1 || echec "numéro de version"

  noter "export"
  (cd Frontend && TMPDIR="$ENVOI/tmp" EXPO_OFFLINE=1 EXPO_NO_TELEMETRY=1 CI=1 NODE_OPTIONS=--max-old-space-size=6144 \
    npx expo export --platform web --output-dir "$DIST") >> "$LOG" 2>&1 || echec "export"
  rm -rf "${ENVOI:?}/tmp"
  (cd Frontend && node scripts/web-apres-export.js "$DIST") >> "$LOG" 2>&1 || echec "page d'accueil"
  cp "$ICI/outils/appli-web/passage.html" "$DIST/passage.html"
  cp "$ICI/outils/appli-web/netlify.toml" "$ENVOI/Frontend/netlify.toml"
  cd "$ICI" || exit 1

  noter "contrôles du dossier"
  local js; js=$(ls "$DIST"/_expo/static/js/web/index-*.js 2>> "$LOG")
  [ -f "$js" ] || echec "un seul fichier principal attendu"
  grep -q "version[\\\\]*\":[\\\\]*\"$VERSION[\\\\]*\"" "$js" || echec "numéro de version absent de l'export"
  grep -q "$(basename "$js")" "$DIST/index.html" || echec "page d'accueil sans le fichier principal"
  [ "$(grep -c 'app.hortenia.com' "$DIST/index.html")" = 1 ] || echec "passage depuis l'ancienne adresse"
  local mot; for mot in 'HortenIA' 'Hortenia Plus' 'Hortenia '; do ! grep -q "$mot" "$js" || echec "ancien nom dans l'export"; done
  dire "Construite : $(find "$DIST" -type f | wc -l) fichiers, $(du -sm "$DIST" | cut -f1) Mo, \`$(basename "$js" .js)\`"
  dire "Empreinte : \`$(empreinte)\`"
}

# Le déploiement que sert la vraie adresse en ce moment
en_ligne() { netlify_api GET "sites/$SITE_ID" "$ENVOI/site.json" && champ "$ENVOI/site.json" published_deploy.id; }
# Attendre une minute au plus que la vraie adresse serve ce déploiement-là
attendre() {
  local i
  for i in 1 2 3 4 5 6; do
    [ "$(en_ligne)" = "$1" ] && return 0
    sleep 10
  done
  return 1
}
# Même fichier à l'adresse donnée que dans le dossier
pareil() { lire "$1" "$ENVOI/lu" && cmp -s "$ENVOI/lu" "$2"; }

envoyer() {
  verifier_entrees
  [ "$ETAPE" != revenir ] || echec "étape inconnue"
  local nous js options id url avant a
  nous=$(empreinte); js=$(ls "$DIST"/_expo/static/js/web/index-*.js)
  if [ "$ETAPE" = production ] && [ "$nous" != "$EMPREINTE" ]; then
    echec "la construction n'est pas celle du brouillon contrôlé, rien n'est envoyé"
  fi
  avant=$(en_ligne)
  [[ "$avant" =~ ^[0-9a-f]{24}$ ]] || echec "lecture du projet Netlify (jeton ?)"
  noter "netlify-cli@$CLI_VERSION"
  env -u NETLIFY_AUTH_TOKEN npm install -g "netlify-cli@$CLI_VERSION" --no-audit --no-fund >> "$LOG" 2>&1 || echec "installation de la CLI Netlify"

  options=(--draft); [ "$ETAPE" != production ] || options=(--prod)
  noter "netlify deploy --no-build ${options[*]}"
  (cd "$ENVOI" && netlify deploy --no-build --dir Frontend/dist --site "$SITE_ID" \
    --message "Appli web $VERSION (${COMMIT:0:7}, dépôt public)" --json "${options[@]}") > "$ENVOI/envoi.json" 2>> "$LOG"
  local code=$?
  cat "$ENVOI/envoi.json" >> "$LOG"; noter "code de sortie : $code"
  [ "$code" = 0 ] || echec "envoi à Netlify"
  id=$(grep -oE '"deploy_id"[: ]+"[0-9a-f]{24}"' "$ENVOI/envoi.json" | grep -oE '[0-9a-f]{24}' | head -1)
  url=$(grep -oE '"deploy_url"[: ]+"https?://[^"]+"' "$ENVOI/envoi.json" | grep -oE 'https?://[^"]+' | head -1)
  { [ -n "$id" ] && [ -n "$url" ]; } || echec "identifiant de l'envoi introuvable"

  if [ "$ETAPE" = brouillon ]; then
    # Netlify ajoute un commentaire à la page d'un brouillon : on y cherche le fichier principal
    { lire "$url/" "$ENVOI/lu" && grep -q "$(basename "$js")" "$ENVOI/lu"; } || echec "vérification du brouillon (accueil)"
    pareil "$url/_expo/static/js/web/$(basename "$js")" "$js" || echec "vérification du brouillon (fichier principal)"
    { lire "$url/j/ESSAI1" "$ENVOI/lu" && grep -q "$(basename "$js")" "$ENVOI/lu"; } || echec "vérification du brouillon (lien partagé)"
    [ "$(en_ligne)" = "$avant" ] || echec "la vraie adresse a changé, republier \`$avant\` avec revenir"
    dire "Brouillon prêt, la vraie adresse n'a pas changé : \`$id\`"
    return
  fi

  attendre "$id" || echec "le déploiement publié n'est pas celui envoyé"
  for a in $ADRESSES; do
    pareil "$a/" "$DIST/index.html" || echec "vérification de $a (accueil)"
    pareil "$a/_expo/static/js/web/$(basename "$js")" "$js" || echec "vérification de $a (fichier principal)"
  done
  dire "Appli web en ligne : \`$id\` (celle d'avant, pour revenir : \`$avant\`)"
}

revenir() {
  : > "$LOG"
  verifier_entrees
  mkdir -p "$ENVOI"
  netlify_api GET "sites/$SITE_ID/deploys/$DEPLOIEMENT" "$ENVOI/ancien.json" || echec "lecture du déploiement"
  [ "$(champ "$ENVOI/ancien.json" state)" = ready ] || echec "ce déploiement n'est pas publiable"
  netlify_api POST "sites/$SITE_ID/deploys/$DEPLOIEMENT/restore" "$ENVOI/retour.json" || echec "retour en arrière"
  attendre "$DEPLOIEMENT" || echec "le déploiement publié n'est pas celui demandé"
  dire "Appli web revenue à \`$DEPLOIEMENT\`"
}

case "$QUOI" in
  construire) construire ;;
  envoyer) envoyer ;;
  revenir) revenir ;;
  *) echo "étape inconnue : $QUOI"; exit 1 ;;
esac
