#!/usr/bin/env bash
# Intégration des articles de la routine SEO (dépôt privé Hortenia-site) : mêmes
# règles que .github/workflows/integration-articles.yml de ce dépôt, passées ici
# le 18/12/2026 (oui de Pierre). Le dépôt public ne reçoit pas les push du dépôt
# privé : au lieu d'attendre un push, ce script relit les branches claude/… du
# site et intègre celles dont le dernier commit porte [routine-articles].
#
# Pour chaque branche : elle ne doit toucher qu'au contenu (articles, pages
# étrangères en, de, es, images d'articles, llms.txt, docs/seo/, banque de
# sujets) ; aucune page étrangère supprimée ni renommée ; une page étrangère
# neuve par langue au plus ; contrôle des articles et des pages touchés, sources
# comprises ; puis ses commits sont rejoués sur main et la branche est supprimée.
# Après au moins une intégration, « Site - mise en ligne » est lancé.
#
# Variables : SITE_ECRITURE_TOKEN, GH_TOKEN (github.token), BRANCHE (facultative :
# une seule branche), ECHECS (fichier des derniers commits déjà en échec, pour ne
# pas réessayer toutes les 30 minutes ; vide à la main : tout est réessayé).
# Tout le détail (noms des branches et des fichiers, sorties des contrôles) va
# dans resultats/site-integration.log, chiffré ensuite : le journal public ne
# montre que des nombres.
set -uo pipefail
. "$(dirname "$0")/site_commun.sh" site-integration "Intégration de la routine"
JETON=${SITE_ECRITURE_TOKEN:-}
ECHECS=${ECHECS:-}
SITE="${RUNNER_TEMP:-/tmp}/site-integration"
cloner "$JETON" main "$SITE" 0
cd "$SITE" || echec "dossier du site introuvable"

# Branches claude/… et leur dernier commit
if [ -n "${BRANCHE:-}" ]; then
  [[ "$BRANCHE" =~ ^claude/[A-Za-z0-9._/-]{1,90}$ ]] || echec "nom de branche refusé (claude/… attendu)"
  MOTIF="refs/heads/$BRANCHE"
else
  MOTIF="refs/heads/claude/*"
fi
git ls-remote origin "$MOTIF" > "$RUNNER_TEMP/branches.txt" 2>> "$LOG" || echec "liste des branches"
TOTAL=$(wc -l < "$RUNNER_TEMP/branches.txt")
git config user.name "hortenia-publication"
git config user.email "contact@hortenia.com"

