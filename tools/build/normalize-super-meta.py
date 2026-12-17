#!/usr/bin/env python3
"""Rewrite a compact lpmake metadata header into the standard liblp layout.

lpmake called without --image writes only the table, with the geometry at
offset 0 and the header at offset 4096.  Android's liblp (and this repository's
checker scripts) expects the standard layout: 4096 reserved bytes, primary and
backup geometry at 4096 and 8192, then two metadata slots of 65536 bytes at
12288 and 77824.  Partition data starts at 1 MiB in both layouts, so the data
is left untouched and only the first 1 MiB is rewritten.

Usage: normalize-super-meta.py SUPER.img
"""
import hashlib
import os
import struct
import sys

GEOM_MAGIC = 0x616C4467
HDR_MAGIC = 0x414C5030
RESERVED = 4096
GEOM_SIZE = 4096
DATA_START = 1 << 20


def fail(msg):
    raise SystemExit("normalize-super-meta: " + msg)


def main():
    if len(sys.argv) != 2:
        fail("usage: normalize-super-meta.py SUPER.img")
    path = sys.argv[1]
    fd = os.open(path, os.O_RDWR)
    try:
        head = os.pread(fd, DATA_START, 0)
        if len(head) < DATA_START:
            fail("image is shorter than 1 MiB")
        if head[4096:4100] == b"gDla" and head[12288:12292] == b"0PLA":
            print("normalize-super-meta: already standard layout")
            return 0
        if head[0:4] != b"gDla":
            fail("no liblp geometry at offset 4096 or 0")
        gm, gsz = struct.unpack_from("<II", head, 0)
        if gm != GEOM_MAGIC or gsz != 52:
            fail("bad geometry header")
        gchk = head[8:40]
        gtmp = bytearray(head[:52])
        gtmp[8:40] = b"\0" * 32
        if hashlib.sha256(gtmp).digest() != gchk:
            fail("geometry checksum mismatch")
        max_size, slots, block = struct.unpack_from("<III", head, 40)
        if max_size == 0 or slots == 0 or block == 0:
            fail("bad geometry fields")
        if RESERVED + 2 * GEOM_SIZE + slots * max_size > DATA_START:
            fail("metadata does not fit before 1 MiB")

        hoff = 4096
        if head[hoff:hoff + 4] != b"0PLA":
            fail("no liblp metadata header at offset 4096")
        major, minor, hs = struct.unpack_from("<HHI", head, hoff + 4)
        if major != 10 or hs < 128:
            fail("unsupported liblp metadata header")
        hchk = head[hoff + 12:hoff + 44]
        htmp = bytearray(head[hoff:hoff + hs])
        htmp[12:44] = b"\0" * 32
        if hashlib.sha256(htmp).digest() != hchk:
            fail("header checksum mismatch")
        ts = struct.unpack_from("<I", head, hoff + 44)[0]
        if ts == 0 or hs + ts > max_size:
            fail("bad tables size")
        tchk = head[hoff + 48:hoff + 80]
        blob = head[hoff:hoff + hs + ts]
        if hashlib.sha256(blob[hs:]).digest() != tchk:
            fail("tables checksum mismatch")
        if hoff + hs + ts > DATA_START:
            fail("metadata runs past 1 MiB")

        geom = bytes(gtmp[:8]) + hashlib.sha256(gtmp).digest() + bytes(gtmp[40:52])
        geom = geom + b"\0" * (GEOM_SIZE - 52)
        out = bytearray(RESERVED)
        out += geom + geom
        for _ in range(slots):
            out += blob + b"\0" * (max_size - len(blob))
        if len(out) > DATA_START:
            fail("standard metadata does not fit before 1 MiB")
        out += b"\0" * (DATA_START - len(out))

        n = 0
        while n < len(out):
            n += os.pwrite(fd, out[n:n + 65536], n)
        os.fsync(fd)
        print("normalize-super-meta: rewrote first 1 MiB, %d slot(s), metadata blob %d bytes"
              % (slots, len(blob)))
        return 0
    finally:
        os.close(fd)


if __name__ == "__main__":
    sys.exit(main())
