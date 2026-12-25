#!/usr/bin/env bash
# Un serveur d'essai sur cette machine, sur une base vide, à la place de la
# production : lu dans le dépôt privé (JETON, lecture seule), rien n'en est
# affiché. Le téléphone et les outils n'atteignent plus que lui.
#   serveur.sh <branche ou commit>     (T53, DRAPEAUX : voir le script privé)
set -uo pipefail
REF=$1; J=$PWD/resultats/serveur; C=$RUNNER_TEMP/prive; D=$RUNNER_TEMP/serveur; mkdir -p "$J" "$C"
[[ "$REF" =~ ^[A-Za-z0-9._/-]+$ ]] || { echo "ref illisible"; exit 1; }
ENTETE=$(printf 'x-access-token:%s' "$JETON" | base64 | tr -d '\n'); echo "::add-mask::$ENTETE"
( cd "$C" && git init -q . && git config http.extraheader "AUTHORIZATION: basic $ENTETE" &&
  git remote add origin https://github.com/pierridotite/Hortenia && git sparse-checkout set --no-cone '/Backend/Database-server/' '/tools/banc-serveur/' &&
  git fetch -q --no-tags --depth 1 --filter=blob:none origin "$REF" && git checkout -q --detach FETCH_HEAD; X=$?
  git config --unset http.extraheader; exit $X ) > "$J/code.log" 2>&1 || { echo "lecture du dépôt privé impossible (journal chiffré)"; exit 1; }
echo "code lu"
# Android : seule l'horloge du serveur avance ici, celle du téléphone dans lancer_maestro.sh ; un Mac avance en entier
[ -n "${DECALE:-}" ] && [ "$(uname)" != Darwin ] && echo $((DECALE * 3600000)) > "$J/avance"
VRAIES=$(dig +short A admin.hortenia.com @8.8.8.8 | grep -E '^[0-9.]+$')
bash "$C/tools/banc-serveur/lancer.sh" "$J" "$D" > "$J/lancer.log" 2>&1 || { echo "serveur d'essai : ÉCHEC (journal chiffré)"; exit 1; }
CA=$D/cert/ca.pem
sudo sed -i.avant '/posthog\.com/d' /etc/hosts
printf '127.0.0.1 admin.hortenia.com\n127.0.0.1 eu.i.posthog.com\n127.0.0.1 eu-assets.i.posthog.com\n' | sudo tee -a /etc/hosts >/dev/null
# Maestro (Java), curl et Python acceptent ce serveur-là
for k in "${JAVA_HOME:-/x}/lib/security/cacerts"; do [ -f "$k" ] && sudo "$JAVA_HOME/bin/keytool" -importcert -noprompt -alias banc -file "$CA" -keystore "$k" -storepass changeit >> "$J/ca.log" 2>&1; done
if [ "$(uname)" = Darwin ]; then
  cat "$CA" | sudo tee -a /etc/ssl/cert.pem >/dev/null
  sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder || true
else
  sudo cp "$CA" /usr/local/share/ca-certificates/banc.crt; sudo update-ca-certificates >> "$J/ca.log" 2>&1
  echo "SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt" >> "$GITHUB_ENV"
  sudo sed -i 's#^address=/posthog.com/0.0.0.0#address=/posthog.com/10.0.2.2#; /posthog.com\/::/d' /etc/dnsmasq.d/hortenia.conf
  printf 'no-hosts\naddress=/admin.hortenia.com/10.0.2.2\n' | sudo tee -a /etc/dnsmasq.d/hortenia.conf >/dev/null
  sudo systemctl restart dnsmasq
  for ip in $VRAIES; do sudo iptables -I OUTPUT -d "$ip" -m owner ! --uid-owner 0 -j REJECT; done
  [ "$(dig +short admin.hortenia.com @127.0.0.1)" = 10.0.2.2 ] || { echo "le nom ne mène pas au serveur d'essai : arrêt"; exit 1; }
fi
curl -s -m 10 --cacert "$CA" https://eu.i.posthog.com/flags/ | grep -q '"requestId":"banc"' || { echo "le serveur d'essai ne répond pas à la place du vrai : arrêt"; exit 1; }
if [[ "${TEMPS:-}" =~ ^[a-z]+$ ]]; then
  curl -s -m 10 "http://127.0.0.1:8098/meteo?temps=$TEMPS" >/dev/null; sleep 6
  for i in $(seq 1 30); do curl -s -m 5 --cacert "$CA" https://admin.hortenia.com/health >/dev/null && break; sleep 2; done; echo "temps demandé : $TEMPS"
fi
echo "SERVEUR_CA=$CA" >> "$GITHUB_ENV"
echo "serveur d'essai en place"
