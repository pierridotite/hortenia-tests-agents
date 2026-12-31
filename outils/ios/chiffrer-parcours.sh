#!/usr/bin/env bash
# chiffrer-parcours.sh <n> : chiffre les résultats si le énième parcours a joué.
set -uo pipefail
rm -rf resultats.chiffres
[ -f ".joue-$1" ] || exit 0
sudo chown -R "$(id -un)" resultats 2>/dev/null || true
bash outils/chiffrer.sh
