#!/usr/bin/env bash
# test-installer.sh - white-box tests for the ColorOS 17 x1s installer scripts.
#
# No phone and no write to a real partition.  Tests:
#   1. sh -n on the three shell scripts (check-super copied with EXPECTED filled)
#   2. static markers: model check, abort codes, backup, log, 13 partitions,
#      no package_extract_file on super.img
#   3. check-super.sh against the real zip and a sparse 9,437,184,000-byte super
#      file: accept (0), too-small device (14), missing device (11), missing zip (13)
#   4. update-binary refuses a wrong model (E3004, exit 3) and a missing zip (exit 3)
#   5. install-logical.sh backup then refusal on a missing super device (42)
#   6. install-logical.sh full super route on a small fixture zip (1 MiB super
#      prefix with the real liblp table): backup, table check, write, read-back (0)
#
# Usage: tools/verify/test-installer.sh [ColorOS17-S20.zip]

set -u
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd) || exit 2
cd "$ROOT" || exit 2
ZIP=${1:-ColorOS17-S20.zip}
for t in unzip zip python3 sh awk sed sha256sum dd truncate stat head cut; do
  command -v "$t" >/dev/null 2>&1 || { echo "test-installer: $t is missing" >&2; exit 2; }
done
[ -f "$ZIP" ] || { echo "test-installer: no zip: $ZIP" >&2; exit 2; }
for f in assets/update-binary assets/updater-script assets/install-logical.sh assets/check-super.sh; do
  [ -f "$f" ] || { echo "test-installer: missing $f" >&2; exit 2; }
done

WORK=$(mktemp -d "${TMPDIR:-/tmp}/coloros-installer-test.XXXXXX") || exit 2
trap 'rm -rf "$WORK"' EXIT HUP INT TERM
BIN="$WORK/bin"; mkdir -p "$BIN"
PASS=0; FAIL=0; RC=0
ok() { PASS=$((PASS + 1)); echo "PASS  $*"; }
bad() { FAIL=$((FAIL + 1)); echo "FAIL  $*"; RC=1; }
expect_rc() { # label expected actual
  if [ "$3" = "$2" ]; then ok "$1 (exit $3)"; else bad "$1 (exit $3, want $2)"; fi
}
expect_grep() { # label pattern file
  if grep -qF -- "$2" "$3"; then ok "$1"; else bad "$1 (missing '$2')"; fi
}

# ---------------------------------------------------------------- 1. sh -n
sed "s/EXPECTED_BYTES/9382658048/" assets/check-super.sh > "$WORK/check-super-real.sh"
for f in assets/update-binary assets/install-logical.sh "$WORK/check-super-real.sh"; do
  if sh -n "$f" 2>"$WORK/shn.err"; then ok "sh -n $(basename "$f")"
  else bad "sh -n $(basename "$f"): $(cat "$WORK/shn.err")"; fi
done

# ------------------------------------------------------------ 2. static
UB=assets/update-binary; UP=assets/updater-script
IL=assets/install-logical.sh; CS=assets/check-super.sh
[ "$(head -n 1 "$UB")" = '#!/sbin/sh' ] && ok "update-binary starts #!/sbin/sh" || bad "update-binary shebang"
[ "$(stat -c%s "$UB")" -lt 10000 ] && ok "update-binary < 10000 bytes" || bad "update-binary size"
expect_grep "update-binary checks SM-G980F / SM-G981B" 'SM-G980F|SM-G981B' "$UB"
expect_grep "update-binary logs /tmp/recovery.log" '/tmp/recovery.log' "$UB"
expect_grep "update-binary backs up to ColorOS17-backup" 'ColorOS17-backup' "$UB"
expect_grep "update-binary calls check-super.sh" 'check-super.sh' "$UB"
expect_grep "update-binary calls install-logical.sh" 'install-logical.sh' "$UB"
expect_grep "updater-script model SM-G980F" 'SM-G980F' "$UP"
expect_grep "updater-script model SM-G981B" 'SM-G981B' "$UP"
expect_grep "updater-script abort E3004" 'E3004' "$UP"
expect_grep "updater-script backup boot/dtbo" 'ColorOS17-backup' "$UP"
expect_grep "updater-script writes boot" 'boot.img' "$UP"
expect_grep "updater-script writes dtbo" 'dtbo.img' "$UP"
if grep -Eq 'package_extract_file[[:space:]]*\([^)]*super\.img' "$UP"; then
  bad "updater-script has no package_extract_file(super.img)"
else ok "updater-script has no package_extract_file(super.img)"; fi
expect_grep "install-logical.sh logs /tmp/recovery.log" 'LOG=/tmp/recovery.log' "$IL"
expect_grep "install-logical.sh backs up to ColorOS17-backup" 'ColorOS17-backup' "$IL"
for p in system system_ext product vendor odm my_product my_stock my_region my_manifest my_engineering my_heytap my_carrier my_bigball; do
  grep -q "$p" "$IL" || bad "install-logical.sh missing partition $p"
