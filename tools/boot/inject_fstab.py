#!/usr/bin/env python3
"""Inject a first-stage fstab into an Android boot image (header v2) ramdisk.

Usage:
  inject_fstab.py --boot BOOT.img --fstab FSTAB --out OUT.img [--report FILE]

The ramdisk is a gzip-compressed newc cpio archive. Only the existing
`fstab.exynos990` entry is replaced (same cpio header fields, new size); every
other record is kept byte for byte. The boot image is rebuilt in the canonical
v2 layout (page size from the source header), with kernel, second, recovery_dtbo
and dtb copied byte for byte, the header v2 size/offset fields updated and the
mkbootimg SHA-1 id recomputed. Anything after the last section (Samsung marker,
AVB tail) is preserved unchanged.

The script reads its output back and verifies every invariant before success.
GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import argparse
import gzip
import hashlib
import json
import os
import stat
import struct
import sys

MAGIC = b"ANDROID!"
PAGE_SIZES = (2048, 4096)
HEADER_V2_SIZE = 1660
OFF_ID = 576
ID_LEN = 32
SECTIONS = ("kernel", "ramdisk", "second", "recovery_dtbo", "dtb")
CPIO_MAGIC = b"070701"
TRAILER = "TRAILER!!!"


def pad(blob, page):
    r = len(blob) % page
    return blob if not r else blob + b"\0" * (page - r)


def parse_boot(data):
    if len(data) < 1660 or data[:8] != MAGIC:
        raise ValueError("not an Android boot image")
    u32 = lambda off: struct.unpack_from("<I", data, off)[0]
    h = {
        "kernel_size": u32(8), "kernel_addr": u32(12),
        "ramdisk_size": u32(16), "ramdisk_addr": u32(20),
        "second_size": u32(24), "second_addr": u32(28),
        "tags_addr": u32(32), "page_size": u32(36),
        "header_version": u32(40), "os_version": u32(44),
        "id": data[OFF_ID:OFF_ID + ID_LEN],
        "recovery_dtbo_size": u32(1632),
        "recovery_dtbo_offset": struct.unpack_from("<Q", data, 1636)[0],
        "header_size": u32(1644), "dtb_size": u32(1648),
        "dtb_addr": struct.unpack_from("<Q", data, 1652)[0],
    }
    if h["header_version"] != 2 or h["header_size"] != HEADER_V2_SIZE:
        raise ValueError("unsupported boot header version/header_size")
    if h["page_size"] not in PAGE_SIZES:
        raise ValueError("unsupported page size")
    page = h["page_size"]
    pos = page
    for name in SECTIONS:
        sz = h[name + "_size"]
        h[name] = data[pos:pos + sz]
        if len(h[name]) != sz:
            raise ValueError("section %s truncated" % name)
        pos += (sz + page - 1) // page * page
    h["_head"] = data[:page]
    h["_tail"] = data[pos:]
    return h


def boot_id(sections):
    sh = hashlib.sha1()
    for b in sections:
        sh.update(b)
        sh.update(struct.pack("<I", len(b)))
    return sh.digest()


def build_boot(h, ramdisk):
    page = h["page_size"]
    secs = {"kernel": h["kernel"], "ramdisk": ramdisk, "second": h["second"],
            "recovery_dtbo": h["recovery_dtbo"], "dtb": h["dtb"]}
    head = bytearray(h["_head"])
    struct.pack_into("<I", head, 8, len(secs["kernel"]))
    struct.pack_into("<I", head, 16, len(secs["ramdisk"]))
    struct.pack_into("<I", head, 24, len(secs["second"]))
    struct.pack_into("<I", head, 1632, len(secs["recovery_dtbo"]))
    if secs["recovery_dtbo"]:
        rd_off = (page + len(pad(secs["kernel"], page)) +
                  len(pad(secs["ramdisk"], page)) + len(pad(secs["second"], page)))
        struct.pack_into("<Q", head, 1636, rd_off)
    else:
        struct.pack_into("<Q", head, 1636, 0)
    struct.pack_into("<I", head, 1644, HEADER_V2_SIZE)
    struct.pack_into("<I", head, 1648, len(secs["dtb"]))
    digest = boot_id([secs[n] for n in SECTIONS])
    head[OFF_ID:OFF_ID + ID_LEN] = digest + b"\0" * (ID_LEN - len(digest))
    out = bytearray(pad(bytes(head), page))
    for name in SECTIONS:
        out += pad(secs[name], page)
    return bytes(out) + h["_tail"]


class CpioRecord:
    __slots__ = ("ino", "mode", "uid", "gid", "nlink", "mtime", "devmajor",
                 "devminor", "rdevmajor", "rdevminor", "name", "data")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k, b"" if k == "data" else ("" if k == "name" else 0)))

    def raw(self):
        fields = (self.ino, self.mode, self.uid, self.gid, self.nlink,
                  self.mtime, len(self.data), self.devmajor, self.devminor,
                  self.rdevmajor, self.rdevminor, len(self.name.encode()) + 1, 0)
        out = CPIO_MAGIC + b"".join(b"%08X" % (v & 0xFFFFFFFF) for v in fields)
        name = self.name.encode() + b"\0"
        def p4(n):
            return (4 - n % 4) % 4
        out += name + b"\0" * p4(110 + len(name))
        out += self.data + b"\0" * p4(len(self.data))
        return out


def parse_cpio(data):
    recs = []
    pos = 0
    while pos + 110 <= len(data):
        if data[pos:pos + 6] != CPIO_MAGIC:
            raise ValueError("bad cpio magic at %d" % pos)
        f = [int(data[pos + 6 + i * 8:pos + 14 + i * 8], 16) for i in range(13)]
        namesize, filesize = f[11], f[6]
        name = data[pos + 110:pos + 110 + namesize].split(b"\0", 1)[0].decode()
        start = pos + 110 + namesize + ((4 - (110 + namesize) % 4) % 4)
        body = data[start:start + filesize]
        pos = start + filesize + ((4 - filesize % 4) % 4)
        if name == TRAILER:
            return recs, data[pos:]
        recs.append(CpioRecord(ino=f[0], mode=f[1], uid=f[2], gid=f[3], nlink=f[4],
                               mtime=f[5], devmajor=f[7], devminor=f[8],
                               rdevmajor=f[9], rdevminor=f[10], name=name, data=body))
    raise ValueError("cpio trailer not found")


def write_cpio(recs, tail=b""):
    out = b"".join(r.raw() for r in recs)
    tr = CpioRecord(name=TRAILER, nlink=1, mode=0)
    out += tr.raw()
    out += b"\0" * ((4 - len(out) % 4) % 4)
    return out + tail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", required=True)
    ap.add_argument("--fstab", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", default="")
    args = ap.parse_args()

    src = open(args.boot, "rb").read()
    src_sha = hashlib.sha256(src).hexdigest()
    h = parse_boot(src)
    gz = gzip.decompress(h["ramdisk"])
    recs, ctail = parse_cpio(gz)
    if not any(r.name == "fstab.exynos990" for r in recs):
        raise SystemExit("fstab.exynos990 not found in ramdisk")
    new_fstab = open(args.fstab, "rb").read()
    n = 0
    for r in recs:
        if r.name == "fstab.exynos990":
            r.data = new_fstab
            n += 1
    if n != 1:
        raise SystemExit("expected exactly one fstab.exynos990, found %d" % n)
    new_cpio = write_cpio(recs, ctail)
    new_ramdisk = gzip.compress(new_cpio, compresslevel=9, mtime=0)
    out = build_boot(h, new_ramdisk)
    with open(args.out, "wb") as f:
        f.write(out)

    # ---- self-verification -------------------------------------------------
    out_data = open(args.out, "rb").read()
    h2 = parse_boot(out_data)
    gz2 = gzip.decompress(h2["ramdisk"])
    recs2, ctail2 = parse_cpio(gz2)
    errors = []
    if h2["page_size"] != h["page_size"] or h2["header_version"] != 2 or h2["header_size"] != HEADER_V2_SIZE:
        errors.append("header fields changed")
    for key in ("kernel_addr", "ramdisk_addr", "tags_addr", "os_version",
                "dtb_addr", "second", "recovery_dtbo", "dtb", "kernel"):
        if h2[key] != h[key]:
            errors.append("section/field changed: " + key)
    if h2["_tail"] != h["_tail"]:
        errors.append("tail changed")
    if h2["id"][:20] != boot_id([h2[x] for x in SECTIONS]) or h2["id"][20:] != b"\0" * 12:
        errors.append("mkbootimg SHA-1 id mismatch")
    if len(recs2) != len(recs):
        errors.append("cpio record count changed")
    for a, b in zip(recs, recs2):
        if a.name != b.name:
            errors.append("cpio order/name changed: %s -> %s" % (a.name, b.name))
            continue
        if a.name == "fstab.exynos990":
            if b.data != new_fstab:
                errors.append("new fstab does not match input file")
            for k in ("ino", "mode", "uid", "gid", "nlink", "mtime"):
                if getattr(a, k) != getattr(b, k):
                    errors.append("fstab cpio header field changed: " + k)
        elif a.raw() != b.raw():
            errors.append("cpio record changed: " + a.name)
    if ctail2 != ctail:
        errors.append("cpio trailer tail changed")
    if len(out_data) > 61865984:
        errors.append("output larger than the S20 boot partition (61,865,984 B)")
    if out_data[:2048] and out_data[:8] != MAGIC:
        errors.append("bad magic")
    report = {
        "source": os.path.abspath(args.boot), "source_bytes": len(src),
        "source_sha256": src_sha,
        "output": os.path.abspath(args.out), "output_bytes": len(out_data),
        "output_sha256": hashlib.sha256(out_data).hexdigest(),
        "boot_partition_limit": 61865984,
        "header_version": h2["header_version"], "header_size": h2["header_size"],
        "page_size": h2["page_size"], "kernel_size": len(h2["kernel"]),
        "ramdisk_size": len(h2["ramdisk"]), "second_size": len(h2["second"]),
        "recovery_dtbo_size": len(h2["recovery_dtbo"]), "dtb_size": len(h2["dtb"]),
        "kernel_sha256": hashlib.sha256(h2["kernel"]).hexdigest(),
        "dtb_sha256": hashlib.sha256(h2["dtb"]).hexdigest(),
        "ramdisk_sha256": hashlib.sha256(h2["ramdisk"]).hexdigest(),
        "fstab_bytes": len(new_fstab),
        "fstab_sha256": hashlib.sha256(new_fstab).hexdigest(),
        "cpio_records": len(recs2),
        "cpio_entries": [r.name for r in recs2],
        "init_sha256": hashlib.sha256(next(r.data for r in recs2 if r.name == "init")).hexdigest(),
        "header_id": h2["id"][:20].hex(),
        "errors": errors,
    }
    if args.report:
        with open(args.report, "w") as f:
            json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
