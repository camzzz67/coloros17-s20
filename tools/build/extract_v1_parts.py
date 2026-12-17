#!/usr/bin/env python3
"""Extract the 13 logical partition images from a super.img built for v1.

Uses the sector offsets read from work/super/lpdumps-final.txt and the sizes
and SHA-256 from work/super/expected.json. Verifies every image.

Usage:
  python3 tools/build/extract_v1_parts.py --super work/super/super.img \
      --out work/images [--only system,vendor]

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import argparse
import hashlib
import json
import os
import re
import sys


def parse_lpdumps(path):
    starts = {}
    name = None
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\s*Name: (\S+)", line)
            if m:
                name = m.group(1)
            m = re.search(r"linear super (\d+)", line)
            if m and name:
                starts[name] = int(m.group(1)) * 512
    return starts


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(8 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--super", default="work/super/super.img")
    ap.add_argument("--lpdumps", default="work/super/lpdumps-final.txt")
    ap.add_argument("--expected", default="work/super/expected.json")
    ap.add_argument("--out", default="work/images")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    exp = json.load(open(a.expected))
    starts = parse_lpdumps(a.lpdumps)
    only = [x for x in a.only.split(",") if x]
    os.makedirs(a.out, exist_ok=True)
    with open(a.super, "rb") as src:
        for name, info in exp.items():
            if only and name not in only:
                continue
            size = info["size"]
            off = starts[name]
            dst = os.path.join(a.out, name + ".img")
            with open(dst, "wb") as out:
                src.seek(off)
                left = size
                while left:
                    b = src.read(min(16 << 20, left))
                    if not b:
                        raise SystemExit("short read for %s" % name)
                    out.write(b)
                    left -= len(b)
            got = sha256_file(dst)
            if got != info["sha256"]:
                raise SystemExit("SHA-256 mismatch for %s: %s != %s"
                                 % (name, got, info["sha256"]))
            print("%-16s offset=%12d size=%12d sha256=%s OK"
                  % (name, off, size, got), flush=True)


if __name__ == "__main__":
    main()
