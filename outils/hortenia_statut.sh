#!/usr/bin/env bash
# Pose le statut « Controles (depot public) » sur un commit du dépôt privé
# Hortenia, si le secret APP_STATUT_TOKEN existe (sinon ne fait rien).
# Usage : JETON=... SHA=... bash outils/hortenia_statut.sh <pending|success|failure> "<texte>"
set -uo pipefail
[ -n "${JETON:-}" ] || { echo "APP_STATUT_TOKEN absent : pas de statut sur le dépôt privé"; exit 0; }
[[ "${SHA:-}" =~ ^[0-9a-f]{40}$ ]] || { echo "sha illisible"; exit 1; }
LIEN="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
CODE=$(curl -sS -o /dev/null -w '%{http_code}' -X POST \
  -H "Authorization: Bearer $JETON" -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/pierridotite/Hortenia/statuses/$SHA" \
  -d "{\"state\":\"$1\",\"context\":\"Controles (depot public)\",\"description\":\"$2\",\"target_url\":\"$LIEN\"}")
echo "statut $1 sur le dépôt privé : HTTP $CODE"
[ "$CODE" = 201 ]
