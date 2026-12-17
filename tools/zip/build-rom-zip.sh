#!/usr/bin/env bash
# build-rom-zip.sh - assemble the flashable ColorOS 17 zip for Galaxy S20 (x1s).
#
# Layout and installer follow camzzz67/originos7-s20 (GPL-3.0-or-later):
#   super.img (deflate), boot.img, dtbo.img,
#   install-logical.sh, check-super.sh, images.sha256, FLASH-INFO.txt,
#   META-INF/com/google/android/update-binary, updater-script and the four
#   META-INF directory entries: 13 entries in total.
#
# Usage:
#   tools/zip/build-rom-zip.sh
#   tools/zip/build-rom-zip.sh --version v2 [--super FILE --boot FILE --dtbo FILE --out FILE]
#
# Defaults (profile v2):
#   super  work/super/super.img
#   boot   out/boot.img
#   dtbo   work/art/dtbo.img   (ArtisanROM DTBO table, 1,115,448 bytes)
#   out    ColorOS17-S20-v2.zip
#
# The three images are checked against the pinned sizes and SHA-256 of the
# selected profile (v2 default; v1 retained for the published zip, untouched)
# before anything is staged. No phone, flash or upload is done by this script.

set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"

SUPER="$ROOT/work/super/super.img"
BOOT="$ROOT/out/boot.img"
DTBO="$ROOT/work/art/dtbo.img"
OUT=""
VERSION="v2"

while [ $# -gt 0 ]; do
  case "$1" in
    --super) SUPER=$2; shift 2 ;;
    --boot) BOOT=$2; shift 2 ;;
    --dtbo) DTBO=$2; shift 2 ;;
    --out) OUT=$2; shift 2 ;;
    --version) VERSION=$2; shift 2 ;;
    -h|--help) sed -n '2,25p' "$0"; exit 0 ;;
    *) echo "build-rom-zip.sh: unexpected argument: $1" >&2; exit 2 ;;
  esac
done

EXPECTED_SUPER_SIZE=9382658048
EXPECTED_BOOT_SIZE=44994560
EXPECTED_BOOT_SHA=95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115
EXPECTED_DTBO_SIZE=1115448
EXPECTED_DTBO_SHA=7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea
SUPER_PARTITION=9437184000
GROUP_MAX=9432989696
GROUP_NAME=group_basic
BOOT_MAX=61865984

# name:size (pinned profiles)
case "$VERSION" in
  v1)
    OUT=${OUT:-"$ROOT/ColorOS17-S20.zip"}
    EXPECTED_SUPER_SHA=5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13
    PARTS="system:906604544 system_ext:976515072 product:161021952 vendor:1072431104 odm:540672 my_product:3045736448 my_stock:2623320064 my_region:72994816 my_manifest:372736 my_engineering:20480 my_heytap:4096 my_carrier:4096 my_bigball:4096"
    SUFFIX=""
    ;;
  v2)
    OUT=${OUT:-"$ROOT/ColorOS17-S20-v2.zip"}
    EXPECTED_SUPER_SHA=a14ea625a7bb181f05ddc6081eebf1a144c848f2b5730b2bbd6a50ddfe25763b
    PARTS="system:906612736 system_ext:976515072 product:161021952 vendor:1072431104 odm:540672 my_product:3045736448 my_stock:2623320064 my_region:72994816 my_manifest:372736 my_engineering:20480 my_heytap:4096 my_carrier:4096 my_bigball:4096"
    SUFFIX="-v2"
    ;;
  *) echo "build-rom-zip.sh: unknown version: $VERSION (expected v1 or v2)" >&2; exit 2 ;;
esac
PKG="$ROOT/work/pkg-$VERSION"
TMPZIP="$ROOT/.ColorOS17-S20$SUFFIX.zip.tmp"

for f in "$SUPER" "$BOOT" "$DTBO" \
         assets/update-binary assets/updater-script assets/install-logical.sh assets/check-super.sh; do
  [ -s "$f" ] || { echo "build-rom-zip.sh: missing or empty: $f" >&2; exit 2; }
done
for t in zip unzip sha256sum md5sum python3 sh awk sed; do
  command -v "$t" >/dev/null 2>&1 || { echo "build-rom-zip.sh: $t is required" >&2; exit 2; }
done

sz() { stat -c%s "$1"; }
sha() { sha256sum "$1" | cut -d' ' -f1; }

check_image() { # label path expected_size expected_sha max_size
  local label=$1 p=$2 es=$3 eh=$4 mx=${5:-0} s h
  s=$(sz "$p"); h=$(sha "$p")
  [ "$s" = "$es" ] || { echo "REFUS: $label is $s bytes, expected $es ($p)" >&2; exit 1; }
  [ "$h" = "$eh" ] || { echo "REFUS: $label sha256 is $h, expected $eh ($p)" >&2; exit 1; }
  if [ "$mx" != 0 ] && [ "$s" -gt "$mx" ]; then
    echo "REFUS: $label is $s bytes, partition limit is $mx" >&2; exit 1
  fi
  echo "  [ OK ] $label: $s bytes, sha256 $h"
}

