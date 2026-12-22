#!/usr/bin/env bash
# Publication programmée des articles du site (dépôt privé Hortenia-site) :
# mêmes étapes que .github/workflows/publication.yml de ce dépôt, préparées par
# le Pôle SEO le 16/12/2026 et passées ici le 18/12 (oui de Pierre).
#   1. scripts/publier.js inscrit les articles échus dans content/publications.log ;
#   2. le journal est poussé sur main, puis « Site - mise en ligne » est lancé
#      (les constructions Netlify sont en pause : sans lui, rien ne part en ligne) ;
#      c'est la mise en ligne qui annonce à IndexNow les articles qui sortent ;
#   3. au dernier passage du jour (RESERVE=oui), la réserve d'articles est contrôlée.
# Variables : SITE_ECRITURE_TOKEN (jeton du dépôt du site, « Contents : read and
# write »), GH_TOKEN (github.token, pour lancer la mise en ligne), RESERVE et
# A_BLANC (oui ou non).
# Tout le détail (noms des articles, sorties de git) va dans
# resultats/site-publication.log, chiffré ensuite : le journal public ne montre
# que des nombres et l'issue de chaque étape.
# Avec A_BLANC=oui rien n'est poussé : le script dit seulement combien
# d'articles partiraient et si le jeton accepte le push.
# Usage : [RESERVE=oui] [A_BLANC=oui] bash outils/site_publication.sh
set -uo pipefail
. "$(dirname "$0")/site_commun.sh" site-publication Publication
SITE="${RUNNER_TEMP:-/tmp}/site-publication"
cloner "${SITE_ECRITURE_TOKEN:-}" main "$SITE" 0
cd "$SITE" || echec "dossier du site introuvable"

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
  # La mise en ligne construit, vérifie, envoie en production puis annonce à
  # IndexNow les articles qui sortent : rien à attendre ici.
  if lancer_mise_en_ligne; then
    dire "Publication : $N article(s) inscrit(s) au journal, mise en ligne lancée"
  else
    dire "Publication : $N article(s) inscrit(s) au journal, mise en ligne NON lancée (elle partira à son prochain passage automatique)"
  fi
fi

# 3. Réserve d'articles programmés, au dernier passage du jour seulement : un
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
