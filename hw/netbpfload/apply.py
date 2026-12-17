#!/usr/bin/env python3
"""Applique le contournement netbpfload dans un arbre system extrait.

Ce script ne modifie que l'arbre de travail avant gravure EROFS :
  - ajoute system/lib64/libuname510.so (shim uname@@LIBC -> 5.10.199)
  - ajoute system/bin/netbpfload_wrap (statique, label bpfloader_exec)
  - modifie system/etc/init/netbpfload.rc : exec_start netbpfload_compat
    et service netbpfload_compat /system/bin/netbpfload_wrap
  - ajoute les deux entrees security.selinux dans le journal xattrs
    (u:object_r:system_lib_file:s0 et u:object_r:bpfloader_exec:s0)
La politique SELinux (plat_sepolicy.cil) et les APEX signes ne sont PAS modifies.
Idempotent. Aucun telephone, aucun flash ; ne prouve pas un boot.
"""
import argparse
import hashlib
import os
import sys

SO_LABEL = b"u:object_r:system_lib_file:s0"
WRAP_LABEL = b"u:object_r:bpfloader_exec:s0"
ANCHOR = b"    exec_start bpfloader\n"
COMMENT = (
    b"    # ColorOS 17 netbpfload exige un noyau 5.10+ ; lancer le wrapper\n"
    b"    # compatible qui rapporte 5.10.199 via le shim uname (Artisan 4.19).\n"
)
SERVICE_HEAD = b"service netbpfload_compat /system/bin/netbpfload_wrap"
SERVICE_BLOCK = b"""
# Service compatible pour netbpfload ColorOS 17 sur ArtisanKRNL 4.19.
# L'APEX tethering signe reste intact. Le wrapper statique, labelise
# bpfloader_exec, passe dans le domaine bpfloader sans transition (donc
# AT_SECURE=0), ajoute LD_PRELOAD=/system/lib64/libuname510.so puis exec
# netbpfload. Aucune permission SELinux supplementaire n'est requise.
service netbpfload_compat /system/bin/netbpfload_wrap
    disabled
    capabilities CHOWN SYS_ADMIN NET_ADMIN SYSLOG
    group root graphics network_stack net_admin net_bw_acct net_bw_stats net_raw system
    user root
    file /dev/kmsg w
    rlimit memlock 1073741824 1073741824
    oneshot
    reboot_on_failure reboot,bpfloader-failed
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def append_xattr(xlog, path, label):
    existing = ""
    if os.path.exists(xlog):
        with open(xlog, "r", encoding="utf-8", errors="replace") as f:
            existing = f.read()
    prefix = "selinux\t%s\t" % path
    if prefix in existing:
        return False
    with open(xlog, "a", encoding="utf-8") as f:
        f.write("%s%s\tsecurity.selinux\n" % (prefix, label.hex()))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", required=True, help="arbre system extrait")
    ap.add_argument("--bins", default="work/netbpfload-bin", help="repertoire des binaires compiles")
    ap.add_argument("--xattrs", default="", help="journal xattrs.log a completer")
    args = ap.parse_args()

    tree = os.path.abspath(args.tree)
    if os.path.isfile(os.path.join(tree, "system/etc/init/netbpfload.rc")):
        base = os.path.join(tree, "system")
    elif os.path.isfile(os.path.join(tree, "etc/init/netbpfload.rc")):
        base = tree
    else:
        sys.exit("ERREUR: etc/init/netbpfload.rc introuvable sous %s" % tree)

    bins = os.path.abspath(args.bins)
    src_so = os.path.join(bins, "libuname510.so")
    src_wrap = os.path.join(bins, "netbpfload_wrap")
    for p in (src_so, src_wrap):
        if not os.path.isfile(p):
            sys.exit("ERREUR: binaire manquant: %s (lancer hw/netbpfload/build.sh)" % p)

    rc = os.path.join(base, "etc/init/netbpfload.rc")
    with open(rc, "rb") as f:
        data = f.read()
    already = SERVICE_HEAD in data
    if not already:
        if data.count(ANCHOR) != 1:
            sys.exit("ERREUR: ancre 'exec_start bpfloader' introuvable ou multiple dans %s" % rc)
        data = data.replace(ANCHOR, COMMENT + b"    exec_start netbpfload_compat\n")
        if not data.endswith(b"\n"):
            data += b"\n"
        data += SERVICE_BLOCK
        with open(rc, "r+b") as f:
            f.seek(0)
            f.write(data)
            f.truncate()

    dst_so = os.path.join(base, "lib64/libuname510.so")
    dst_wrap = os.path.join(base, "bin/netbpfload_wrap")
    with open(src_so, "rb") as f:
        so_data = f.read()
    with open(dst_so, "wb") as f:
        f.write(so_data)
    os.chmod(dst_so, 0o644)
    with open(src_wrap, "rb") as f:
        wrap_data = f.read()
    with open(dst_wrap, "wb") as f:
        f.write(wrap_data)
    os.chmod(dst_wrap, 0o755)

    if args.xattrs:
        append_xattr(os.path.abspath(args.xattrs), dst_so, SO_LABEL)
        append_xattr(os.path.abspath(args.xattrs), dst_wrap, WRAP_LABEL)

    print("netbpfload.rc : %s" % ("deja patche" if already else "patche"))
    print("%s  %s  %d o" % (sha256(dst_so), dst_so, len(so_data)))
    print("%s  %s  %d o" % (sha256(dst_wrap), dst_wrap, len(wrap_data)))


if __name__ == "__main__":
    main()