echo "== 1. input images"
echo "free space before: $(df -h /workspace | awk 'NR==2 {print $4}') available on /workspace"
AVAIL=$(df -B1 /workspace | awk 'NR==2 {print $4}')
[ "$AVAIL" -ge 11500000000 ] || { echo "REFUS: $AVAIL bytes free, at least 11.5 GB are needed for the zip" >&2; exit 1; }
check_image super.img "$SUPER" "$EXPECTED_SUPER_SIZE" "$EXPECTED_SUPER_SHA" "$SUPER_PARTITION"
check_image boot.img "$BOOT" "$EXPECTED_BOOT_SIZE" "$EXPECTED_BOOT_SHA" "$BOOT_MAX"
check_image dtbo.img "$DTBO" "$EXPECTED_DTBO_SIZE" "$EXPECTED_DTBO_SHA" 8388608

echo "== 2. stage"
P="$PKG"
rm -rf "$P"
mkdir -p "$P/META-INF/com/google/android"
# Hard links avoid a second 9 GB copy on the same filesystem.
ln "$SUPER" "$P/super.img" 2>/dev/null || cp "$SUPER" "$P/super.img"
ln "$BOOT" "$P/boot.img" 2>/dev/null || cp "$BOOT" "$P/boot.img"
ln "$DTBO" "$P/dtbo.img" 2>/dev/null || cp "$DTBO" "$P/dtbo.img"
[ "$(sha "$P/super.img")" = "$EXPECTED_SUPER_SHA" ] || { echo "REFUS: staged super.img differs" >&2; exit 1; }
[ "$(sha "$P/boot.img")" = "$EXPECTED_BOOT_SHA" ] || { echo "REFUS: staged boot.img differs" >&2; exit 1; }
[ "$(sha "$P/dtbo.img")" = "$EXPECTED_DTBO_SHA" ] || { echo "REFUS: staged dtbo.img differs" >&2; exit 1; }

cp assets/update-binary "$P/META-INF/com/google/android/update-binary"
cp assets/updater-script "$P/META-INF/com/google/android/updater-script"
cp assets/install-logical.sh "$P/install-logical.sh"
cp assets/check-super.sh "$P/check-super.sh"
sed -i "s/EXPECTED_BYTES/$EXPECTED_SUPER_SIZE/" "$P/check-super.sh"
chmod 0755 "$P/META-INF/com/google/android/update-binary" "$P/install-logical.sh" "$P/check-super.sh"
chmod 0644 "$P/META-INF/com/google/android/updater-script"

UB="$P/META-INF/com/google/android/update-binary"
[ "$(head -n 1 "$UB")" = '#!/sbin/sh' ] || { echo "REFUS: update-binary must start with #!/sbin/sh" >&2; exit 1; }
[ "$(sz "$UB")" -lt 10000 ] || { echo "REFUS: update-binary is 10000 bytes or more" >&2; exit 1; }
grep -qF 'install-logical.sh' "$UB" || { echo "REFUS: update-binary does not call install-logical.sh" >&2; exit 1; }
grep -qF '/tmp/recovery.log' "$UB" || { echo "REFUS: update-binary does not log to /tmp/recovery.log" >&2; exit 1; }
grep -qF 'SM-G980F|SM-G981B' "$UB" || { echo "REFUS: update-binary has no model check" >&2; exit 1; }
for f in "$UB" "$P/install-logical.sh" "$P/check-super.sh"; do
  sh -n "$f" || { echo "REFUS: shell syntax error in $f" >&2; exit 1; }
done
grep -q "^EXPECTED=$EXPECTED_SUPER_SIZE$" "$P/check-super.sh" || { echo "REFUS: check-super.sh EXPECTED not filled" >&2; exit 1; }
if grep -Eq 'package_extract_file[[:space:]]*\([^)]*super\.img' "$P/META-INF/com/google/android/updater-script"; then
  echo "REFUS: updater-script extracts super.img with package_extract_file" >&2; exit 1
fi

echo "== 3. images.sha256 and FLASH-INFO.txt"
{
  printf '%s  %s  %s\n' "$EXPECTED_SUPER_SHA" "$EXPECTED_SUPER_SIZE" "super.img"
  printf '%s  %s  %s\n' "$EXPECTED_BOOT_SHA" "$EXPECTED_BOOT_SIZE" "boot.img"
  printf '%s  %s  %s\n' "$EXPECTED_DTBO_SHA" "$EXPECTED_DTBO_SIZE" "dtbo.img"
} > "$P/images.sha256"