done
ok "install-logical.sh names all 13 partitions"
expect_grep "check-super.sh parses geometry at 4096" 'b[4097] != 103' "$CS"
expect_grep "check-super.sh parses header at 12288" 'base = 12288' "$CS"

# ------------------------------------------------- 3. check-super.sh real zip
mkdir -p "$WORK/dev"
SUPER9="$WORK/dev/super"
truncate -s 9437184000 "$SUPER9"
SUPER_DEV="$SUPER9" ZIPFILE="$ZIP" sh "$WORK/check-super-real.sh" > "$WORK/cs-ok.log" 2>&1
expect_rc "check-super accepts the real zip and a 9,437,184,000-byte super" 0 $?
expect_grep "check-super printed ok" 'super size check: ok' "$WORK/cs-ok.log"
SUPERSMALL="$WORK/dev/super-small"
truncate -s 8000000000 "$SUPERSMALL"
SUPER_DEV="$SUPERSMALL" ZIPFILE="$ZIP" sh "$WORK/check-super-real.sh" > "$WORK/cs-small.log" 2>&1
expect_rc "check-super refuses a super partition of another size" 14 $?
SUPER_DEV="$WORK/dev/absent" ZIPFILE="$ZIP" sh "$WORK/check-super-real.sh" > "$WORK/cs-none.log" 2>&1
expect_rc "check-super refuses a missing super device" 11 $?
SUPER_DEV="$SUPER9" ZIPFILE="$WORK/nope.zip" sh "$WORK/check-super-real.sh" > "$WORK/cs-nozip.log" 2>&1
expect_rc "check-super refuses a missing zip" 13 $?

# ---------------------------------------------------- 4. update-binary model
cat > "$BIN/getprop" <<'EOF'
#!/bin/sh
case "${1:-}" in
  ro.boot.em.model) printf '%s\n' "${FAKE_MODEL:-}" ;;
  ro.product.device) printf '%s\n' "${FAKE_DEVICE:-}" ;;
  *) printf '\n' ;;
esac
EOF
chmod +x "$BIN/getprop"
rm -f /tmp/restore.zip
PATH="$BIN:$PATH" FAKE_MODEL=SM-G999X FAKE_DEVICE=notx1s ZIPFILE= sh assets/update-binary > "$WORK/ub-badmodel.log" 2>&1
expect_rc "update-binary refuses a wrong model before any write" 3 $?
expect_grep "update-binary wrong model says E3004" 'E3004' "$WORK/ub-badmodel.log"
PATH="$BIN:$PATH" FAKE_MODEL=SM-G981B FAKE_DEVICE=x1s ZIPFILE="$WORK/nope.zip" sh assets/update-binary > "$WORK/ub-nozip.log" 2>&1
expect_rc "update-binary refuses a missing zip before any write" 3 $?
expect_grep "update-binary missing zip says E3003" 'E3003' "$WORK/ub-nozip.log"

# ------------------------------------------- 5/6. install-logical.sh benches
cat > "$BIN/blockdev" <<'EOF'
#!/bin/sh
[ "${1:-}" = "--getsize64" ] || exit 1
[ -n "${2:-}" ] || exit 1
exec stat -c%s "$2"
EOF
chmod +x "$BIN/blockdev"
sed -e "s|/dev/block/by-name|$WORK/dev|g" \
    -e "s|LOG=/tmp/recovery.log|LOG=$WORK/recovery.log|g" \
    -e "s|/sdcard/ColorOS17-backup|$WORK/sdcard/ColorOS17-backup|g" \
    -e "s|/tmp/ColorOS17-backup|$WORK/tmp/ColorOS17-backup|g" \
    -e 's/\[ -b "\$REAL" \]/[ -e "$REAL" ]/' \
    assets/install-logical.sh > "$WORK/install-test.sh"
sh -n "$WORK/install-test.sh" && ok "sh -n adapted install-logical.sh" || bad "adapted install-logical.sh syntax"

# 5. backup then refusal: boot and dtbo present, super absent
mkdir -p "$WORK/dev2"
printf 'COLOROS17-TEST-BOOT-BACKUP\n' > "$WORK/dev2/boot"
printf 'COLOROS17-TEST-DTBO-BACKUP\n' > "$WORK/dev2/dtbo"
sed -e "s|/dev/block/by-name|$WORK/dev2|g" \
    -e "s|LOG=/tmp/recovery.log|LOG=$WORK/recovery2.log|g" \
    -e "s|/sdcard/ColorOS17-backup|$WORK/sdcard2/ColorOS17-backup|g" \
    -e "s|/tmp/ColorOS17-backup|$WORK/tmp2/ColorOS17-backup|g" \
    -e 's/\[ -b "\$REAL" \]/[ -e "$REAL" ]/' \
    assets/install-logical.sh > "$WORK/install-test2.sh"
