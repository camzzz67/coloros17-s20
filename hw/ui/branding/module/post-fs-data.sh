#!/system/bin/sh
# Re-applique le branding au demarrage (Magisk / KernelSU avec resetprop).
# Les deux cles sont lues par Settings ColorOS pour la version/numero de build.

VALUE='for x1s by tt:@flobrg59'

RP=
for c in /system/bin/resetprop /data/adb/ksu/bin/resetprop /data/adb/magisk/resetprop; do
    if [ -x "$c" ]; then RP="$c"; break; fi
done
if [ -z "$RP" ] && command -v resetprop >/dev/null 2>&1; then
    RP=$(command -v resetprop)
fi
if [ -z "$RP" ] && [ -x /data/adb/magisk/magisk ]; then
    RP="/data/adb/magisk/magisk resetprop"
fi
[ -n "$RP" ] || exit 0

$RP -n ro.build.display.id "$VALUE"
$RP -n ro.build.display.id.show "$VALUE"
exit 0
