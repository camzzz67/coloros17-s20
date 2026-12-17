#!/usr/bin/env python3
"""Parse an Android boot image (v0-v2), extract kernel/ramdisk and list cpio.

Usage:
  python3 tools/miguel/unpack_boot.py <boot.img> <outdir>

Writes <outdir>/header.json, <outdir>/kernel, <outdir>/ramdisk.cpio.gz,
unpacks the gzip ramdisk into <outdir>/ramdisk/ and prints every record.

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import gzip
import hashlib
import json
import os
import struct
import sys


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def parse_cpio(data, outdir):
    recs = []
    pos = 0
    while pos + 110 <= len(data):
        magic = data[pos:pos + 6]
        if magic != b"070701":
            raise SystemExit("bad cpio magic at %d: %r" % (pos, magic))
        hdr = data[pos:pos + 110]
        fields = [int(hdr[6 + 8 * i:6 + 8 * (i + 1)], 16) for i in range(13)]
        (ino, mode, uid, gid, nlink, mtime, filesize, devmajor, devminor,
         rdevmajor, rdevminor, namesize, chksum) = fields
        name_start = pos + 110
        name = data[name_start:name_start + namesize - 1].decode("utf-8", "replace")
        data_start = (name_start + namesize + 3) & ~3
        body = data[data_start:data_start + filesize]
        recs.append({"name": name, "mode": mode, "uid": uid, "gid": gid,
                     "size": filesize, "sha256": sha256(body)})
        rel = name.lstrip("./")
        if rel and rel != "TRAILER!!!":
            target = os.path.join(outdir, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if mode & 0o170000 == 0o120000:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                if os.path.lexists(target):
                    os.remove(target)
                os.symlink(body.decode("utf-8", "replace"), target)
            elif mode & 0o170000 == 0o040000:
                os.makedirs(target, exist_ok=True)
            elif mode & 0o170000 == 0o100000:
                with open(target, "wb") as f:
                    f.write(body)
                os.chmod(target, mode & 0o7777)
        if name == "TRAILER!!!":
            break
        pos = (data_start + filesize + 3) & ~3
    return recs


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: unpack_boot.py <boot.img> <outdir>")
    boot, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    with open(boot, "rb") as f:
        data = f.read()
    if data[:8] != b"ANDROID!":
        raise SystemExit("not an Android boot image")
    (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size,
     second_addr, tags_addr, page_size, header_version, os_version) = \
        struct.unpack_from("<IIIIIIIIII", data, 8)
    name = data[48:64].rstrip(b"\0").decode("utf-8", "replace")
    cmdline = data[64:576].split(b"\0", 1)[0].decode("utf-8", "replace")
    if header_version >= 1:
        extra_cmdline = data[608:1632].split(b"\0", 1)[0].decode("utf-8", "replace")
    else:
        extra_cmdline = ""
    hdr = {"size": len(data), "sha256": sha256(data), "header_version": header_version,
           "kernel_size": kernel_size, "ramdisk_size": ramdisk_size,
           "second_size": second_size, "page_size": page_size,
           "os_version": "0x%08x" % os_version, "name": name,
           "cmdline": cmdline, "extra_cmdline": extra_cmdline}
    dtb_size = 0
    if header_version >= 2:
        dtb_size = struct.unpack_from("<I", data, 1648)[0]
        dtb_addr = struct.unpack_from("<Q", data, 1652)[0]
        hdr.update({"dtb_size": dtb_size, "dtb_addr": dtb_addr,
                    "header_size": 1660})
    pages = lambda n: (n + page_size - 1) // page_size * page_size if n else 0
    off = pages(2048) if header_version == 0 else pages(1660)
    # v0 header is one page; v1/v2 header occupies pages(1660) bytes
    if header_version == 0:
        off = page_size
    kernel = data[off:off + kernel_size]
    off += pages(kernel_size)
    ramdisk = data[off:off + ramdisk_size]
    off += pages(ramdisk_size)
    second = data[off:off + second_size]
    off += pages(second_size)
    dtb = data[off:off + dtb_size] if dtb_size else b""
    with open(os.path.join(outdir, "kernel"), "wb") as f:
        f.write(kernel)
    with open(os.path.join(outdir, "ramdisk.cpio.gz"), "wb") as f:
        f.write(ramdisk)
    hdr["kernel_sha256"] = sha256(kernel)
    hdr["ramdisk_sha256"] = sha256(ramdisk)
    hdr["dtb_sha256"] = sha256(dtb)
    hdr["dtb_size_actual"] = len(dtb)
    magic = ramdisk[:4]
    cpio = ramdisk
    if magic[:2] == b"\x1f\x8b":
        cpio = gzip.decompress(ramdisk)
        hdr["ramdisk_compression"] = "gzip"
    elif magic[:4] == b"\x28\xb5\x2f\xfd":
        hdr["ramdisk_compression"] = "zstd"
        raise SystemExit("zstd ramdisk not handled")
    else:
        hdr["ramdisk_compression"] = "none"
    with open(os.path.join(outdir, "ramdisk.cpio"), "wb") as f:
        f.write(cpio)
    hdr["ramdisk_cpio_size"] = len(cpio)
    hdr["ramdisk_cpio_sha256"] = sha256(cpio)
    rdir = os.path.join(outdir, "ramdisk")
    if os.path.isdir(rdir):
        import shutil
        shutil.rmtree(rdir)
    os.makedirs(rdir)
    recs = parse_cpio(cpio, rdir)
    hdr["ramdisk_records"] = len(recs)
    with open(os.path.join(outdir, "ramdisk-records.json"), "w") as f:
        json.dump(recs, f, indent=1)
    with open(os.path.join(outdir, "header.json"), "w") as f:
        json.dump(hdr, f, indent=1)
    print(json.dumps(hdr, indent=1))
    for r in recs:
        kind = "dir" if r["mode"] & 0o170000 == 0o040000 else (
            "lnk" if r["mode"] & 0o170000 == 0o120000 else "file")
        print("%-4s %6d %o %s" % (kind, r["size"], r["mode"] & 0o7777, r["name"]))


if __name__ == "__main__":
    main()
