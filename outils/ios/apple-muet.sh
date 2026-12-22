#!/usr/bin/env bash
# À lancer avant de démarrer le simulateur. Sur les Mac de GitHub, un iPhone
# simulé n'a pas de certificat (« Client is not supported ») : son service de
# notifications se connecte aux serveurs d'Apple, abandonne, et recommence vingt
# fois par seconde. La charge du Mac monte à 700 et une appli met plus de trente
# secondes à démarrer : iOS la tue. Ces serveurs mènent donc à une adresse qui
# ne répond pas (192.0.2.1, réservée aux exemples). Les notifications locales et
# `simctl push` n'en ont pas besoin.
set -uo pipefail
MUETTE=192.0.2.1
{
  echo "$MUETTE init.sandbox.push.apple.com courier.sandbox.push.apple.com init.push.apple.com courier.push.apple.com"
  for n in $(seq 0 50); do echo "$MUETTE $n-courier.sandbox.push.apple.com $n-courier.push.apple.com"; done
} | sudo tee -a /etc/hosts >/dev/null
sudo dscacheutil -flushcache
sudo killall -HUP mDNSResponder || true
# l'indexation du disque ne sert à rien ici et prend un cœur
sudo mdutil -a -i off >/dev/null 2>&1 || true
