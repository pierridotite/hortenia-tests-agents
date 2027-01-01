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
# Essai sur cette branche seulement : l'export part dans le journal chiffré, rien n'est poussé.
rm -f "$RUNNER_TEMP/compte.json"
mkdir -p "$ICI/resultats/gsc"
for f in date page_16m page_3m page_28d page_prev28d date_page_16m query_page_28d country_3m; do
  cp "$GSC_SORTIE/$f.csv" "$ICI/resultats/gsc/" || echec "copie de l'export"
done
cp "$GSC_SORTIE/periods.json" "$ICI/resultats/gsc/"
dire "Relevé Search Console : export chiffré (essai, rien n'est poussé)"
exit 0
