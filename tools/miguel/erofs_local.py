#!/usr/bin/env python3
"""Read files from a local EROFS prefix image (e.g. a decoded Brotli prefix).

The image may be shorter than the original partition: both the prefix length
and the declared full size are needed. Reads beyond the prefix raise an error.

Usage:
  python3 tools/miguel/erofs_local.py --image PREFIX --size FULL list PATH
  python3 tools/miguel/erofs_local.py --image PREFIX --size FULL get PATH [OUT]
  python3 tools/miguel/erofs_local.py --image PREFIX --size FULL stat PATH

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import argparse
import hashlib
import os
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools/stream"))
from erofs_range import ErofsImage  # noqa: E402


class PrefixDev:
    BLOCK = 4096

    def __init__(self, path, full_size):
        self.f = open(path, "rb")
        self.prefix = os.path.getsize(path)
        self.size = full_size
        self.name = os.path.basename(path)

    def read(self, off, length):
        if off < 0 or length <= 0:
            return b""
        if off + length > self.size:
            length = self.size - off
        if off + length > self.prefix:
            raise ValueError("read %d+%d beyond prefix %d (full %d)"
                             % (off, length, self.prefix, self.size))
        self.f.seek(off)
        d = self.f.read(length)
        if len(d) != length:
            raise ValueError("short read at %d" % off)
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--size", type=int, required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list")
    g.add_argument("--get", nargs="+")
    g.add_argument("--stat")
    a = ap.parse_args()
    img = ErofsImage(PrefixDev(a.image, a.size))
    if a.list is not None:
        try:
            rows = img.listdir(a.list)
        except Exception as e:
            print("ERR %s: %s" % (type(e).__name__, e), file=sys.stderr)
            sys.exit(1)
        for name, kind, size, _ino in sorted(rows):
            print("%-8s %10d %s" % (kind, size, name))
    elif a.stat:
        ino = img.lookup(a.stat)
        print("mode=%o size=%d nid=%d layout=%d"
              % (ino["mode"], ino["size"], ino["nid"], ino["layout"]))
    else:
        path = a.get[0]
        data = img.get(path)
        if len(a.get) > 1:
            with open(a.get[1], "wb") as f:
                f.write(data)
            print("%s -> %s (%d bytes, sha256 %s)"
                  % (path, a.get[1], len(data), hashlib.sha256(data).hexdigest()))
        else:
            sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()
