#!/usr/bin/env python3
"""Extract, optionally neutralise, rebuild and verify one EROFS partition.

Uses the local toolchain prepared for the ColorOS 17 S20 build:
  - fsck.erofs 1.8.6 (Debian, /tmp/erofs-bin/r186) for extraction
  - mkfs.erofs 1.8.6 (Debian, /tmp/erofs-bin/r186) with -zlz4hc -E legacy-compress
  - dump.erofs 1.9.4 (/tmp/erofs-bin/r194) for feature checks
  - fakeroot 1.33 (/tmp/fakeroot) for uid/gid preservation
  - /tmp/xattr_spy.so (LD_PRELOAD) to log the SELinux/capability xattrs
    restored by fsck, so the same labels and caps are rebuilt into the image.

Subcommands used internally under `unshare -r` / fakeroot:
  meta  --tree DIR --out FILE
  cap   --tree DIR --xattrs FILE
  ctx   --tree DIR --mount /part --xattrs FILE --out FILE

Main mode:
  rebuild_one.py --partition NAME --mount /part --stock STOCK.img \
      --out OUT.img --work WORKDIR --tree TREE [--neutralize] [--no-verify]

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EROFS186 = "/tmp/erofs-bin/r186/usr/bin"
EROFS194 = "/tmp/erofs-bin/r194/usr/bin"
EROFSOOLDS = "/tmp/erofs-bin/deps/usr/lib/x86_64-linux-gnu"
FR = ["/tmp/bin/fakeroot-patched",
      "-l", "/tmp/fakeroot/usr/lib/x86_64-linux-gnu/libfakeroot/libfakeroot-sysv.so",
      "-f", "/tmp/fakeroot/usr/bin/faked-sysv"]
SPY = "/tmp/xattr_spy.so"
GUARD = os.path.join(REPO, "tools/erofs-compat/check-system-erofs.sh")
KCONFIG = os.path.join(REPO, "tools/erofs-compat/kernel-4.19-erofs.config")
NEUTRALIZE = os.path.join(REPO, "tools/neutralize/apply.py")


def run(cmd, env=None, check=True):
    e = dict(os.environ)
    e["LD_LIBRARY_PATH"] = EROFSOOLDS
    if env:
        e.update(env)
    p = subprocess.run(cmd, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if check and p.returncode != 0:
        sys.stderr.write("FAILED (%d): %s\n%s\n" % (p.returncode, " ".join(cmd), p.stdout[-4000:]))
        raise SystemExit(p.returncode or 1)
    return p


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(4 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def parse_xattrs(path):
    """Return {relpath: {xattr_name: (hex, text_or_bytes)}} from the spy log."""
    out = {}
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 4:
                continue
            kind, abspath, hexv, name = parts
            out.setdefault(abspath, {})[name] = hexv
    return out


def read_xattrs_abs(xlog):
    out = {}
    with open(xlog, "r", encoding="utf-8", errors="surrogateescape") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 4:
                continue
            _, abspath, hexv, name = parts
            out.setdefault(abspath, {})[name] = hexv
    return out


def xval_text(hexv):
    return bytes.fromhex(hexv).decode("utf-8", "replace").rstrip("\0")


def cmd_meta(args):
    root = args.tree.rstrip("/") or "/"
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        entries = [dirpath] + [os.path.join(dirpath, d) for d in dirnames] + \
                  [os.path.join(dirpath, f) for f in filenames]
        for p in entries:
            if p == dirpath and dirpath != root and p in rows:
                pass
            st = os.lstat(p)
            rel = os.path.relpath(p, root)
            if rel == ".":
                rel = ""
            link = os.readlink(p) if stat.S_ISLNK(st.st_mode) else ""
            rows.append((rel, st.st_uid, st.st_gid, st.st_mode, st.st_size,
                         st.st_rdev, link.replace("\t", "\\t").replace("\n", "\\n")))
    # os.walk emits directories again as roots; dedupe and sort
    seen = {}
    for r in rows:
        seen[r[0]] = r
    f = sys.stdout if args.out == "-" else open(args.out, "w", encoding="utf-8", errors="surrogateescape")
    try:
        for rel in sorted(seen):
            f.write("\t".join(str(x) for x in seen[rel]) + "\n")
    finally:
        if f is not sys.stdout:
            f.close()


def run_meta(tree, state, out):
    """Run `meta` under fakeroot writing to stdout redirected by the parent.

    Opening the output file inside fakeroot can hit an inode collision with the
    loaded fake-ownership state (fakeroot keeps mode bits per dev/ino).
    """
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = ["unshare", "-r", "env", "LD_PRELOAD="] + FR + ["-i", state, "--",
           sys.executable, os.path.abspath(__file__), "meta", "--tree", tree, "--out", "-"]
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = EROFSOOLDS
    # Capture through a pipe: passing a regular output file as fd 1 lets a
    # fakeroot inode collision make Python see stdout as a directory.
    p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        sys.stderr.write("meta failed: %s\n" % p.stderr[-2000:])
        raise SystemExit(p.returncode or 1)
    with open(out, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(p.stdout)


def cmd_cap(args):
    absmap = read_xattrs_abs(args.xattrs)
    tree = args.tree.rstrip("/")
    n = 0
    for p, attrs in absmap.items():
        if "security.capability" not in attrs:
            continue
        if not (p == tree or p.startswith(tree + "/")):
            continue
        if not os.path.lexists(p):
            continue
        os.setxattr(p, "security.capability",
                    bytes.fromhex(attrs["security.capability"]),
                    follow_symlinks=False)
        n += 1
    print("caps applied: %d" % n)


def _escape_regex(s):
    out = []
    for ch in s:
        if ch in "\\.^$*+?()[]{}|":
            out.append("\\" + ch)
        elif ch == " ":
            out.append("\\ ")
        else:
            out.append(ch)
    return "".join(out)


def cmd_ctx(args):
    tree = args.tree.rstrip("/")
    absmap = read_xattrs_abs(args.xattrs)
    labels = {}
    for p, attrs in absmap.items():
        if "security.selinux" not in attrs:
            continue
        if not (p == tree or p.startswith(tree + "/")):
            continue
        rel = os.path.relpath(p, tree)
        if rel == ".":
            rel = ""
        labels[rel] = xval_text(attrs["security.selinux"])
    fallback = labels.get("") or labels.get(".") or "u:object_r:system_file:s0"
    mount = args.mount.rstrip("/")
    if not mount.startswith("/"):
        mount = "/" + mount

    # Build a directory tree to compress uniform subtrees into one regex.
    nodes = {}
    for rel, lab in labels.items():
        parts = rel.split("/") if rel else []
        cur = nodes
        for part in parts:
            cur = cur.setdefault(part, {"__children__": {}, "__label__": None})
            cur = cur["__children__"]
        # store label on the node via a parallel structure
    labels_by_rel = labels

    # Simpler bottom-up: group all paths by label; emit directory prefix when
    # every path under it has the same non-fallback label, else exact entries.
    all_rels = set(labels)
    lines = []
    fallback_pat = _escape_regex(mount) + "(/.*)?"
    lines.append("%s %s" % (fallback_pat, fallback))

    def rel_label(rel):
        return labels.get(rel, fallback)

    # compute set of labels in each directory 'rel' (prefix)
    from collections import defaultdict
    dir_labels = defaultdict(set)
    for rel, lab in labels.items():
        if lab == fallback:
            continue
        parts = rel.split("/") if rel else []
        # every prefix including itself
        for i in range(len(parts) + 1):
            pref = "/".join(parts[:i])
            dir_labels[pref].add(lab)

    emitted = set()

    def emit_entry(rel, lab):
        if rel == "":
            return
        target = mount + "/" + rel
        lines.append("%s %s" % (_escape_regex(target), lab))
        emitted.add(rel)

    def walk(rel, node_children):
        # if this subtree is uniform and non-fallback, emit one prefix rule
        mylab = rel_label(rel)
        labs = dir_labels.get(rel, set())
        if labs and len(labs) == 1 and mylab == next(iter(labs)):
            lab = mylab
            if rel == "":
                return
            target = mount + "/" + rel
            lines.append("%s(/.*)? %s" % (_escape_regex(target), lab))
            for r in list(labels):
                if r == rel or r.startswith(rel + "/"):
                    emitted.add(r)
            return
        # emit exact entry for this node if non-fallback
        if mylab != fallback:
            emit_entry(rel, mylab)
        # recurse into children that are directories (have descendants)
        all_prefixes = set()
        for r in labels:
            if rel == "":
                if r:
                    all_prefixes.add(r.split("/")[0])
            elif r.startswith(rel + "/"):
                rest = r[len(rel) + 1:]
                if rest:
                    all_prefixes.add(rest.split("/")[0])
        for name in sorted(all_prefixes):
            crel = name if rel == "" else rel + "/" + name
            if crel not in labels:
                # intermediate directory not logged? recurse anyway
                pass
            walk(crel, None)

    walk("", None)

    # Safety: any non-fallback label path not yet covered by a prefix rule
    covered_prefixes = [l.split(" ")[0] for l in lines[1:] if l.split(" ")[0].endswith("(/.*)?")]
    def is_covered(rel):
        target = mount + "/" + rel
        for pref in covered_prefixes:
            base = pref[:-len("(/.*)?")]
            if target == base or target.startswith(base + "/"):
                return True
        return False
    for rel, lab in sorted(labels.items()):
        if rel == "" or lab == fallback:
            continue
        if rel in emitted or is_covered(rel):
            continue
        emit_entry(rel, lab)

    with open(args.out, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("\n".join(lines) + "\n")
    print("contexts lines=%d labels=%d fallback=%s" % (len(lines), len(labels), fallback))


def normalize_meta(path, tree):
    out = {}
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 7:
                continue
            rel, uid, gid, mode, size, rdev, link = parts
            out[rel] = (int(uid), int(gid), int(mode), int(size), int(rdev), link)
    return out


def compare_meta(a, b):
    diffs = {"owner": 0, "mode": 0, "size": 0, "rdev": 0, "link": 0, "missing": 0, "extra": 0}
    for rel in a:
        if rel not in b:
            diffs["missing"] += 1
            continue
        ua, ga, ma, sa, ra, la = a[rel]
        ub, gb, mb, sb, rb, lb = b[rel]
        if (ua, ga) != (ub, gb):
            diffs["owner"] += 1
        if ma != mb:
            diffs["mode"] += 1
        if sa != sb:
            diffs["size"] += 1
        if ra != rb:
            diffs["rdev"] += 1
        if la != lb:
            diffs["link"] += 1
    diffs["extra"] = len(set(b) - set(a))
    return diffs


def compare_xattrs(stock, rebuilt):
    # stock/rebuilt: {abspath: {name: hex}} with absolute tree paths
    # caller passes maps keyed by rel
    label_diffs = 0
    cap_diffs = 0
    for rel, attrs in stock.items():
        r = rebuilt.get(rel, {})
        for name in ("security.selinux", "security.capability"):
            if attrs.get(name) != r.get(name):
                if name == "security.selinux":
                    label_diffs += 1
                else:
                    cap_diffs += 1
    return label_diffs, cap_diffs


def rel_xattrs(absmap, tree):
    tree = tree.rstrip("/")
    out = {}
    for p, attrs in absmap.items():
        if p == tree:
            rel = ""
        elif p.startswith(tree + "/"):
            rel = p[len(tree) + 1:]
        else:
            continue
        out[rel] = attrs
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    for name in ("meta", "cap", "ctx"):
        sp = sub.add_parser(name)
        if name == "meta":
            sp.add_argument("--tree", required=True)
            sp.add_argument("--out", required=True)
        elif name == "cap":
            sp.add_argument("--tree", required=True)
            sp.add_argument("--xattrs", required=True)
        else:
            sp.add_argument("--tree", required=True)
            sp.add_argument("--mount", required=True)
            sp.add_argument("--xattrs", required=True)
            sp.add_argument("--out", required=True)
    ap.add_argument("--partition", default="")
    ap.add_argument("--mount", default="")
    ap.add_argument("--stock", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--work", default="")
    ap.add_argument("--tree", default="")
    ap.add_argument("--neutralize", action="store_true")
    ap.add_argument("--remove-rel", action="append", default=[])
    ap.add_argument("--reuse-tree", action="store_true")
    ap.add_argument("--drop-stock", action="store_true")
    ap.add_argument("--stock-bytes", type=int, default=0)
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--keep-tree", action="store_true")
    args = ap.parse_args()

    if args.cmd == "meta":
        cmd_meta(args)
        return
    if args.cmd == "cap":
        cmd_cap(args)
        return
    if args.cmd == "ctx":
        cmd_ctx(args)
        return

    P = args.partition
    mount = args.mount
    stock_bytes = os.path.getsize(args.stock) if os.path.exists(args.stock) else args.stock_bytes
    tree = os.path.abspath(args.tree.rstrip("/"))
    work = os.path.abspath(args.work.rstrip("/"))
    out = args.out
    os.makedirs(work, exist_ok=True)
    os.makedirs(os.path.dirname(tree), exist_ok=True)
    state = os.path.join(work, "fs.state")
    xlog = os.path.join(work, "xattrs.log")
    stock_meta = os.path.join(work, "stock_meta.tsv")
    built_meta = os.path.join(work, "built_meta.tsv")
    ctxfile = os.path.join(work, "file_contexts.gen")
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = EROFSOOLDS
    reuse = args.reuse_tree and os.path.isdir(tree) and os.path.exists(state) and os.path.exists(xlog)
    if not reuse:
        for p in (state, xlog):
            if os.path.exists(p):
                os.remove(p)
        subprocess.run(["rm", "-rf", tree], check=True)
        # 1. extract stock with owners (fakeroot state) + xattr log (spy)
        print("[%s] extract stock -> %s" % (P, tree), flush=True)
        cmd = ["unshare", "-r", "env", "LD_PRELOAD=" + SPY, "XATTR_LOG=" + xlog] + FR + \
              ["-s", state, "--", os.path.join(EROFS186, "fsck.erofs"),
               "--extract=" + tree, "--preserve", "--xattrs", args.stock]
        p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if p.returncode != 0 or not os.path.isdir(tree):
            sys.stderr.write("extract failed rc=%d:\n%s\n" % (p.returncode, p.stdout[-3000:]))
            raise SystemExit(1)
    else:
        print("[%s] reusing extracted tree %s" % (P, tree), flush=True)

    # 2. stock metadata and xattrs snapshot
    run_meta(tree, state, stock_meta)
    stock_abs = read_xattrs_abs(xlog)
    stock_x = rel_xattrs(stock_abs, tree)
    if args.drop_stock and os.path.exists(args.stock):
        os.remove(args.stock)
        print("[%s] dropped stock image %s" % (P, args.stock), flush=True)

    # 3. apply capabilities inside user namespace
    if any("security.capability" in a for a in stock_x.values()):
        run(["unshare", "-r", sys.executable, os.path.abspath(__file__), "cap",
             "--tree", tree, "--xattrs", xlog])

    # 4. neutralisation (optional)
    rename_map = {}
    removed = []
    if args.neutralize:
        print("[%s] neutralise tree" % P, flush=True)
        NP = run(["python3", NEUTRALIZE, "--tree", tree, "--partition", P,
                  "--manifest", os.path.join(work, "neutralize.json")])
        print(NP.stdout.rstrip(), flush=True)
        with open(os.path.join(work, "neutralize.json"), "r", encoding="utf-8") as f:
            nman = json.load(f)
        for old, new in nman.get("renamed", {}).items():
            rename_map[old] = new
        removed = list(nman.get("removed", []))

    # generic removals (my_stock del-app trim)
    for rel in args.remove_rel:
        rel = rel.strip("/")
        full = os.path.join(tree, rel)
        if not os.path.lexists(full):
            raise SystemExit("missing --remove-rel target: " + rel)
        if os.path.isdir(full) and not os.path.islink(full):
            subprocess.run(["rm", "-rf", full], check=True)
        else:
            os.remove(full)
        removed.append(rel)
        print("[%s] removed %s" % (P, rel), flush=True)

    # expected xattrs after neutralisation: drop removed paths, remap renames
    exp_x = {}
    for rel, attrs in stock_x.items():
        if rel in removed:
            continue
        if any(rel == r or rel.startswith(r + "/") for r in removed):
            continue
        nr = rename_map.get(rel, rel)
        exp_x[nr] = attrs
    # drop entries that no longer exist in the tree
    exp_x = {rel: a for rel, a in exp_x.items()
             if os.path.lexists(os.path.join(tree, rel) if rel else tree)}

    # built metadata (post-neutralisation)
    run_meta(tree, state, built_meta)
    built_x_expected = exp_x

    # 5. generate exact file_contexts from stock labels
    run(["python3", os.path.abspath(__file__), "ctx", "--tree", tree, "--mount", mount,
         "--xattrs", xlog, "--out", ctxfile])

    # 6. mkfs legacy EROFS
    print("[%s] mkfs.erofs" % P, flush=True)
    if os.path.exists(out):
        os.remove(out)
    # LD_PRELOAD=xattr_pass.so must come before libfakeroot so mkfs reads real
    # security.capability xattrs instead of fakeroot's fake xattr table.
    cmd = ["unshare", "-r", "env", "LD_PRELOAD=/tmp/xattr_pass.so"] + FR + ["-i", state, "--",
           os.path.join(EROFS186, "mkfs.erofs"),
           "-zlz4hc", "-E", "legacy-compress",
           "--mount-point=" + mount, "--file-contexts=" + ctxfile, out, tree]
    mk = run(cmd, env={"LD_LIBRARY_PATH": EROFSOOLDS})
    with open(os.path.join(work, "mkfs.log"), "w") as f:
        f.write(mk.stdout)
    sz = os.path.getsize(out)

    # 7. guard + fsck + feature_incompat
    print("[%s] verify image (%d bytes)" % (P, sz), flush=True)
    guard = run(["sh", GUARD, out], env={"KERNEL_CONFIG": KCONFIG})
    if "EROFS-GUARD: OK" not in guard.stdout:
        sys.stderr.write(guard.stdout)
        raise SystemExit("guard did not report OK")
    fsc = run([os.path.join(EROFS194, "fsck.erofs"), out])
    if fsc.returncode != 0:
        raise SystemExit("fsck failed")
    dump = run([os.path.join(EROFS194, "dump.erofs"), "-s", out])
    incompat = "0"
    for line in dump.stdout.splitlines():
        low = line.lower()
        if "incompatible features" in low:
            val = line.split(":", 1)[1].strip()
            incompat = val if val else "0"
    if "incompatible features" not in dump.stdout.lower():
        incompat = "0"

    result = {
        "partition": P, "stock_bytes": stock_bytes,
        "rebuilt_bytes": sz, "sha256": sha256_file(out),
        "feature_incompat": incompat, "guard": "OK", "fsck": "OK",
        "label_diffs": 0, "owner_diffs": 0, "mode_diffs": 0, "cap_diffs": 0,
        "structure_diffs": 0,
    }

    # 8. verify metadata + xattrs by extracting rebuilt image (delete tree first)
    if not args.no_verify:
        subprocess.run(["rm", "-rf", tree], check=True)
        for q in (state, xlog):
            if os.path.exists(q):
                os.remove(q)
        cmd = ["unshare", "-r", "env", "LD_PRELOAD=" + SPY, "XATTR_LOG=" + xlog] + FR + \
              ["-s", state, "--", os.path.join(EROFS186, "fsck.erofs"),
               "--extract=" + tree, "--preserve", "--xattrs", out]
        p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if p.returncode != 0 or not os.path.isdir(tree):
            sys.stderr.write("verify extract failed rc=%d:\n%s\n" % (p.returncode, p.stdout[-2000:]))
            raise SystemExit(1)
        reb_meta = os.path.join(work, "rebuilt_meta.tsv")
        run_meta(tree, state, reb_meta)
        ma = normalize_meta(built_meta, tree)
        mb = normalize_meta(reb_meta, tree)
        md = compare_meta(ma, mb)
        reb_abs = read_xattrs_abs(xlog)
        reb_x = rel_xattrs(reb_abs, tree)
        ld, cd = compare_xattrs(built_x_expected, reb_x)
        result["label_diffs"] = ld
        result["owner_diffs"] = md["owner"]
        result["mode_diffs"] = md["mode"]
        result["cap_diffs"] = cd
        result["structure_diffs"] = md["missing"] + md["extra"] + md["link"] + md["rdev"]
        result["size_diffs"] = md["size"]
        print("[%s] verify: labels=%d owner=%d mode=%d cap=%d struct=%d size=%d" %
              (P, ld, md["owner"], md["mode"], cd, result["structure_diffs"], md["size"]),
              flush=True)

    with open(os.path.join(work, "result.json"), "w") as f:
        json.dump(result, f, indent=1)
    print("RESULT " + json.dumps(result), flush=True)
    if not args.keep_tree:
        subprocess.run(["rm", "-rf", tree], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
