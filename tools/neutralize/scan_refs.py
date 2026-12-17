#!/usr/bin/env python3
"""Static reference scan for neutralisation candidates (packages, permissions, VINTF).

Usage: scan_refs.py TREE [TREE ...] > report.tsv
Scans text files (XML, rc, conf, prop, sh, ...) for references to the package
directories/IDs, permission files and VINTF manifests listed in
reports/neutralize-remove.tsv. Excludes the candidate's own directory/file.
"""
import os
import re
import sys
import zipfile
import struct

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REMOVE = os.path.join(REPO, "reports/neutralize-remove.tsv")
PKG_IDS = {
    "QtiTelephonyService": ["com.qualcomm.qti.telephonyservice", "com.qti.phone"],
    "SubsysPlugins_plugin_AppSense": ["com.oplus.appsense"],
    "SubsysPlugins_plugin_BorderPreSearch": ["com.oplus.tai.borderpresearch"],
    "SubsysPlugins_plugin_CellMap": ["com.oplus.cell.map"],
    "SubsysPlugins_plugin_CellularQoe": ["com.oplus.cellularqoe"],
    "SubsysPlugins_plugin_MotionSense": ["com.oplus.motionsense"],
    "SubsysPlugins_plugin_WifiQoe": ["com.oplus.tai.wifiqoe"],
    "SubsystemApp": ["com.oplus.subsys"],
    "QCC": ["com.qualcomm.qti.qdma", "com.qti.qcc"],
    "atfwd": ["com.qualcomm.atfwd"],
    "SubsysInterfacePlugin": ["com.oplus.plugin", "com.oplus.aiunit", "com.oplus.services"],
    "WfdService": ["com.qualcomm.wfd.service"],
    "com.qualcomm.location": ["com.qualcomm.location", "com.qualcomm.permission.IZAT"],
    "OplusNearComm": ["com.oplus.nearcomm"],
    "OplusNrMode": ["com.oplus.nrMode"],
    "OplusVirtualComm": ["com.oplus.virtualcomm"],
}
EXT = {".xml", ".rc", ".conf", ".prop", ".txt", ".json", ".sh", ".cfg", ".map",
       ".policy", ".te", ".cil", ".mk", ".ini", ".csv", ".lst", ".js",
       ".html", ".md", ".yml", ".yaml"}


def candidates():
    out = []
    with open(REMOVE, encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                continue
            cat, part, path = parts[0], parts[1], parts[2]
            base = os.path.basename(path.rstrip("/"))
            if cat == "package":
                toks = [base] + PKG_IDS.get(base, [])
                out.append(("pkg:" + base, part, toks, "pkg", base))
            elif cat == "vintf":
                toks = [base, base[:-4] if base.endswith(".xml") else base,
                        base[:-4].replace("vendor.qti.", "") if base.endswith(".xml") else base]
                toks = sorted(set(t for t in toks if len(t) > 4))
                out.append(("vintf:" + base, part, toks, "vintf", base))
            elif cat == "permission":
                toks = [base]
                if base.endswith(".xml"):
                    toks.append(base[:-4])
                out.append(("perm:" + base, part, toks, "perm", base))
    return out


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def main():
    roots = sys.argv[1:]
    cands = candidates()
    text = {}
    for root in roots:
        for dp, dns, fns in os.walk(root):
            for fn in fns:
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, root)
                if fn.endswith(tuple(EXT)) or "/etc/init/" in p or "/etc/permissions/" in p or "/etc/vintf/" in p:
                    try:
                        sz = os.path.getsize(p)
                    except OSError:
                        continue
                    if 0 < sz < 4_000_000:
                        try:
                            text[p] = (rel, root, read_text(p))
                        except OSError:
                            pass
    print("files_scanned\t%d" % len(text), file=sys.stderr)
    for cid, part, toks, kind, name in cands:
        pats = [re.compile(re.escape(t), re.I) for t in toks]
        hits = []
        for p, (rel, root, content) in text.items():
            if kind == "pkg" and (("/app/" + name + "/") in "/" + rel or ("/priv-app/" + name + "/") in "/" + rel):
                continue
            if kind in ("perm", "vintf") and os.path.basename(p) == name:
                continue
            for t, pat in zip(toks, pats):
                if pat.search(content):
                    hits.append((p.split("/work/tree/", 1)[-1], t))
                    break
        hits.sort()
        print("%s\t%d\t%s" % (cid, len(hits), "; ".join("%s[%s]" % h for h in hits[:35])))


if __name__ == "__main__":
    main()
