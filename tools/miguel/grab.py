#!/usr/bin/env python3
"""Read entries of Miguel's ColorOS 16.0.5 x1s zip by HTTP Range only.

Source: Google Drive file id 1jGcqsYH_vxp0Wv_YBqR7t9fyXmdXGz7B,
5,897,736,122 bytes, stored (method 0) zip. Entry offsets come from
reports/miguel-zip-entries.tsv (central directory read on 2026-12-16).

Usage:
  python3 tools/miguel/grab.py list
  python3 tools/miguel/grab.py get <entry> <out-file>
  python3 tools/miguel/grab.py br-prefix <entry> <compressed-bytes> <raw-prefix> <max-out-bytes>

`br-prefix` fetches only the first N compressed bytes of a `.new.dat.br`
entry and decodes them with Node's Brotli decoder into at most M raw bytes of
the EROFS image. The full stream is never downloaded.

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import argparse
import hashlib
import os
import stat
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TSV = os.path.join(ROOT, "reports/miguel-zip-entries.tsv")
URL = ("https://drive.usercontent.google.com/download"
       "?id=1jGcqsYH_vxp0Wv_YBqR7t9fyXmdXGz7B&export=download&confirm=t")
TOTAL = 5897736122
BR_JS = os.path.join(HERE, "br_prefix.js")


def load_entries():
    rows = {}
    with open(TSV, "r", encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 6:
                continue
            d = dict(zip(head, parts + [""] * (len(head) - len(parts))))
            rows[d["name"]] = d
    return rows


def fetch_range(start, end, out):
    """Write bytes [start, end] inclusive to `out` (a path)."""
    cmd = ["curl", "-sS", "-L", "--fail", "--retry", "3", "--retry-delay", "2",
           "--max-time", "1800", "-r", "%d-%d" % (start, end), "-o", out, URL]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("range %d-%d failed: %s"
                         % (start, end, p.stderr.decode("utf-8", "replace")[:300]))
    got = os.path.getsize(out)
    if got != end - start + 1:
        raise SystemExit("range %d-%d: got %d bytes, want %d"
                         % (start, end, got, end - start + 1))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(4 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def crc32_file(path):
    c = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(4 << 20)
            if not b:
                break
            c = zlib.crc32(b, c)
    return c & 0xffffffff


def cmd_list(_args):
    for name, d in load_entries().items():
        if not name.endswith("/"):
            print("%-56s off=%12s size=%11s crc=%s"
                  % (name, d["data_offset"] or "-", d["uncompressed_size"],
                     d["crc32"]))


def cmd_get(args):
    ent = load_entries().get(args.entry)
    if not ent or not ent["data_offset"]:
        raise SystemExit("unknown or directory entry: %s" % args.entry)
    off = int(ent["data_offset"])
    size = int(ent["compressed_size"])
    if size != int(ent["uncompressed_size"]):
        raise SystemExit("%s is compressed; use br-prefix for .new.dat.br"
                         % args.entry)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".part"
    fetch_range(off, off + size - 1, tmp)
    got_crc = "%08x" % crc32_file(tmp)
    if got_crc != ent["crc32"].lower():
        os.remove(tmp)
        raise SystemExit("CRC32 mismatch for %s: %s != %s"
                         % (args.entry, got_crc, ent["crc32"]))
    os.replace(tmp, args.out)
    print("%s: offset=%d bytes=%d crc32=%s sha256=%s -> %s"
          % (args.entry, off, size, got_crc, sha256_file(args.out), args.out))


def cmd_br_prefix(args):
    ent = load_entries().get(args.entry)
    if not ent or not ent["data_offset"]:
        raise SystemExit("unknown or directory entry: %s" % args.entry)
    off = int(ent["data_offset"])
    csize = int(ent["compressed_size"])
    n = min(args.compressed_bytes, csize)
    if n <= 0 or n > csize:
        raise SystemExit("bad compressed byte count %d (entry has %d)" % (n, csize))
    tmpc = args.out + ".br"
    fetch_range(off, off + n - 1, tmpc)
    p = subprocess.run(["node", BR_JS, tmpc, args.out, str(args.max_out)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    raw = os.path.getsize(args.out) if os.path.exists(args.out) else 0
    os.remove(tmpc)
    if raw == 0:
        raise SystemExit("Brotli decode produced no output: %s"
                         % p.stderr.decode("utf-8", "replace")[-300:])
    print("%s: entry_offset=%d fetched_compressed=%d raw_prefix=%d "
          "entry_uncompressed=%s sha256_prefix=%s -> %s%s"
          % (args.entry, off, n, raw, ent["uncompressed_size"],
             sha256_file(args.out), args.out,
             (" (%s)" % p.stderr.decode("utf-8", "replace").strip())
             if p.returncode not in (0,) else ""))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    g = sub.add_parser("get")
    g.add_argument("entry")
    g.add_argument("out")
    b = sub.add_parser("br-prefix")
    b.add_argument("entry")
    b.add_argument("compressed_bytes", type=int)
    b.add_argument("out")
    b.add_argument("max_out", type=int)
    a = ap.parse_args()
    if a.cmd == "list":
        cmd_list(a)
    elif a.cmd == "get":
        cmd_get(a)
    else:
        cmd_br_prefix(a)


if __name__ == "__main__":
    main()
