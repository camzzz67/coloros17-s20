#!/usr/bin/env python3
"""Verify a built super.img against lpdumps output and expected images.

Checks:
  - lpdumps: device size, group_basic maximum, 13 partitions, one linear
    extent each, no overlap, extents inside the cut file
  - super file size == cut size, full-file SHA-256
  - per-partition extent: EROFS magic, SHA-256 of the image bytes, zero padding
    up to the allocated partition size, expected size/hash when provided
  - 52 MiB safety margin under the device and last non-zero byte location

Usage:
  verify_super.py --super super.img --lpdumps lpdumps.txt \
      --expected expected.json --out verify.json [--cut-size N]
"""
import argparse
import hashlib
import json
import os
import re
import sys

CUT_SIZE = 9382658048          # device 9,437,184,000 - 52 MiB
DEVICE_SIZE = 9437184000
GROUP_MAX = 9432989696
MARGIN = 52 * 1024 * 1024
ORDER = ["system", "system_ext", "product", "vendor", "odm", "my_product",
         "my_stock", "my_region", "my_manifest", "my_engineering",
         "my_heytap", "my_carrier", "my_bigball"]


def parse_lpdumps(path):
    text = open(path, encoding="utf-8").read()
    layout = {}
    for m in re.finditer(r"^super: (\d+) \.\. (\d+): (\S+) \((\d+) sectors\)$", text, re.M):
        start, end, name, sectors = int(m.group(1)), int(m.group(2)), m.group(3), int(m.group(4))
        layout[name] = {"start_sector": start, "end_sector": end, "sectors": sectors}
    m = re.search(r"Partition name: super\n.*?\n  Size: (\d+) bytes", text, re.S)
    dev = int(m.group(1)) if m else None
    m = re.search(r"Name: group_basic\n  Maximum size: (\d+) bytes", text)
    gmax = int(m.group(1)) if m else None
    return {"layout": layout, "device_size": dev, "group_basic_max": gmax}


def sha256_file(path, chunk=16 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sha256_extent(fd, off, length, chunk=16 << 20):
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


def zeros(fd, off, length, chunk=4 << 20):
    pos = 0
    while pos < length:
        b = os.pread(fd, min(chunk, length - pos), off + pos)
        if not b:
            break
        if any(b):
            return False
        pos += len(b)
    return True


def last_nonzero(fd, size):
    # use SEEK_DATA to skip sparse holes, then scan the last data segment
    pos = 0
    segs = []
    while pos < size:
        try:
            d = os.lseek(fd, pos, os.SEEK_DATA)
        except OSError:
            break
        if d >= size:
            break
        try:
            h = os.lseek(fd, d, os.SEEK_HOLE)
        except OSError:
            h = size
        segs.append((d, min(h, size)))
        pos = h
    if not segs:
        return None, []
    d, h = segs[-1]
    start = max(d, h - (64 << 20))
    b = os.pread(fd, h - start, start)
    idx = len(b) - 1
    while idx >= 0 and b[idx] == 0:
        idx -= 1
    return (start + idx if idx >= 0 else None), segs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--super", required=True)
    ap.add_argument("--lpdumps", required=True)
    ap.add_argument("--expected", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--cut-size", type=int, default=CUT_SIZE)
    args = ap.parse_args()

    exp = {}
    if args.expected:
        exp = json.load(open(args.expected, encoding="utf-8"))
    lp = parse_lpdumps(args.lpdumps)
    layout = lp["layout"]
    errors = []
    if layout and list(layout.keys()) != ORDER:
        errors.append("partition order/names differ: %s" % list(layout.keys()))
    if len(layout) != 13:
        errors.append("partition count %d != 13" % len(layout))
    if lp["device_size"] != DEVICE_SIZE:
        errors.append("device size %r != %d" % (lp["device_size"], DEVICE_SIZE))
    if lp["group_basic_max"] != GROUP_MAX:
        errors.append("group_basic max %r != %d" % (lp["group_basic_max"], GROUP_MAX))

    size = os.path.getsize(args.super)
    if size != args.cut_size:
        errors.append("super size %d != cut %d" % (size, args.cut_size))
    fd = os.open(args.super, os.O_RDONLY)
    parts = {}
    last_end = 0
    prev_end = 0
    for name in ORDER:
        if name not in layout:
            errors.append("missing partition " + name)
            continue
        e = layout[name]
        off = e["start_sector"] * 512
        psize = e["sectors"] * 512
        if off < prev_end:
            errors.append("overlap at " + name)
        prev_end = off + psize
        last_end = max(last_end, off + psize)
        head = os.pread(fd, 2048, off)
        magic = head[1024:1028].hex() if len(head) >= 1028 else ""
        info = {"offset": off, "partition_size": psize, "sectors": e["sectors"],
                "erofs_magic": magic}
        if magic != "e2e1f5e0":
            errors.append("bad EROFS magic for %s: %s" % (name, magic))
        if name in exp:
            isz = exp[name]["size"]
            info["image_size"] = isz
            if isz > psize:
                errors.append("image larger than partition for " + name)
            got = sha256_extent(fd, off, isz)
            info["sha256"] = got
            info["sha256_ok"] = got == exp[name]["sha256"]
            if not info["sha256_ok"]:
                errors.append("sha mismatch for %s" % name)
            pad = psize - isz
            info["padding_bytes"] = pad
            info["padding_zero"] = zeros(fd, off + isz, pad) if pad else True
            if pad and not info["padding_zero"]:
                errors.append("non-zero padding for " + name)
        else:
            info["image_size"] = psize
        parts[name] = info
    last_nz, segs = last_nonzero(fd, size)
    tail_byte = os.pread(fd, 1, size - 1).hex()
    os.close(fd)
    margins = {
        "cut_size": args.cut_size,
        "extents_end": last_end,
        "margin_under_cut": args.cut_size - last_end,
        "margin_under_cut_mib": round((args.cut_size - last_end) / 1048576, 3),
        "margin_under_device": DEVICE_SIZE - last_end,
        "margin_under_device_mib": round((DEVICE_SIZE - last_end) / 1048576, 3),
        "required_margin": MARGIN,
    }
    if margins["margin_under_cut"] < MARGIN:
        errors.append("margin under cut below 52 MiB")
    if last_end > args.cut_size:
        errors.append("extents end beyond cut")
    full_sha = sha256_file(args.super)
    result = {
        "super": args.super,
        "size": size,
        "sha256": full_sha,
        "lpdumps": {"device_size": lp["device_size"],
                    "group_basic_max": lp["group_basic_max"],
                    "partitions": len(layout), "order": list(layout.keys())},
        "margins": margins,
        "last_nonzero_offset": last_nz,
        "tail_byte": tail_byte,
        "data_segments": len(segs),
        "partitions": parts,
        "errors": errors,
    }
    text = json.dumps(result, indent=1)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
