#!/usr/bin/env bash
# verify-zip.sh - release gate for ColorOS17-S20-v2.zip (x1s; --version v1 retained).
#
# Reads the zip in streaming mode: every entry is decompressed chunk by chunk,
# its size, CRC-32 and SHA-256 are computed on the fly, and the .img entries
# are never written to disk.  Checks the 13 entries, images.sha256,
# FLASH-INFO.txt, the liblp table of super.img, boot/dtbo headers and the
# installer scripts (sh -n and white-box markers).
#
# Usage: tools/verify/verify-zip.sh --streaming [--version v1|v2] [ZIP] [--report FILE]
#        ZIP defaults to ColorOS17-S20-v2.zip (profile v2) in the repository root.
#
# Exit codes: 0 PASS (never in streaming mode), 1 FAIL, 2 bad usage,
#             3 PARTIAL (all streaming checks pass; EROFS trees not checked).

set -u
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 2
REPO=$(CDPATH= cd -- "$HERE/../.." && pwd) || exit 2
command -v python3 >/dev/null 2>&1 || { echo "verify-zip.sh: python3 is missing" >&2; exit 2; }
exec python3 "$HERE/stream_verify.py" "$@"
