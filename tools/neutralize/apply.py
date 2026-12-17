#!/usr/bin/env python3
"""Apply the ColorOS 17 neutralisation to one extracted partition tree.

Usage: apply.py --tree TREE --partition {system,system_ext,product} --manifest out.json

Edits are made in place (same inodes) so fakeroot ownership/mode state stays
valid:
  - rename the 8 .rc files listed in reports/neutralize-rc.tsv to .rc.disabled
  - apply the review decisions for the 6 .rc files (3 renamed, 4 edited)
  - comment out service blocks and their start/stop triggers for absent
    Qualcomm/Oplus binaries
  - remove the 16 packages, 54 permissions and 6 VINTF manifests listed in
    reports/neutralize-remove.tsv (packages only in system_ext)
The manifest lists renamed and removed relative paths so the rebuild verifier
can adjust the expected SELinux/capability label map.
"""
import argparse
import json
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RC_TSV = os.path.join(REPO, "reports/neutralize-rc.tsv")
REMOVE_TSV = os.path.join(REPO, "reports/neutralize-remove.tsv")

# Review decisions for the six open .rc files (see reports/neutralize-applied.tsv).
REVIEW_RENAME = {
    ("product", "etc/init/init.aging.anti.ddr.rc"):
        "Oplus FTM DDR aging test; property sys.oplus_ftm_mode=997 is factory-only, absent from Samsung vendor; disabled by default",
    ("system_ext", "etc/init/init.oplus.video.rc"):
        "QCOM/MTK/Unisoc Codec2 debug logging services; Exynos 990 has no matching C2 debug path; also stops absent vendor.cas-default",
    ("system_ext", "etc/init/init.otranslator.zygote.rc"):
        "service zygote_tango runs /system/bin/app_process32, absent in 64-bit ColorOS; gated by Oplus vendor props absent from Samsung vendor",
}
REVIEW_SERVICES = {
    ("system_ext", "etc/init/init.sys.oplus.mem.rc"): ["mem_test_tools"],
    ("system_ext", "etc/init/init.sys.oplus.connectivity.rc"):
        ["rusWifiFileTransfer", "rusWifiBootCheck", "rusWifiObjsUpgrade"],
    ("system_ext", "etc/init/wfdservice.rc"): ["wfdservice"],
}


def top_level(line):
    s = line.lstrip()
    return bool(s) and not s.startswith("#") and not line[0].isspace()


def comment_block(out, lines, i):
    """Comment a service/action block starting at line i (top-level line)."""
    out.append("# " + lines[i].lstrip("\r\n").rstrip("\r\n") + "\n")
    i += 1
    while i < len(lines):
        if top_level(lines[i]):
            break
        out.append("# " + lines[i] if not lines[i].startswith("#") else lines[i])
        i += 1
    return i


def edit_rc(abs_path, services):
    """Comment out service blocks for `services` and comment their triggers.

    An `on ...` block whose command lines are all commented is commented too.
    """
    with open(abs_path, "rb") as f:
        raw = f.read()
    # decode preserving CRLF
    text = raw.decode("utf-8", "surrogateescape")
    lines = text.splitlines(keepends=True)
    names = set(services)
    svc_re = re.compile(r"^\s*service\s+(\S+)\s+")
    act_re = re.compile(r"^\s*(start|stop)\s+(\S+)\s*$")
    out = []
    i = 0
    changed = 0
    while i < len(lines):
        line = lines[i]
        m = svc_re.match(line)
        if m and m.group(1) in names:
            i = comment_block(out, lines, i)
            changed += 1
            continue
        if line.startswith("on "):
            # collect action block
            j = i + 1
            body = []
            while j < len(lines) and not top_level(lines[j]):
                body.append(lines[j])
                j += 1
            newbody = []
            all_cmds_removed = True
            has_cmd = False
            for bl in body:
                am = act_re.match(bl)
                if am and am.group(2) in names:
                    newbody.append("# " + bl)
                    changed += 1
                    has_cmd = True
                else:
                    newbody.append(bl)
                    st = bl.strip()
                    if st and not st.startswith("#"):
                        has_cmd = True
                        all_cmds_removed = False
            if has_cmd and all_cmds_removed:
                out.append("# " + line)
                out.extend(newbody)
            else:
                out.append(line)
                out.extend(newbody)
            i = j
            continue
        out.append(line)
        i += 1
    if changed:
        with open(abs_path, "wb") as f:
            f.write("".join(out).encode("utf-8", "surrogateescape"))
    return changed


