#!/usr/bin/env bash
# Rejoue les parcours maestro/ sur l'appareil déjà démarré (émulateur Android
# ou simulateur iOS, UDID dans l'environnement). Tout le détail (journal,
# captures, rapport JUnit) va dans resultats/, chiffré ensuite : le journal
# public ne montre que le verdict de chaque parcours.
#   PLATEFORME=android|ios  MAESTRO_FLOWS (vide = tous)
set -uo pipefail
mkdir -p resultats
MDP="Potager-$(openssl rand -hex 4)!"
echo "::add-mask::$MDP"
# Sans « : » ni « ? » (l'appli y met une espace insécable)
# Même texte sur les deux plateformes : chacune réagit au premier post du passage qu'elle trouve
TEXTE_POST="Banc Maestro ${RUN_ID:-0}, post de test pour les réactions."
if [ "$PLATEFORME" = android ]; then
  timeout 120 adb wait-for-device
  # PostHog injoignable depuis l'émulateur (même contrôle que lancer_claude.sh)
  r=$(adb shell ping -c 1 -W 2 eu.i.posthog.com 2>&1 | head -1)
  ip=$(printf '%s' "$r" | grep -oE '\(([0-9]{1,3}\.){3}[0-9]{1,3}\)' | head -1 | tr -d '()')
  case "$ip" in ""|0.0.0.0|127.*) echo "PostHog bloqué" ;; 10.0.2.2) [ -n "${SERVEUR_CA:-}" ] && echo "PostHog remplacé" || exit 1 ;; *) echo "PostHog joignable ($ip) : arrêt"; exit 1 ;; esac
  if [ "$(adb shell getprop persist.sys.locale | tr -d '\r')" != "${LANGUE_TEL:-fr-FR}" ]; then
    # Appels bornés (18/11 : bloqué ici jusqu'à la limite du job, comme lancer_claude.sh)
    timeout 60 adb root >/dev/null 2>&1; sleep 3; timeout 120 adb wait-for-device
    timeout 30 adb shell "setprop persist.sys.locale ${LANGUE_TEL:-fr-FR}; setprop ctl.restart zygote"
    sleep 10; timeout 120 adb wait-for-device
    for i in $(seq 1 60); do [ "$(timeout 10 adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 3; done
    if [ "$(timeout 10 adb shell getprop sys.boot_completed | tr -d '\r')" != 1 ]; then
      echo "redémarrage de zygote bloqué : redémarrage complet de l'émulateur"
      timeout 60 adb reboot; sleep 20; timeout 300 adb wait-for-device
      for i in $(seq 1 100); do [ "$(timeout 10 adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 3; done
    fi
  fi
  # Téléphone étroit (360 points), clavier du téléphone à l'écran, pas de fenêtre du système
  [ "${BOUTONS:-}" = oui ] && adb shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.threebutton && sleep 5
  [ -n "${DENSITE:-}" ] && adb shell wm density "$DENSITE"
  [ -n "${TEXTE:-}" ] && adb shell settings put system font_scale "$TEXTE"
  adb shell "settings put secure show_ime_with_hard_keyboard 1; settings put secure stylus_handwriting_enabled 0; settings put global hide_error_dialogs 1; settings put system screen_off_timeout 1800000; settings put global heads_up_notifications_enabled 0"
  timeout 60 adb root >/dev/null 2>&1; sleep 3; timeout 60 adb wait-for-device
  if [ -n "${SERVEUR_CA:-}" ]; then bash outils/android/autorite.sh "$SERVEUR_CA" > resultats/autorite.log 2>&1; grep -q '\.0$' resultats/autorite.log && echo "serveur d'essai accepté" || { echo "certificat refusé par l'émulateur"; exit 1; }; fi
  [ -n "${FUSEAU:-}" ] && adb shell "setprop persist.sys.timezone $FUSEAU; cmd alarm set-timezone $FUSEAU" >/dev/null 2>&1
  [ -n "${DECALE:-}" ] && adb shell "settings put global auto_time 0; date @$(( $(date +%s) + DECALE * 3600 ))" && echo "horloge avancée de $DECALE h"
  [ -n "${POSITION:-}" ] && adb emu geo fix "${POSITION#*,}" "${POSITION%,*}" >/dev/null 2>&1
  # moteur de dessin des vues : lu au démarrage de chaque appli
  [ -n "${RENDU:-}" ] && timeout 20 adb shell setprop debug.hwui.renderer "$RENDU"
  timeout 300 adb install -r app.apk >/dev/null || { echo "installation impossible"; exit 1; }
  adb logcat -G 16M; adb logcat -c
  python3 outils/android/doigt.py 8765 > resultats/doigt.log 2>&1 &
  DOIGT=$!; trap 'kill $DOIGT 2>/dev/null' EXIT
  APPAREIL_OPT=()
else
  ip=$(dscacheutil -q host -a name eu.i.posthog.com | awk '/ip_address/{print $2; exit}')
  if [ -n "${SERVEUR_CA:-}" ]; then
    BON=; for i in 1 2 3 4 5; do curl -s -m 15 --cacert "$SERVEUR_CA" https://eu.i.posthog.com/flags/ | grep -q '"requestId":"banc"' && { BON=1; break; }; sleep 5; done
    [ -n "$BON" ] || { echo "PostHog n'est pas remplacé : arrêt"; exit 1; }
    echo "PostHog remplacé"; xcrun simctl keychain "$UDID" add-root-cert "$SERVEUR_CA"
    for i in $(seq 1 12); do [ "$(sysctl -n vm.loadavg | awk '{print int($2)}')" -lt 8 ] && break; sleep 10; done; echo "charge : $(sysctl -n vm.loadavg)"
  else
    if curl -s -m 8 -o /dev/null https://eu.i.posthog.com/decide/; then echo "PostHog joignable : arrêt"; exit 1; fi
    echo "PostHog bloqué"
  fi
  if [ -n "${DECALE:-}" ]; then
    sudo systemsetup -setusingnetworktime off >/dev/null 2>&1
    sudo date -u "$(date -u -r $(( $(date +%s) + DECALE * 3600 )) +%m%d%H%M%Y.%S)"
    remettre() { sudo date -u "$(date -u -r $(( $(date +%s) - DECALE * 3600 )) +%m%d%H%M%Y.%S)"; sudo systemsetup -setusingnetworktime on; } >/dev/null 2>&1
    trap remettre EXIT
  fi
  APPDIR=$(find app -maxdepth 3 -name "*.app" -type d | head -1)
  [ -n "${LANGUE_TEL:-}" ] && xcrun simctl spawn "$UDID" defaults write -g AppleLanguages -array "$LANGUE_TEL" && xcrun simctl spawn "$UDID" defaults write -g AppleLocale "${LANGUE_TEL/-/_}"
  xcrun simctl install "$UDID" "$APPDIR" || { echo "installation impossible"; exit 1; }
  [ -n "${POSITION:-}" ] && xcrun simctl location "$UDID" set "$POSITION" 2>/dev/null
  APPAREIL_OPT=(--device "$UDID")
  # Les gestes que Maestro ne sait pas faire (tour dessiné au doigt) : outils/ios/doigt.py
  UDID="$UDID" python3 outils/ios/doigt.py 8765 > resultats/doigt.log 2>&1 &
  DOIGT=$!; trap 'kill $DOIGT 2>/dev/null; [ -z "${DECALE:-}" ] || remettre' EXIT
fi
# Plus aucun post de test dans la Communauté (règle de Pierre, 19/11) :
# le parcours des réactions est rangé dans maestro/archives/.
FLOWS=()
for f in ${MAESTRO_FLOWS//,/ }; do FLOWS+=("maestro/$f.yaml"); done
[ ${#FLOWS[@]} -eq 0 ] && FLOWS=(maestro/)
maestro "${APPAREIL_OPT[@]}" test "${FLOWS[@]}" \
  -e EMAIL="success+maestro-${PLATEFORME}-${RUN_ID:-0}@simulator.amazonses.com" \
  -e LIEU_CHOISI="${LIEU_CHOISI:-oui}" -e MOT_DE_PASSE="$MDP" -e TEXTE_POST="$TEXTE_POST" \
  --format junit --output resultats/rapport.xml --test-output-dir resultats/sortie \
  > resultats/maestro.log 2>&1
CODE=$?
find . -name '*.mp4' -not -path './resultats/*' -exec mv {} resultats/ \; 2>/dev/null
[ "$PLATEFORME" = android ] && {
  # tout est borné : quand l'émulateur meurt, adb attend sans fin
  timeout 20 adb shell true 2>/dev/null || echo "ÉMULATEUR PERDU : le parcours ne juge pas l'appli"
  timeout 60 adb logcat -d -s ReactNativeJS AndroidRuntime > resultats/logcat.txt 2>/dev/null
  timeout 60 adb logcat -b crash -d > resultats/plantage.log 2>/dev/null
  timeout 60 adb logcat -d 2>/dev/null | grep -iE 'skia|reanimated|worklet|UnsatisfiedLink|ANR in|Fatal signal' | tail -3000 > resultats/skia.txt
  timeout 30 adb exec-out screencap -p > resultats/fin.png 2>/dev/null
  { timeout 20 adb shell "wm size; wm density; getprop ro.build.version.release; getprop debug.hwui.renderer"; timeout 20 adb shell getevent -pl; } > resultats/telephone.txt 2>/dev/null
  grep -q com.hortenia.app resultats/plantage.log && echo "PLANTAGE relevé"
}
[ "$PLATEFORME" = ios ] && {
  mkdir -p resultats/rapports; find ~/Library/Logs/DiagnosticReports -name '*.ips' -mmin -90 2>/dev/null | grep -iE 'vernelia|hortenia' | while read -r f; do cp "$f" resultats/rapports/; done
  [ -n "$(ls resultats/rapports)" ] && echo "PLANTAGE relevé"
  xcrun simctl spawn "$UDID" log show --last 60m --style compact --predicate 'process CONTAINS[c] "vernelia" OR process CONTAINS[c] "hortenia"' 2>/dev/null | grep -iE 'skia|reanimated|worklet|fatal|terminat' | tail -3000 > resultats/skia.txt
}
python3 - <<'PY' | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
import xml.etree.ElementTree as ET, os
plat = os.environ.get("PLATEFORME")
try:
    cas = ET.parse("resultats/rapport.xml").getroot().iter("testcase")
except Exception:
    print(f"- {plat} : pas de rapport Maestro (voir maestro.log, chiffré)"); raise SystemExit
for c in cas:
    ko = c.find("failure") is not None or c.find("error") is not None
    print(f"- {plat} : {c.get('name')} : {'ÉCHEC' if ko else 'réussi'} ({float(c.get('time') or 0):.0f} s)")
PY
exit $CODE
