#!/usr/bin/env bash
# Fonctions communes aux workflows du site qui écrivent dans le dépôt privé
# Hortenia-site (publication, relevé Search Console, intégration de la
# routine). À sourcer : . outils/site_commun.sh <nom du journal>
#
# Rien du dépôt privé ne passe dans le journal public : git, npm et les scripts
# écrivent dans resultats/<nom>.log, chiffré ensuite par outils/chiffrer.sh. Le
# journal public ne reçoit que les phrases de dire() : l'issue d'une étape et
# des nombres. Pas d'actions/checkout pour le dépôt privé : il écrit la branche
# et parfois le titre du commit dans le journal public.

DEPOT_SITE=pierridotite/Hortenia-site
URL_SITE=${URL_SITE:-https://github.com/$DEPOT_SITE}   # autre adresse pour les essais seulement
ICI=$(pwd)
RESUME=${GITHUB_STEP_SUMMARY:-/dev/null}
mkdir -p resultats
LOG="$ICI/resultats/${1:-site}.log"
touch "$LOG"
NOM_ETAPE=${2:-Site}

dire() { builtin echo "$1"; builtin echo "$1" >> "$RESUME"; }
noter() { builtin echo "== $1 ($(date -u +%FT%TZ))" >> "$LOG"; }
etape() { noter "$1"; "${@:2}" >> "$LOG" 2>&1; }
echec() { dire "$NOM_ETAPE : ÉCHEC ($1 ; détail dans le journal chiffré)"; exit 1; }

# cloner <jeton> <branche> <dossier> [profondeur, 0 = tout l'historique]
# Le jeton reste dans la configuration du clone (en-tête http, jamais dans
# l'adresse) pour les push qui suivent ; il est masqué dans le journal public.
cloner() {
  local jeton=$1 branche=$2 dossier=$3 profondeur=${4:-0} entete
  [ -n "$jeton" ] || echec "jeton absent"
  [[ "$branche" =~ ^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$ ]] || echec "nom de branche refusé"
  entete=$(printf 'x-access-token:%s' "$jeton" | base64 -w0)
  builtin echo "::add-mask::$entete"
  rm -rf "$dossier" && mkdir -p "$dossier" || echec "dossier du clone"
  (
    cd "$dossier" &&
    git init -q . &&
    git config http.https://github.com/.extraheader "AUTHORIZATION: basic $entete" &&
    git remote add origin "$URL_SITE" &&
    if [ "$profondeur" = 0 ]; then
      git fetch -q --no-tags origin "+refs/heads/$branche:refs/remotes/origin/$branche"
    else
      git fetch -q --no-tags --depth "$profondeur" origin "+refs/heads/$branche:refs/remotes/origin/$branche"
    fi &&
    git checkout -q -B "$branche" "origin/$branche"
  ) >> "$LOG" 2>&1 || echec "lecture du dépôt du site"
}

# Lance « Site - mise en ligne » de ce dépôt (les constructions Netlify du site
# sont en pause : sans elle, un commit sur main ne part pas en ligne). Demande
# GH_TOKEN (github.token, permission actions: write).
lancer_mise_en_ligne() {
  if [ -z "${GH_TOKEN:-}" ]; then noter "pas de GH_TOKEN : mise en ligne non lancée"; return 1; fi
  etape "lancement de la mise en ligne" gh workflow run site-mise-en-ligne.yml -R "$GITHUB_REPOSITORY" -f ref=main
}
