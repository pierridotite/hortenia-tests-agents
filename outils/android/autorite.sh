#!/usr/bin/env bash
# Le certificat du serveur d'essai, accepté par l'émulateur (adb root) :
#   autorite.sh <ca.pem>      Android 14 et plus lisent /apex/com.android.conscrypt/cacerts
H=$(openssl x509 -subject_hash_old -noout -in "$1").0
timeout 30 adb push "$1" "/data/local/tmp/$H" >/dev/null
# zygote peut redémarrer pendant ce temps : jusqu'à quatre essais
for essai in 1 2 3 4; do
R=$(timeout 60 adb shell "
D=/data/local/tmp/autorites; rm -rf \$D; mkdir -p \$D
cp /apex/com.android.conscrypt/cacerts/* \$D/ 2>/dev/null || cp /system/etc/security/cacerts/* \$D/
cp /data/local/tmp/$H \$D/
L=\$(ls -Zd /system/etc/security/cacerts | grep -o 'u:object_r:[a-z_]*:s0'); echo "étiquette \$L" # celle d'origine : elle change selon la version d'Android
mount -t tmpfs tmpfs /system/etc/security/cacerts; cp \$D/* /system/etc/security/cacerts/
chown root:root /system/etc/security/cacerts/*; chmod 644 /system/etc/security/cacerts/*; chcon \$L /system/etc/security/cacerts /system/etc/security/cacerts/*
for p in 1 \$(pidof zygote) \$(pidof zygote64); do nsenter --mount=/proc/\$p/ns/mnt -- /bin/mount --bind /system/etc/security/cacerts /apex/com.android.conscrypt/cacerts; done
A=/apex/com.android.conscrypt/cacerts; [ -d \$A ] || A=/system/etc/security/cacerts # Android 13 et avant
nsenter --mount=/proc/\$(pidof zygote64)/ns/mnt -- ls \$A/$H || ls \$A/$H
" 2>&1); echo "$R"
grep -q "cacerts/$H\$" <<< "$R" && break; sleep 8
done
