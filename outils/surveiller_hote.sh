#!/usr/bin/env bash
# Relève toutes les 5 s la mémoire et le CPU de qemu et la mémoire du runner ;
# à la disparition de qemu, garde la fin du journal du noyau (OOM ou non).
mkdir -p /tmp/hote
vu=0
while true; do
  t=$(date -u +%H:%M:%S)
  mem=$(free -m | awk '/Mem:/{print "used="$3" free="$4" avail="$7}')
  sw=$(free -m | awk '/Swap:/{print "swap_used="$3}')
  p=$(pgrep -f qemu-system | head -1)
  if [ -n "$p" ]; then
    vu=1
    echo "$t qemu=$p rss_kb,pcpu=$(ps -o rss=,pcpu= -p "$p" | xargs) | $mem $sw"
  else
    echo "$t qemu absent | $mem $sw"
    if [ "$vu" = 1 ]; then
      sudo dmesg -T | tail -80 > /tmp/hote/dmesg-perte.txt 2>&1
      echo "$t perte de qemu, dmesg gardé"
      vu=2
    fi
  fi
  sleep 5
done
