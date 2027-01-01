#!/usr/bin/env bash
# Relevé Search Console du site (dépôt privé Hortenia-site) : mêmes étapes que
# .github/workflows/releve-gsc.yml de ce dépôt, passées ici le 18/12/2026 (oui
# de Pierre). Export de la Search Console avec le compte de service en lecture
# seule, score d'indexation, mise à jour de docs/seo/ puis commit sur main avec
# [skip netlify] (« Site - mise en ligne » ignore aussi un main qui ne change
# que docs/).
# Variables : SITE_ECRITURE_TOKEN, GSC_COMPTE_SERVICE_JSON.
# Tout le détail (chiffres, requêtes, pages) va dans resultats/site-releve-gsc.log,
# chiffré ensuite : le journal public ne montre que l'issue de chaque étape.
set -uo pipefail
. "$(dirname "$0")/site_commun.sh" site-releve-gsc "Relevé Search Console"
[ -n "${GSC_COMPTE_SERVICE_JSON:-}" ] || echec "secret GSC_COMPTE_SERVICE_JSON absent"
SITE="${RUNNER_TEMP:-/tmp}/site-releve"
cloner "${SITE_ECRITURE_TOKEN:-}" main "$SITE" 0
cd "$SITE" || echec "dossier du site introuvable"

etape "pip install" pip install --quiet google-api-python-client google-auth || echec "installation des modules Python"
umask 077
printf '%s' "$GSC_COMPTE_SERVICE_JSON" > "$RUNNER_TEMP/compte.json"
export GSC_COMPTE_SERVICE="$RUNNER_TEMP/compte.json"
export GSC_SORTIE="$RUNNER_TEMP/gsc"
etape "gsc_export.py" python scripts/gsc_export.py || { rm -f "$RUNNER_TEMP/compte.json"; echec "export de la Search Console"; }
# Score de santé d'indexation (oui de Pierre du 18/12/2026) : un échec n'arrête pas le relevé.
if etape "score_indexation.py" python scripts/score_indexation.py; then
  dire "Score d'indexation : calculé"
else
  dire "Score d'indexation : non calculé (voir le journal chiffré)"
fi
rm -f "$RUNNER_TEMP/compte.json"
for sous in "importer $RUNNER_TEMP/gsc" refontes orphelines doublons etat; do
  # shellcheck disable=SC2086
  etape "releve_gsc.py $sous" python scripts/releve_gsc.py $sous || echec "releve_gsc.py ${sous%% *}"
done

git config user.name "github-actions[bot]"
git config user.email "41898208+github-actions[bot]@users.noreply.github.com"
etape "git add" git add docs/seo/gsc-releve docs/seo/refontes-file.csv docs/seo/requetes-orphelines.csv docs/seo/doublons.csv docs/seo/indexation || echec "git add"
if git diff --cached --quiet; then
  dire "Relevé Search Console : inchangé"
  exit 0
fi
etape "git commit" git commit -m "Relevé Search Console du $(date -u +%F) [skip netlify]" || echec "commit"
for i in 1 2 3; do
  if etape "git pull --rebase (essai $i)" git pull -q --rebase origin main && etape "git push (essai $i)" git push -q origin HEAD:main; then
    dire "Relevé Search Console : poussé sur main"
    exit 0
  fi
  sleep 10
done
echec "push refusé trois fois"
