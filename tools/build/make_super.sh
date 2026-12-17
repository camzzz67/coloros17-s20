#!/usr/bin/env bash
# make_super.sh - rebuild the 13-partition ColorOS 17 super.img (x1s).
#
# Inputs: work/images/<partition>.img for the 13 partitions listed below.
# Output: work/super/super.img, cut to 9,382,658,048 bytes (device
# 9,437,184,000 minus the 52 MiB safety margin).
#
# Tools: lpmake and lpdumps (liblp / Android sparse tools). Set LPMAKE/LPDUMPS
# to override the binaries; by default they are taken from PATH.
#
# This script consumes the images in work/images/ one by one (fill_super.py
# deletes each source image after a verified read-back, unless --keep-images).
# Run tools/zip/build-rom-zip.sh afterwards to pack the zip.
#
# Usage:
#   LPMAKE=/path/to/lpmake LPDUMPS=/path/to/lpdumps tools/build/make_super.sh
#   tools/build/make_super.sh --keep-images

set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"

KEEP=0
while [ $# -gt 0 ]; do
  case "$1" in
    --keep-images) KEEP=1; shift ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    *) echo "make_super.sh: unexpected argument: $1" >&2; exit 2 ;;
  esac
done

LPMAKE=${LPMAKE:-lpmake}
LPDUMPS=${LPDUMPS:-lpdumps}
command -v "$LPMAKE" >/dev/null 2>&1 || { echo "make_super.sh: lpmake not found ($LPMAKE)" >&2; exit 2; }
command -v "$LPDUMPS" >/dev/null 2>&1 || { echo "make_super.sh: lpdumps not found ($LPDUMPS)" >&2; exit 2; }

ORDER="system system_ext product vendor odm my_product my_stock my_region my_manifest my_engineering my_heytap my_carrier my_bigball"
CUT=9382658048
mkdir -p work/super
for n in $ORDER; do
  [ -f "work/images/$n.img" ] || { echo "missing work/images/$n.img" >&2; exit 2; }
done

python3 - <<'PY'
import hashlib, json, os
order = "system system_ext product vendor odm my_product my_stock my_region my_manifest my_engineering my_heytap my_carrier my_bigball".split()
exp = {}
for n in order:
    p = f"work/images/{n}.img"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(16 << 20)
            if not b:
                break
            h.update(b)
    exp[n] = {"size": os.path.getsize(p), "sha256": h.hexdigest()}
json.dump(exp, open("work/super/expected.json", "w"), indent=1)
print("expected.json written; total image bytes", sum(v["size"] for v in exp.values()))
PY

set -- "$LPMAKE" --device super:9437184000 --metadata-size 65536 --super-name super \
  --metadata-slots 2 --group group_basic:9432989696
for n in $ORDER; do
  sz=$(python3 -c "import json;print(json.load(open('work/super/expected.json'))['$n']['size'])")
  set -- "$@" --partition "$n:readonly:$sz:group_basic"
done
set -- "$@" --output work/super/super.img
rm -f work/super/super.img
echo "=== lpmake $(date -Is)"
"$@" > work/super/lpmake.log 2>&1
truncate -s "$CUT" work/super/super.img
ls -lh work/super/super.img
"$LPDUMPS" work/super/super.img > work/super/lpdumps-pre.txt 2> work/super/lpdumps-pre.err
echo "=== fill $(date -Is)"
for n in $ORDER; do
  echo "--- fill $n $(date -Is)"
  extra=""
  [ "$KEEP" = 1 ] && extra="--keep-image"
  # shellcheck disable=SC2086
  python3 tools/build/fill_super.py --super work/super/super.img \
    --lpdumps work/super/lpdumps-pre.txt --partition "$n" \
    --image "work/images/$n.img" $extra
  df -h /workspace | tail -1
done
echo "=== normalize metadata $(date -Is)"
python3 tools/build/normalize-super-meta.py work/super/super.img
echo "=== verify $(date -Is)"
"$LPDUMPS" work/super/super.img > work/super/lpdumps-final.txt 2> work/super/lpdumps-final.err
python3 tools/build/verify_super.py --super work/super/super.img \
  --lpdumps work/super/lpdumps-final.txt --expected work/super/expected.json \
  --out work/super/verify.json > work/super/verify.out
cat work/super/verify.out
echo "=== SUPER_DONE $(date -Is)"
