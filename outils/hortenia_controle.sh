#!/usr/bin/env bash
# Une partie des contrôles du dépôt privé Hortenia (mêmes commandes que
# .github/workflows/controles.yml de ce dépôt). Tout ce que sortent npm et les
# tests va dans resultats/controle-<partie>.log, chiffré ensuite : le journal
# public ne montre que les étapes et « OK » ou « ÉCHEC ».
# Usage : bash outils/hortenia_controle.sh <api|moteur|app> <dossier du dépôt Hortenia>
set -uo pipefail
PARTIE=$1
APP=$2
ICI=$(pwd)
mkdir -p resultats
LOG="$ICI/resultats/controle-$PARTIE.log"
: > "$LOG"
etape() { builtin echo "$1"; builtin echo "== $1" >> "$LOG"; "${@:2}" >> "$LOG" 2>&1; }
echec() { builtin echo "ÉCHEC : $PARTIE, $1 (détail dans le journal chiffré)"; builtin echo "$PARTIE : ÉCHEC ($1)" >> "$GITHUB_STEP_SUMMARY"; exit 1; }
case "$PARTIE" in
  api)
    cd "$APP/Backend/Database-server" || exit 1
    etape "npm ci" npm ci --no-audit --no-fund || echec "npm ci"
    etape "npm test" npm test || echec "tests de l'API" ;;
  moteur)
    cd "$APP/Backend/Notification-server" || exit 1
    etape "npm ci" npm ci --no-audit --no-fund || echec "npm ci"
    etape "tests unitaires" node tests/unitaires.js || echec "tests du moteur" ;;
  app)
    cd "$APP/Frontend" || exit 1
    etape "npm ci" npm ci --no-audit --no-fund || echec "npm ci"
    etape "npm test" npm test || echec "tests de l'app"
    etape "compilation Android" npx expo export --platform android --output-dir "$RUNNER_TEMP/android" || echec "compilation Android"
    etape "compilation iOS" npx expo export --platform ios --output-dir "$RUNNER_TEMP/ios" || echec "compilation iOS"
    rm -rf "$RUNNER_TEMP/android" "$RUNNER_TEMP/ios" ;;
  *) echo "partie inconnue : $PARTIE"; exit 1 ;;
esac
builtin echo "$PARTIE : OK"
builtin echo "$PARTIE : OK" >> "$GITHUB_STEP_SUMMARY"