{
  echo "FORMAT=1"
  echo "VERSION=$VERSION"
  echo "ROM=ColorOS17-S20"
  echo "BRANDING=for x1s by tt:@flobrg59"
  echo "TARGET=Samsung Galaxy S20 x1s (SM-G981B / SM-G980F)"
  echo "BASE=OnePlus 15 EU CPH2747_17.0.1.203(EX01), ColorOS 17, Android 17, SDK 37"
  echo "SUPER_PARTITION=$SUPER_PARTITION"
  echo "SUPER_IMAGE=$EXPECTED_SUPER_SIZE"
  echo "GROUP_NAME=$GROUP_NAME"
  echo "GROUP_MAX=$GROUP_MAX"
  echo "PARTITION_COUNT=13"
  for e in $PARTS; do
    echo "PARTITION ${e%%:*} ${e#*:}"
  done
  echo ""
  echo "ColorOS 17 for Galaxy S20 (x1s) - for x1s by tt:@flobrg59"
  echo "Version: $VERSION - base ColorOS 17.0.1.203(EX01), Android 17 / SDK 37"
  echo ""
  echo "This zip writes ONLY these partitions:"
  echo ""
  printf '  %-42s %s bytes\n' "super (one image, 13-partition table inside)" "$EXPECTED_SUPER_SIZE"
  printf '  %-42s %s bytes\n' "boot (ArtisanKRNL v5.0.0 + ColorOS fstab)" "$EXPECTED_BOOT_SIZE"
  printf '  %-42s %s bytes\n' "dtbo (ArtisanROM Aether 4.0.2 DTBO table)" "$EXPECTED_DTBO_SIZE"
  echo ""
  echo "The table inside super.img lists these 13 partitions in group_basic:"
  for e in $PARTS; do
    printf '  %-16s %14s bytes\n' "${e%%:*}" "${e#*:}"
  done
  echo ""
  echo "The group maximum is $GROUP_MAX bytes; the super partition is $SUPER_PARTITION bytes."
  echo "The image holds $EXPECTED_SUPER_SIZE bytes: $(( (SUPER_PARTITION - EXPECTED_SUPER_SIZE) / 1048576 )) MiB stay free."
  echo ""
  echo "Before the first write the installer reads FLASH-INFO.txt and runs check-super.sh."
  echo "It checks the model SM-G980F / SM-G981B, backs up boot and dtbo to"
  echo "/sdcard/ColorOS17-backup/ (or /tmp/ColorOS17-backup/ when /sdcard is not"
  echo "mounted), checks the real super partition size and the liblp table, writes"
  echo "super.img in one pass, reads it back, then writes and reads back boot.img"
  echo "and dtbo.img. Every log line is written to /tmp/recovery.log."
  echo ""
  echo "It does NOT write: vbmeta, metadata, userdata, bootloader, recovery,"
  echo "modem, EFS or any other partition."
  echo ""
  echo "Known limits: this port has never booted on a phone; secilc compilation,"
  if [ "$VERSION" = "v2" ]; then
    echo "netbpfload compat wrapper (uname 5.10.199 shim, static bpfloader_exec wrapper),"
  fi
  echo "APEX/linkerconfig, media.c2, IMS/radio and the RROs are unproven."
  echo ""
  echo "Install: TWRP > Install > $(basename "$OUT"). Format Data BEFORE the flash."
} > "$P/FLASH-INFO.txt"
[ "$(grep -c '^PARTITION ' "$P/FLASH-INFO.txt")" = 13 ] || { echo "REFUS: FLASH-INFO partition count" >&2; exit 1; }
grep -q "^FORMAT=1$" "$P/FLASH-INFO.txt" && grep -q "^VERSION=$VERSION$" "$P/FLASH-INFO.txt" \
  && grep -q "^SUPER_PARTITION=$SUPER_PARTITION$" "$P/FLASH-INFO.txt" \
  && grep -q "^SUPER_IMAGE=$EXPECTED_SUPER_SIZE$" "$P/FLASH-INFO.txt" \
  && grep -q "^GROUP_MAX=$GROUP_MAX$" "$P/FLASH-INFO.txt" \
  || { echo "REFUS: FLASH-INFO fields" >&2; exit 1; }

echo "== 4. zip (deflate -9; 4 directory entries + 9 files = 13 entries)"
rm -f "$TMPZIP"
(
  cd "$P"
  zip -9 -q "$TMPZIP" \
    META-INF/ META-INF/com/ META-INF/com/google/ META-INF/com/google/android/ \
    META-INF/com/google/android/update-binary META-INF/com/google/android/updater-script \
    install-logical.sh check-super.sh images.sha256 FLASH-INFO.txt \
    super.img boot.img dtbo.img
) || { echo "REFUS: zip failed" >&2; rm -f "$TMPZIP"; exit 1; }
unzip -tq "$TMPZIP" >/dev/null || { echo "REFUS: zip test failed" >&2; rm -f "$TMPZIP"; exit 1; }
ZCOUNT=$(unzip -Z1 "$TMPZIP" | wc -l)
[ "$ZCOUNT" = 13 ] || { echo "REFUS: zip has $ZCOUNT entries, expected 13" >&2; rm -f "$TMPZIP"; exit 1; }
mv -f "$TMPZIP" "$OUT"

ZSZ=$(sz "$OUT"); ZSHA=$(sha "$OUT"); ZMD5=$(md5sum "$OUT" | cut -d' ' -f1)
echo "== 5. result"
echo "zip: $OUT"
echo "size: $ZSZ bytes"
echo "sha256: $ZSHA"
echo "md5: $ZMD5"
echo "entries: $ZCOUNT"
unzip -l "$OUT"
echo "free space after: $(df -h /workspace | awk 'NR==2 {print $4}') available on /workspace"
