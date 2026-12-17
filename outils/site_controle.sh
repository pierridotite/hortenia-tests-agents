#!/usr/bin/env bash
# Contrôle qualité des articles du site (dépôt privé Hortenia-site) : même
# commande que .github/workflows/controle-articles.yml de ce dépôt. Tout ce
# que sort le script (articles à venir, adresses des sources, défauts) va dans
# resultats/site-controle.log, chiffré ensuite : le journal public ne montre
# que des nombres (articles examinés, bloqués, avertissements).
# Depuis le 17 décembre 2026, même chose pour les pages écrites pour un pays
# (scripts/controle-international.js du site), dans
# resultats/site-controle-international.log, quand le site a ce script.
# Usage : bash outils/site_controle.sh <dossier du dépôt Hortenia-site>
set -uo pipefail
SITE=${1:?dossier du dépôt Hortenia-site attendu}
ICI=$(pwd)
RESUME=${GITHUB_STEP_SUMMARY:-/dev/null}
mkdir -p resultats
LOG="$ICI/resultats/site-controle.log"
: > "$LOG"
dire() { builtin echo "$1"; builtin echo "$1" >> "$RESUME"; }

cd "$SITE" 2>/dev/null || { dire "Contrôle des articles : ÉCHEC (dossier du site introuvable)"; exit 1; }
builtin echo "== node scripts/controle-articles.js --sources ($(date -u +%FT%TZ))" >> "$LOG"
node scripts/controle-articles.js --sources >> "$LOG" 2>&1
CODE=$?
builtin echo "== code de sortie : $CODE ($(date -u +%FT%TZ))" >> "$LOG"

# Seuls des nombres sortent du journal : la ligne de bilan du script, relue
# chiffre par chiffre, et le compte des lignes d'avertissement.
BILAN=$(grep -E '^[0-9]+ article\(s\) examiné\(s\), [0-9]+ bloqué\(s\)\.$' "$LOG" | tail -1)
EXAMINES=$(builtin echo "$BILAN" | sed -n 's/^\([0-9][0-9]*\) article.*/\1/p')
BLOQUES=$(builtin echo "$BILAN" | sed -n 's/.*, \([0-9][0-9]*\) bloqué.*/\1/p')
AVERTIS=$(grep -c -E '^ +! ' "$LOG" || true)

ECHEC=0
if [ -z "$EXAMINES" ]; then
  dire "Contrôle des articles : ÉCHEC (le script s'est arrêté avant son bilan, code $CODE ; détail dans le journal chiffré)"
  ECHEC=1
elif [ "$CODE" -ne 0 ]; then
  dire "Contrôle des articles : ÉCHEC ($BLOQUES bloqué(s) sur $EXAMINES examinés, $AVERTIS avertissement(s) ; détail dans le journal chiffré)"
  ECHEC=1
else
  dire "Contrôle des articles : OK ($EXAMINES examinés, 0 bloqué, $AVERTIS avertissement(s))"
fi

# Pages écrites pour un pays (anglais, allemand, espagnol), si le site a leur contrôle.
if [ -f scripts/controle-international.js ]; then
  LOGI="$ICI/resultats/site-controle-international.log"
  : > "$LOGI"
  builtin echo "== node scripts/controle-international.js --sources ($(date -u +%FT%TZ))" >> "$LOGI"
  node scripts/controle-international.js --sources >> "$LOGI" 2>&1
  CODEI=$?
  builtin echo "== code de sortie : $CODEI ($(date -u +%FT%TZ))" >> "$LOGI"
  BILANI=$(grep -E '^[0-9]+ page\(s\) examinée\(s\), [0-9]+ bloquée\(s\)\.$' "$LOGI" | tail -1)
  EXAMINEESI=$(builtin echo "$BILANI" | sed -n 's/^\([0-9][0-9]*\) page.*/\1/p')
  BLOQUEESI=$(builtin echo "$BILANI" | sed -n 's/.*, \([0-9][0-9]*\) bloquée.*/\1/p')
  AVERTISI=$(grep -c -E '^ +! ' "$LOGI" || true)
  if [ -z "$EXAMINEESI" ]; then
    dire "Contrôle des pages étrangères : ÉCHEC (le script s'est arrêté avant son bilan, code $CODEI ; détail dans le journal chiffré)"
    ECHEC=1
  elif [ "$CODEI" -ne 0 ]; then
    dire "Contrôle des pages étrangères : ÉCHEC ($BLOQUEESI bloquée(s) sur $EXAMINEESI examinées, $AVERTISI avertissement(s) ; détail dans le journal chiffré)"
    ECHEC=1
  else
    dire "Contrôle des pages étrangères : OK ($EXAMINEESI examinées, 0 bloquée, $AVERTISI avertissement(s))"
  fi
else
  dire "Contrôle des pages étrangères : absent de cette version du site"
fi

exit $ECHEC
