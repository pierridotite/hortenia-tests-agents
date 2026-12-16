#!/usr/bin/env bash
# Récupère le code du dépôt privé Hortenia sans rien en écrire dans le journal
# public : actions/checkout affiche « HEAD is now at <sha> <titre du commit> ».
# Toute la sortie de git va dans resultats/code.log (chiffré ensuite).
# Usage : JETON=... bash outils/hortenia_code.sh <branche ou sha> <dossier>
# Écrit le sha récupéré sur la sortie standard.
set -uo pipefail
REF=$1
DEST=$2
ICI=$(pwd)
mkdir -p resultats
LOG="$ICI/resultats/code.log"
[ -n "${JETON:-}" ] || { echo "secret APP_REPO_TOKEN absent" >&2; exit 1; }
[[ "$REF" =~ ^[A-Za-z0-9._/-]+$ ]] || { echo "ref illisible" >&2; exit 1; }
ENTETE=$(printf 'x-access-token:%s' "$JETON" | base64 -w0)
echo "::add-mask::$ENTETE" >&2
rm -rf "$DEST" && mkdir -p "$DEST" && cd "$DEST" || exit 1
{
  git init -q . &&
  git -c "http.extraheader=AUTHORIZATION: basic $ENTETE" fetch -q --no-tags --depth 1 \
    https://github.com/pierridotite/Hortenia "$REF" &&
  git checkout -q --detach FETCH_HEAD
} >> "$LOG" 2>&1 || { echo "lecture du dépôt privé impossible (détail dans le journal chiffré)" >&2; exit 1; }
git rev-parse HEAD
