#!/usr/bin/env python3
"""Write one rebuilt EROFS image into its super.img extent, punching holes in
the source as it goes so that both files never need full space at once.

Usage: fill_super.py --super super.img --lpdumps lpdumps.txt --partition NAME \
                    --image OUT.img [--keep-image]

The extent offset and partition size are read from `lpdumps` output. Only the
actual image size is written; the tail of the partition stays a zero hole.
After the copy the extent is read back and its SHA-256 checked against the
image hash.
"""
import argparse
import ctypes
import hashlib
import os
import re
import sys

FALLOC_FL_KEEP_SIZE = 0x01
FALLOC_FL_PUNCH_HOLE = 0x02


def parse_extents(lpdumps_path):
    ext = {}
    cur = None
    with open(lpdumps_path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\s+Name:\s+(\S+)", line)
            if m:
                cur = m.group(1)
                continue
            m = re.match(r"\s+0 \.\. (\d+) linear super (\d+)", line)
            if m and cur:
                count = int(m.group(1)) + 1
                start = int(m.group(2))
                ext[cur] = (start * 512, count * 512)
                cur = None
    return ext


def punch(fd, off, length):
    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    libc.fallocate.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_longlong, ctypes.c_longlong]
    libc.fallocate.restype = ctypes.c_int
    rc = libc.fallocate(fd, FALLOC_FL_KEEP_SIZE | FALLOC_FL_PUNCH_HOLE, off, length)
    return rc == 0


def sha256_region(fd, off, length, chunk=16 << 20):
    h = hashlib.sha256()
    pos = 0
    while pos < length:
        b = os.pread(fd, min(chunk, length - pos), off + pos)
        if not b:
            h.update(b"\0" * (length - pos))
            break
        h.update(b)
        pos += len(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--super", required=True)
    ap.add_argument("--lpdumps", required=True)
    ap.add_argument("--partition", required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--keep-image", action="store_true")
    args = ap.parse_args()

    ext = parse_extents(args.lpdumps)
    if args.partition not in ext:
        raise SystemExit("partition not in lpdumps: " + args.partition)
    off, psize = ext[args.partition]
    isz = os.path.getsize(args.image)
    if isz > psize:
        raise SystemExit("image (%d) larger than partition (%d)" % (isz, psize))

    sfd = os.open(args.super, os.O_RDWR)
    ifd = os.open(args.image, os.O_RDWR)
    h = hashlib.sha256()
    chunk = 16 << 20
    pos = 0
    while pos < isz:
        b = os.pread(ifd, min(chunk, isz - pos), pos)
        if not b:
            break
        h.update(b)
        if any(b):
            n = 0
            while n < len(b):
                n += os.pwrite(sfd, b[n:n + 65536], off + pos + n)
        if not punch(ifd, pos, len(b)):
            # fallback: zero the already-copied source chunk to release space
            os.pwrite(ifd, b"\0" * len(b), pos)
        pos += len(b)
    img_sha = h.hexdigest()
    os.close(ifd)
    if not args.keep_image:
        os.remove(args.image)
    back = sha256_region(sfd, off, isz)
    os.close(sfd)
    ok = back == img_sha
    print("partition=%s offset=%d partition_size=%d image_size=%d sha256=%s readback=%s ok=%s"
          % (args.partition, off, psize, isz, img_sha, back, ok))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
