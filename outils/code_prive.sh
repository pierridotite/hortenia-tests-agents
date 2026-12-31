#!/usr/bin/env bash
# Lit une branche du dépôt privé (JETON, lecture seule) sans rien en afficher :
#   code_prive.sh <branche ou commit> <dossier> <journal>
set -uo pipefail
REF=$1; DOSSIER=$2; JOURNAL=$(realpath -m "$3")
[[ "$REF" =~ ^[A-Za-z0-9._/-]+$ ]] || { echo "ref illisible"; exit 1; }
ENTETE=$(printf 'x-access-token:%s' "$JETON" | base64 -w0)
echo "::add-mask::$ENTETE"
mkdir -p "$DOSSIER" "$(dirname "$JOURNAL")"
{
  cd "$DOSSIER" && git init -q . && git config http.extraheader "AUTHORIZATION: basic $ENTETE" &&
  git fetch -q --no-tags --depth 1 https://github.com/pierridotite/Hortenia "$REF" &&
  git checkout -q --detach FETCH_HEAD
  CODE=$?
  git config --unset http.extraheader
} >> "$JOURNAL" 2>&1
[ "${CODE:-1}" = 0 ] || { echo "lecture du dépôt privé impossible (journal chiffré)"; exit 1; }
echo "code lu"