def rel_of(part, path):
    prefix = "/" + part + "/"
    if not path.startswith(prefix):
        raise SystemExit("path %s is not under %s" % (path, prefix))
    if part == "system":
        # system is an EROFS system-as-root image: its root contains /system/...
        return path.lstrip("/").rstrip("/")
    return path[len(prefix):].rstrip("/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", required=True)
    ap.add_argument("--partition", required=True, choices=["system", "system_ext", "product"])
    ap.add_argument("--manifest", required=True)
    args = ap.parse_args()
    part = args.partition
    tree = os.path.abspath(args.tree).rstrip("/")
    manifest = {"partition": part, "renamed": {}, "removed": [], "edits": []}

    # 1. .rc renames from the TSV + review decisions
    renames = {}
    with open(RC_TSV, encoding="utf-8") as f:
        next(f)
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 6 or cols[0] != part or not cols[4].startswith("rename"):
                continue
            rel = rel_of(part, cols[1])
            renames[rel] = cols[5]
    for (p, rel), reason in REVIEW_RENAME.items():
        if p == part:
            renames[rel] = reason

    for rel, reason in sorted(renames.items()):
        src = os.path.join(tree, rel)
        dst = src + ".disabled"
        if not os.path.isfile(src):
            raise SystemExit("missing .rc to rename: " + rel)
        if os.path.exists(dst):
            raise SystemExit("target already exists: " + rel + ".disabled")
        os.rename(src, dst)
        manifest["renamed"][rel] = rel + ".disabled"
        manifest["edits"].append({"action": "rename", "path": rel, "reason": reason})

    # 2. .rc edits: comment service blocks
    edits = {}
    with open(RC_TSV, encoding="utf-8") as f:
        next(f)
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 6 or cols[0] != part or not cols[4].startswith("edit"):
                continue
            rel = rel_of(part, cols[1])
            svcs = [s.strip() for s in cols[2].split(";") if s.strip()]
            edits.setdefault((rel, cols[5]), []).extend(svcs)
    for (p, rel), svcs in REVIEW_SERVICES.items():
        if p == part:
            reason = {
                "etc/init/init.sys.oplus.mem.rc": "binary /system_ext/bin/mem_test_tools absent; Oplus memory test service disabled",
                "etc/init/init.sys.oplus.connectivity.rc": "script /system_ext/bin/init.sys.oplus.wifi.RusUpgrade.sh absent; Oplus Wi-Fi RUS services disabled",
                "etc/init/wfdservice.rc": "32-bit /system_ext/bin/wfdservice absent; comment only the 32-bit block/triggers, keep wfdservice64 (binary present, disabled by default)",
            }[rel]
            edits.setdefault((rel, reason), []).extend(svcs)
    for (rel, reason), svcs in sorted(edits.items()):
        p = os.path.join(tree, rel)
        if not os.path.isfile(p):
            raise SystemExit("missing .rc to edit: " + rel)
        n = edit_rc(p, svcs)
        if n == 0:
            raise SystemExit("no block commented in %s for %s" % (rel, svcs))
        manifest["edits"].append({"action": "comment_services", "path": rel,
                                  "services": sorted(set(svcs)),
                                  "lines_changed": n, "reason": reason})

    # 3. VINTF manifests, packages, permissions from the TSV
    removed = []
    with open(REMOVE_TSV, encoding="utf-8") as f:
        next(f)
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 4 or cols[1] != part:
                continue
            cat, path = cols[0], cols[2]
            action = cols[3]
            if not action.startswith("remove"):
                continue
            rel = rel_of(part, path)
            if rel in removed:
                continue
            full = os.path.join(tree, rel)
            if not os.path.lexists(full):
                raise SystemExit("missing removal target %s (%s)" % (rel, cat))
            if os.path.isdir(full) and not os.path.islink(full):
                shutil.rmtree(full)
            else:
                os.remove(full)
            removed.append(rel)
            manifest["removed"].append(rel)
            manifest["edits"].append({"action": "remove_" + cat, "path": rel,
                                      "reason": cols[4] if len(cols) > 4 else ""})

    with open(args.manifest, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print("neutralize %s: %d renamed, %d edited rc, %d removed" %
          (part, len(manifest["renamed"]), sum(1 for e in manifest["edits"] if e["action"] == "comment_services"),
           len(manifest["removed"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