PATH="$BIN:$PATH" ZIPFILE="$ZIP" sh "$WORK/install-test2.sh" > "$WORK/il-refuse.log" 2>&1
expect_rc "install-logical backs up then refuses a missing super device" 42 $?
BK=$(grep -o "$WORK/[a-z0-9/]*ColorOS17-backup" "$WORK/recovery2.log" | head -n 1)
if [ -n "$BK" ] && cmp -s "$WORK/dev2/boot" "$BK/boot.img" && cmp -s "$WORK/dev2/dtbo" "$BK/dtbo.img"; then
  ok "install-logical backup holds boot and dtbo before refusal"
else bad "install-logical backup files"; fi
expect_grep "install-logical refusal says code 42" 'code 42' "$WORK/recovery2.log"
[ ! -e "$WORK/dev2/super" ] && ok "install-logical wrote no super on refusal" || bad "install-logical touched super on refusal"

# 6. full super route on fixture zip: 1 MiB super prefix, real table
FIX="$WORK/fixture"; mkdir -p "$FIX"
python3 - "$ZIP" "$FIX" <<'PY'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
out = sys.argv[2]
with z.open("super.img") as f, open(out + "/super.img", "wb") as o:
    o.write(f.read(1 << 20))
for n in ("boot.img", "dtbo.img"):
    with z.open(n) as f, open(out + "/" + n, "wb") as o:
        while True:
            b = f.read(4 << 20)
            if not b:
                break
            o.write(b)
with z.open("FLASH-INFO.txt") as f:
    info = f.read().decode()
info = info.replace("SUPER_IMAGE=9382658048", "SUPER_IMAGE=1048576")
open(out + "/FLASH-INFO.txt", "w").write(info)
PY
(
  cd "$FIX"
  sha256sum super.img boot.img dtbo.img | while read -r h n; do
    printf '%s  %s  %s\n' "$h" "$(stat -c%s "$n")" "$n"
  done > images.sha256
  zip -q "$WORK/fixture.zip" FLASH-INFO.txt images.sha256 super.img
)
sed "s/EXPECTED_BYTES/1048576/" assets/check-super.sh > "$WORK/check-super-fix.sh"
mkdir -p "$WORK/dev3"
truncate -s 9437184000 "$WORK/dev3/super"
SUPER_DEV="$WORK/dev3/super" ZIPFILE="$WORK/fixture.zip" sh "$WORK/check-super-fix.sh" > "$WORK/cs-fix.log" 2>&1
expect_rc "check-super accepts the fixture zip with a 1 MiB super" 0 $?
printf 'COLOROS17-TEST-BOOT-FIXTURE\n' > "$WORK/dev3/boot"
printf 'COLOROS17-TEST-DTBO-FIXTURE\n' > "$WORK/dev3/dtbo"
sed -e "s|/dev/block/by-name|$WORK/dev3|g" \
    -e "s|LOG=/tmp/recovery.log|LOG=$WORK/recovery3.log|g" \
    -e "s|/sdcard/ColorOS17-backup|$WORK/sdcard3/ColorOS17-backup|g" \
    -e "s|/tmp/ColorOS17-backup|$WORK/tmp3/ColorOS17-backup|g" \
    -e 's/\[ -b "\$REAL" \]/[ -e "$REAL" ]/' \
    assets/install-logical.sh > "$WORK/install-test3.sh"
PATH="$BIN:$PATH" ZIPFILE="$WORK/fixture.zip" sh "$WORK/install-test3.sh" > "$WORK/il-ok.log" 2>&1
expect_rc "install-logical writes super, reads it back, backs up boot/dtbo" 0 $?
expect_grep "install-logical fixture logs read-back ok" 'read back ok: super' "$WORK/recovery3.log"
if [ "$(head -c 1048576 "$WORK/dev3/super" | sha256sum | cut -d' ' -f1)" = "$(sha256sum "$FIX/super.img" | cut -d' ' -f1)" ]; then
  ok "fixture super device holds the written 1 MiB image"
else bad "fixture super device content"; fi
BK3=$(grep -o "$WORK/[a-z0-9/]*ColorOS17-backup" "$WORK/recovery3.log" | head -n 1)
if [ -n "$BK3" ] && cmp -s "$WORK/dev3/boot" "$BK3/boot.img" && cmp -s "$WORK/dev3/dtbo" "$BK3/dtbo.img"; then
  ok "fixture backup holds original boot and dtbo"
else bad "fixture backup files"; fi

echo "test-installer: $PASS passed, $FAIL failed"
exit "$RC"
