#!/usr/bin/env python3
"""Rebuild one full partition image from the ColorOS 17 OTA payload.

The OTA zip is read as a virtual file split into parts (default:
/tmp/ota_parts/part_0 .. part_3) or as a single local file. The output image
is written directly, operation by operation, so the full partition is never
held in memory.

Usage:
  OTA_PARTS=file1,file2,... python3 tools/stream/extract.py <partition> <out.img>

Operations handled: REPLACE (0), REPLACE_BZ (1), ZERO (6), REPLACE_ZSTD (8).
The output file is pre-sized to the partition size; ZERO operations leave
sparse zero blocks. Prints the partition size and SHA-256 of the image.

Measurement helper for camzzz67/coloros17-s20. GPL-3.0-or-later.
"""
import hashlib
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feed import Payload  # noqa: E402


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: extract.py <partition> <out.img>")
    name, outp = sys.argv[1], sys.argv[2]
    pl = Payload()
    if name not in pl.parts:
        raise SystemExit("unknown partition: %s" % name)
    info = pl.parts[name]
    bs = pl.block_size
    size = info["size"]
    written = 0
    with open(outp, "wb") as out:
        out.truncate(size)
        for op in info["ops"]:
            t = op["type"]
            if t == 6:
                continue
            data = pl.decompress(op)
            o = 0
            for start, num in op["dst"]:
                n = bs * num
                chunk = data[o:o + n]
                if len(chunk) != n:
                    raise SystemExit("short data for op type %d at block %d" % (t, start))
                out.seek(start * bs)
                out.write(chunk)
                written += n
                o += n
            if o != len(data):
                raise SystemExit("extra data in op type %d: %d != %d" % (t, o, len(data)))
    h = hashlib.sha256()
    with open(outp, "rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    print("%s size=%d written=%d sha256=%s" % (name, size, written, h.hexdigest()))


if __name__ == "__main__":
    main()
