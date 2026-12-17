#!/bin/sh
# Construit les deux binaires du contournement netbpfload (AArch64) :
#   libuname510.so   : shim LD_PRELOAD, exporte uname@@LIBC, release = 5.10.199
#   netbpfload_wrap  : binaire statique sans libc qui ajoute LD_PRELOAD puis
#                      execve /apex/com.android.tethering/bin/netbpfload
#
# Usage : sh hw/netbpfload/build.sh [sortie]   (defaut : work/netbpfload-bin)
# Necessite zig (ZIG=/chemin/zig ou /tmp/zig/zig ou dans PATH).
# Ne modifie aucune image ; aucun flash, aucun telephone.

set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT=${1:-${OUT:-work/netbpfload-bin}}
if [ -n "${ZIG:-}" ]; then :
elif command -v zig >/dev/null 2>&1; then ZIG=zig
elif [ -x /tmp/zig/zig ]; then ZIG=/tmp/zig/zig
else echo "ERREUR: zig introuvable (definir ZIG=...)" >&2; exit 2
fi
mkdir -p "$OUT"

"$ZIG" cc -target aarch64-linux-gnu -O2 -fPIC -fno-stack-protector -nostdlib \
    -shared -Wl,-soname,libuname510.so \
    -Wl,--version-script="$HERE/uname510.map" \
    -o "$OUT/libuname510.so" "$HERE/uname510.c"

"$ZIG" cc -target aarch64-linux-gnu -O2 -static -nostdlib -fno-stack-protector \
    -fno-builtin -fno-pic -no-pie -Wl,-e,_start -Wl,--build-id=none \
    -Wl,-z,noexecstack -s \
    -o "$OUT/netbpfload_wrap" "$HERE/wrap_start.S" "$HERE/netbpfload_wrap.c"

if command -v readelf >/dev/null 2>&1; then
    if readelf -d "$OUT/libuname510.so" | grep -q NEEDED; then
        echo "ERREUR: libuname510.so a un NEEDED inattendu" >&2; exit 1
    fi
    if ! readelf -Ws "$OUT/libuname510.so" | grep -q 'uname@@LIBC'; then
        echo "ERREUR: uname@@LIBC absent de libuname510.so" >&2; exit 1
    fi
    if readelf -l "$OUT/netbpfload_wrap" | grep -q INTERP; then
        echo "ERREUR: netbpfload_wrap n'est pas statique (PT_INTERP)" >&2; exit 1
    fi
fi
ls -l "$OUT/libuname510.so" "$OUT/netbpfload_wrap"
