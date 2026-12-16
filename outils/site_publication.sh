#!/usr/bin/env bash
# Publication programmée des articles du site (dépôt privé Hortenia-site) :
# mêmes étapes que .github/workflows/publication.yml de ce dépôt.
#   1. scripts/publier.js inscrit les articles échus dans content/publications.log ;
#   2. le journal est poussé sur main : ce commit déclenche le déploiement Netlify ;
#   3. quand les pages répondent, IndexNow est prévenu ;
#   4. au dernier passage du jour (RESERVE=oui), la réserve d'articles est contrôlée.
# Le dossier donné est un clone complet de main dont « origin » accepte le push
# (jeton en écriture). Tout le détail (noms des articles, sorties de git) va
# dans resultats/site-publication.log, chiffré ensuite : le journal public ne
# montre que des nombres et l'issue de chaque étape.
# Avec A_BLANC=oui rien n'est poussé : le script dit seulement combien
# d'articles partiraient et si le jeton accepte le push.
# Usage : [RESERVE=oui] [A_BLANC=oui] bash outils/site_publication.sh <dossier du dépôt Hortenia-site>
set -uo pipefail
SITE=${1:?dossier du dépôt Hortenia-site attendu}
ICI=$(pwd)
RESUME=${GITHUB_STEP_SUMMARY:-/dev/null}
ADRESSE=${SITE_ADRESSE:-https://vernelia.com}
mkdir -p resultats
LOG="$ICI/resultats/site-publication.log"
: > "$LOG"
dire() { builtin echo "$1"; builtin echo "$1" >> "$RESUME"; }
etape() { builtin echo "== $1 ($(date -u +%FT%TZ))" >> "$LOG"; "${@:2}" >> "$LOG" 2>&1; }
echec() { dire "Publication : ÉCHEC ($1 ; détail dans le journal chiffré)"; exit 1; }

cd "$SITE" 2>/dev/null || echec "dossier du site introuvable"

# 1 et 2. Détection puis push du journal. publier.js écrit « publie=true » et
#    « slugs=... » dans le fichier que nomme GITHUB_OUTPUT : on lui en donne un
#    à nous, relu ici. Si main a bougé entre-temps (autre passage, relevé,
#    routine), le push est refusé : on repart du nouveau main et on détecte de
#    nouveau, trois fois au plus. Un article déjà inscrit par un autre passage
#    n'est donc ni inscrit deux fois ni signalé comme un échec.
LISTE=()
detecter() {
  local signal publie slugs s
  signal=$(mktemp)
  GITHUB_OUTPUT="$signal" etape "node scripts/publier.js" node scripts/publier.js || { rm -f "$signal"; echec "détection des articles échus"; }
  publie=$(sed -n 's/^publie=//p' "$signal" | tail -1)
  slugs=$(sed -n 's/^slugs=//p' "$signal" | tail -1)
  rm -f "$signal"
  LISTE=()
  if [ "$publie" = "true" ] && [ -n "$slugs" ]; then
    read -r -a LISTE <<< "$slugs"
    for s in "${LISTE[@]}"; do
      [[ "$s" =~ ^[a-z0-9][a-z0-9-]*$ ]] || echec "nom d'article inattendu"
    done
  fi
}

if [ "${A_BLANC:-non}" = "oui" ]; then
  detecter
  etape "git checkout du journal" git checkout -- content/publications.log || echec "remise du journal"
  if etape "git push --dry-run" git push --dry-run origin HEAD:main; then
    dire "Publication (essai à blanc) : ${#LISTE[@]} article(s) à publier, le jeton accepte le push, rien n'est poussé"
  else
    echec "essai à blanc : le jeton refuse le push"
  fi
  exit 0
fi

# Même auteur et même message de commit que le workflow privé.
git config user.name "hortenia-publication"
git config user.email "contact@hortenia.com"
POUSSE=non
for essai in 1 2 3; do
  detecter
  [ "${#LISTE[@]}" -gt 0 ] || break
  etape "git add" git add content/publications.log || echec "git add"
  etape "git commit" git commit -m "Publication : ${LISTE[*]}" || echec "commit du journal"
  if etape "git push (essai $essai)" git push origin HEAD:main; then POUSSE=oui; break; fi
  etape "git fetch (main a bougé)" git fetch origin main || echec "relecture de main"
  etape "git reset" git reset --hard FETCH_HEAD || echec "retour sur main"
done
N=${#LISTE[@]}

if [ "$N" -eq 0 ]; then
  if [ "$essai" -gt 1 ]; then
    dire "Publication : rien à faire, un autre passage vient de publier"
  else
    dire "Publication : aucun article à publier"
  fi
elif [ "$POUSSE" != "oui" ]; then
  echec "push du journal refusé trois fois"
else
  dire "Publication : $N article(s) inscrit(s) au journal, déploiement lancé"

  # 3. Attendre le déploiement Netlify : 24 essais espacés de 30 secondes.
  ok=0
  for i in $(seq 1 24); do
    sleep "${ATTENTE:-30}"
    ok=1
    for s in "${LISTE[@]}"; do
      code=$(curl -s -o /dev/null -m 20 -A "HorteniaBot/1.0 (https://hortenia.com)" -w "%{http_code}" "$ADRESSE/articles/$s")
      builtin echo "essai $i : $s -> $code" >> "$LOG"
      [ "$code" = "200" ] || ok=0
    done
    [ "$ok" = "1" ] && break
  done
  # Comme dans le workflow privé : sans page en ligne, pas d'annonce à IndexNow,
  # et le passage échoue pour prévenir.
  [ "$ok" = "1" ] || echec "pages pas en ligne après 24 essais"
  dire "Publication : pages en ligne (essai $i sur 24)"
  if etape "IndexNow" node scripts/publier.js --indexnow "${LISTE[@]}"; then
    dire "IndexNow : prévenu"
  else
    echec "IndexNow"
  fi
fi

# 4. Réserve d'articles programmés, au dernier passage du jour seulement : un
#    passage en échec prévient par e-mail, une fois par jour au plus.
if [ "${RESERVE:-non}" = "oui" ]; then
  etape "node scripts/publier.js --reserve 2" node scripts/publier.js --reserve 2
  CODE=$?
  JOURS=$(grep -E "^Réserve : [0-9]+ jour\(s\) d'articles programmés" "$LOG" | tail -1 | sed -n 's/^Réserve : \([0-9][0-9]*\) jour.*/\1/p')
  if [ "$CODE" -ne 0 ]; then
    dire "Réserve d'articles : ÉCHEC (${JOURS:-?} jour(s) d'avance, il en faut 2)"
    exit 1
  fi
  dire "Réserve d'articles : ${JOURS:-?} jour(s) d'avance"
fi
