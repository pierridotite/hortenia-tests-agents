#!/usr/bin/env bash
# parcours.sh <n> : joue le énième parcours de PARCOURS (4 : tous ceux qui
# restent). Réglages lus dans l'environnement. L'étape suivante chiffre ce qui
# est fait, même si celle-ci est arrêtée par sa limite.
set -uo pipefail
N=$1
read -r -a LISTE <<< "${PARCOURS:-}"
if [ ${#LISTE[@]} -eq 0 ]; then
  [ "$N" = 1 ] || exit 0
elif [ "$N" -lt 4 ]; then
  LISTE=("${LISTE[@]:$((N - 1)):1}"); [ ${#LISTE[@]} -gt 0 ] || exit 0
else
  LISTE=("${LISTE[@]:3}"); [ ${#LISTE[@]} -gt 0 ] || exit 0
fi
touch ".joue-$N"
APPDIR=$(find app -maxdepth 3 -name "*.app" -type d | head -1)
bash "$RUNNER_TEMP/code/tools/banc-messagerie/ios.sh" "$UDID" "$APPDIR" resultats/parcours ${LISTE[@]+"${LISTE[@]}"} | tee -a "$GITHUB_STEP_SUMMARY"
exit "${PIPESTATUS[0]}"