FAITES=0; ECHOUEES=0; DEJA=0; IGNOREES=0; ANCIENNES=0
while read -r SHA REFNOM; do
  B=${REFNOM#refs/heads/}
  noter "branche $B ($SHA)"
  if [ -n "$ECHECS" ] && grep -qsx "$SHA" "$ECHECS"; then DEJA=$((DEJA+1)); noter "déjà en échec, ignorée"; continue; fi
  if ! etape "fetch $B" git fetch -q --no-tags origin "+$REFNOM:refs/remotes/origin/$B"; then ECHOUEES=$((ECHOUEES+1)); continue; fi
  MESSAGE=$(git log -1 --format=%B "$SHA" 2>> "$LOG")
  case "$MESSAGE" in *"[routine-articles]"*) ;; *) IGNOREES=$((IGNOREES+1)); noter "pas de [routine-articles], ignorée"; continue ;; esac
  # Sans branche nommée (cron), seules les branches récentes comptent : une vieille
  # branche de la routine est déjà intégrée ou abandonnée, et son rebase échouerait
  # à chaque passage. Elle reste possible en la nommant (entrée ref).
  if [ -z "${BRANCHE:-}" ]; then
    DATE_COMMIT=$(git log -1 --format=%ct "$SHA" 2>> "$LOG" || builtin echo 0)
    if [ $(( $(date +%s) - DATE_COMMIT )) -gt 172800 ]; then
      ANCIENNES=$((ANCIENNES+1)); noter "plus de 2 jours, ignorée (à nommer dans ref pour la reprendre)"; continue
    fi
  fi

  ok=1
  etape "fetch main" git fetch -q --no-tags origin "+refs/heads/main:refs/remotes/origin/main" || ok=0
  git checkout -q -B travail "$SHA" >> "$LOG" 2>&1 || ok=0
  if [ $ok = 1 ]; then
    base=$(git merge-base origin/main HEAD 2>> "$LOG") || ok=0
  fi
  if [ $ok = 1 ]; then
    git diff --name-only "$base" HEAD > "$RUNNER_TEMP/fichiers.txt"
    git diff --name-status --no-renames "$base" HEAD > "$RUNNER_TEMP/statuts.txt"
    cat "$RUNNER_TEMP/statuts.txt" >> "$LOG"
    interdits=$(grep -v -E '^(content/articles/[^/]+\.md|content/international/(en|de|es)/[a-z0-9-]+\.md|public/images/articles/[^/]+|public/llms\.txt|docs/seo/.+|scripts/banque_sujets\.py)$' "$RUNNER_TEMP/fichiers.txt" || true)
    if [ -n "$interdits" ]; then noter "fichiers hors du périmètre de la routine :"; builtin echo "$interdits" >> "$LOG"; ok=0; fi
  fi
  if [ $ok = 1 ]; then
    retirees=$(awk -F'\t' '$1 != "A" && $1 != "M" && $2 ~ /^content\/international\// {print $2}' "$RUNNER_TEMP/statuts.txt")
    if [ -n "$retirees" ]; then noter "page étrangère supprimée ou renommée (hors routine, au oui de Pierre) :"; builtin echo "$retirees" >> "$LOG"; ok=0; fi
  fi
  if [ $ok = 1 ]; then
    for langue in en de es; do
      neuves=$(awk -F'\t' -v d="content/international/$langue/" '$1 == "A" && index($2, d) == 1' "$RUNNER_TEMP/statuts.txt" | wc -l)
      if [ "$neuves" -gt 1 ]; then noter "$neuves pages neuves en $langue : une par langue et par passage au plus (oui de Pierre du 16/12/2026)"; ok=0; fi
    done
  fi
  if [ $ok = 1 ]; then
    slugs=$(grep -E '^content/articles/[^/]+\.md$' "$RUNNER_TEMP/fichiers.txt" | while read -r f; do [ -f "$f" ] && basename "$f" .md; done | tr '\n' ' ')
    pages=$(grep -E '^content/international/(en|de|es)/[a-z0-9-]+\.md$' "$RUNNER_TEMP/fichiers.txt" | while read -r f; do [ -f "$f" ] && builtin echo "$f"; done | tr '\n' ' ')
    # shellcheck disable=SC2086
    if [ $ok = 1 ] && [ -n "${slugs// /}" ]; then etape "contrôle des articles" node scripts/controle-articles.js --sources $slugs || ok=0; fi
    # shellcheck disable=SC2086
    if [ $ok = 1 ] && [ -n "${pages// /}" ]; then etape "contrôle des pages étrangères" node scripts/controle-international.js --sources $pages || ok=0; fi
  fi
  if [ $ok = 1 ]; then
    pousse=0
    for essai in 1 2 3 4; do
      etape "fetch main (essai $essai)" git fetch -q --no-tags origin "+refs/heads/main:refs/remotes/origin/main"
      if ! etape "rebase sur main" git rebase origin/main; then git rebase --abort >> "$LOG" 2>&1; break; fi
      if etape "push sur main (essai $essai)" git push -q origin HEAD:main; then pousse=1; break; fi
      sleep $((essai * 10))
    done
    if [ $pousse = 1 ]; then
      etape "suppression de la branche" git push -q origin --delete "$B" || true
      FAITES=$((FAITES+1))
    else
      ok=0
    fi
  fi
  if [ $ok = 0 ]; then
    ECHOUEES=$((ECHOUEES+1))
    [ -n "$ECHECS" ] && builtin echo "$SHA" >> "$ECHECS"
  fi
  git checkout -q main >> "$LOG" 2>&1
  git reset -q --hard origin/main >> "$LOG" 2>&1
done < "$RUNNER_TEMP/branches.txt"

dire "Intégration de la routine : $TOTAL branche(s) claude/ lue(s), $FAITES intégrée(s), $ECHOUEES en échec, $DEJA déjà en échec, $IGNOREES sans [routine-articles], $ANCIENNES de plus de 2 jours"
if [ "$FAITES" -gt 0 ]; then
  if lancer_mise_en_ligne; then dire "Mise en ligne lancée"; else dire "Mise en ligne NON lancée (elle partira à son prochain passage automatique)"; fi
fi
[ "$ECHOUEES" -eq 0 ] || exit 1
