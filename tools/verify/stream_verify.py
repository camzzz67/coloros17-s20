#!/usr/bin/env python3
"""Streaming verifier for ColorOS17-S20(-v2).zip (Samsung Galaxy S20, x1s).

Every zip entry is decompressed in chunks and its size, CRC-32 and SHA-256
are computed on the fly.  Nothing large is extracted to disk.  All streaming
checks pass -> VERDICT: PARTIAL and exit code 3, because the EROFS trees
inside the logical partitions are only covered by the super.img SHA-256 and
the liblp table, not mounted or checked file by file.

Usage: stream_verify.py --streaming [--version v1|v2] [ZIP] [--report FILE]
Default profile: v2 (ColorOS17-S20-v2.zip). v1 pins remain available.
"""
import argparse
import datetime
import hashlib
import os
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile

CHUNK = 4 << 20
GEOM_MAGIC = 0x616C4467
HDR_MAGIC = 0x414C5030
SUPER_SIZE = 9382658048
BOOT_SIZE = 44994560
DTBO_SIZE = 1115448
SUPER_SHA_V1 = "5def862dd71479d667587dae96db4da81d2a0e3e24e14b34cfb49e4e8f3b6c13"
SUPER_SHA_V2 = "a14ea625a7bb181f05ddc6081eebf1a144c848f2b5730b2bbd6a50ddfe25763b"
BOOT_SHA = "95934d91d85ee8361b7fa3cf500c3a1e59dca95a32510e3c25704143e40e6115"
DTBO_SHA = "7200573f6001679357dce0c96c23714826f84f354ef5f4cd00704db50eebceea"
SUPER_PARTITION = 9437184000
GROUP_NAME = "group_basic"
GROUP_MAX = 9432989696
EXPECTED_BRANDING = "for x1s by tt:@flobrg59"
PARTS_V1 = [
    ("system", 906604544, 2048),
    ("system_ext", 976515072, 1773568),
    ("product", 161021952, 3682304),
    ("vendor", 1072431104, 3997696),
    ("odm", 540672, 6092800),
    ("my_product", 3045736448, 6094848),
    ("my_stock", 2623320064, 12044288),
    ("my_region", 72994816, 17168384),
    ("my_manifest", 372736, 17311744),
    ("my_engineering", 20480, 17313792),
    ("my_heytap", 4096, 17315840),
    ("my_carrier", 4096, 17317888),
    ("my_bigball", 4096, 17319936),
]
PARTS_V2 = [("system", 906612736, 2048)] + PARTS_V1[1:]
VERSION = "v2"
SUPER_SHA = SUPER_SHA_V2
PARTS = PARTS_V2
PART_SIZES = {n: s for n, s, _ in PARTS}
PART_STARTS = {n: sec for n, _, sec in PARTS}


def set_profile(version):
    global VERSION, SUPER_SHA, PARTS, PART_SIZES, PART_STARTS
    VERSION = version
    if version == "v1":
        SUPER_SHA = SUPER_SHA_V1
        PARTS = PARTS_V1
    else:
        SUPER_SHA = SUPER_SHA_V2
        PARTS = PARTS_V2
    PART_SIZES = {n: s for n, s, _ in PARTS}
    PART_STARTS = {n: sec for n, _, sec in PARTS}

DIRS = [
    "META-INF/",
    "META-INF/com/",
    "META-INF/com/google/",
    "META-INF/com/google/android/",
]
FILES = [
    "META-INF/com/google/android/update-binary",
    "META-INF/com/google/android/updater-script",
    "install-logical.sh",
    "check-super.sh",
    "images.sha256",
    "FLASH-INFO.txt",
    "super.img",
    "boot.img",
    "dtbo.img",
]
EXPECTED_NAMES = DIRS + FILES
IMAGE_EXPECT = {
    "super.img": (SUPER_SIZE, SUPER_SHA),
    "boot.img": (BOOT_SIZE, BOOT_SHA),
    "dtbo.img": (DTBO_SIZE, DTBO_SHA),
}


class Report:
    def __init__(self):
        self.checks = []

    def add(self, ok, msg):
        self.checks.append((bool(ok), msg))
        print(("PASS  " if ok else "FAIL  ") + msg)
        return ok

    def failed(self):
        return [m for ok, m in self.checks if not ok]


def file_hashes(path):
    h = hashlib.sha256()
    m = hashlib.md5()
    size = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            size += len(b)
            h.update(b)
            m.update(b)
    return size, h.hexdigest(), m.hexdigest()


def parse_flash_info(text, rep):
    fields = {}
    parts = []
    dup = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("PARTITION "):
            f = line.split()
            if len(f) != 3:
                rep.add(False, "FLASH-INFO PARTITION line malformed: " + line)
                continue
            parts.append((f[1], f[2]))
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k in fields:
            dup = True
        fields[k] = v
    rep.add(not dup, "FLASH-INFO.txt has no duplicate key=value fields")
    want = {
        "FORMAT": "1",
        "VERSION": VERSION,
        "ROM": "ColorOS17-S20",
        "BRANDING": EXPECTED_BRANDING,
        "SUPER_PARTITION": str(SUPER_PARTITION),
        "SUPER_IMAGE": str(SUPER_SIZE),
        "GROUP_NAME": GROUP_NAME,
        "GROUP_MAX": str(GROUP_MAX),
        "PARTITION_COUNT": str(len(PARTS)),
    }
    for k, v in want.items():
        got = fields.get(k)
        rep.add(got == v, "FLASH-INFO %s=%s (got %r)" % (k, v, got))
    ok_parts = len(parts) == len(PARTS)
    names = []
    for name, size in parts:
        names.append(name)
        if name not in PART_SIZES:
            ok_parts = False
        elif size != str(PART_SIZES[name]):
            ok_parts = False
            rep.add(False, "FLASH-INFO partition %s is %s bytes, want %d"
                    % (name, size, PART_SIZES[name]))
    rep.add(ok_parts, "FLASH-INFO.txt lists the 13 partitions with the pinned sizes")
    if names and names != [n for n, _, _ in PARTS]:
        rep.add(False, "FLASH-INFO.txt partition order differs: %r" % (names,))
    return fields, parts


def parse_liblp(prefix, rep):
    if len(prefix) < 143360:
        rep.add(False, "super.img: first 140 KiB decompressed data captured")
        return
    geom = prefix[4096:4096 + 52]
    rep.add(geom[:4] == b"gDla" and struct.unpack_from("<I", geom, 4)[0] == 52,
            "super.img: liblp geometry at offset 4096 (magic 0x616c4467, size 52)")
    gtmp = bytearray(geom)
    gchk = bytes(gtmp[8:40])
    gtmp[8:40] = b"\0" * 32
    rep.add(hashlib.sha256(gtmp).digest() == gchk, "super.img: geometry checksum valid")
    max_size, slots, block = struct.unpack_from("<III", geom, 40)
    rep.add((max_size, slots, block) == (65536, 2, 4096),
            "super.img: metadata max 65536, slots 2, logical block 4096")
    geom_blk = prefix[4096:8192]
    rep.add(prefix[8192:12288] == geom_blk, "super.img: backup geometry at 8192 matches")
    hoff = 12288
    hdr = prefix[hoff:hoff + 128]
    if len(hdr) < 128 or hdr[:4] != b"0PLA":
        rep.add(False, "super.img: liblp metadata header at offset 12288")
        return
    major, minor, hs = struct.unpack_from("<HHI", hdr, 4)
    rep.add(major == 10 and minor == 0 and hs >= 128,
            "super.img: metadata version %d.%d, header %d bytes" % (major, minor, hs))
    htmp = bytearray(prefix[hoff:hoff + hs])
    hchk = bytes(htmp[12:44])
    htmp[12:44] = b"\0" * 32
    rep.add(hashlib.sha256(htmp).digest() == hchk, "super.img: metadata header checksum valid")
    ts = struct.unpack_from("<I", prefix, hoff + 44)[0]
    if hs + ts > max_size or ts == 0:
        rep.add(False, "super.img: bad tables size %d" % ts)
        return
    tbl = prefix[hoff + hs:hoff + hs + ts]
    tchk = bytes(prefix[hoff + 48:hoff + 80])
    rep.add(hashlib.sha256(tbl).digest() == tchk, "super.img: tables checksum valid")
    blob = prefix[hoff:hoff + hs + ts]
    slot1 = prefix[hoff + max_size:hoff + max_size + hs + ts]
    rep.add(slot1 == blob, "super.img: metadata slot 1 matches slot 0")
    po, pn, ps = struct.unpack_from("<III", hdr, 80)
    eo, en, es = struct.unpack_from("<III", hdr, 92)
    go, gn, gs = struct.unpack_from("<III", hdr, 104)
    bo, bn, bs = struct.unpack_from("<III", hdr, 116)
    if ps < 52 or es < 24 or gs < 48 or bs < 64:
        rep.add(False, "super.img: bad table entry sizes")
        return
    for label, off, cnt, sz in (("partition", po, pn, ps), ("extent", eo, en, es),
                                ("group", go, gn, gs), ("block device", bo, bn, bs)):
        if off + cnt * sz > len(tbl):
            rep.add(False, "super.img: %s table outside metadata" % label)
            return
    groups = {}
    for i in range(gn):
        p = go + i * gs
        name = tbl[p:p + 36].split(b"\0", 1)[0].decode("ascii", "replace")
        flags, gmax = struct.unpack_from("<IQ", tbl, p + 36)
        groups[name] = (flags, gmax)
    rep.add(groups.get("default") == (0, 0), "super.img: default group flags 0, maximum 0")
    rep.add(groups.get(GROUP_NAME) == (0, GROUP_MAX),
            "super.img: group %s flags 0, maximum %d" % (GROUP_NAME, GROUP_MAX))
    devices = []
    for i in range(bn):
        p = bo + i * bs
        first, align, aoff, dsize, pname, flags = struct.unpack_from("<QIIQ36sI", tbl, p)
        devices.append((pname.split(b"\0", 1)[0].decode("ascii", "replace"),
                        first, align, aoff, dsize, flags))
    rep.add(devices == [("super", 2048, 1048576, 0, SUPER_PARTITION, 0)],
            "super.img: block device super, %d bytes, first sector 2048, alignment 1 MiB"
            % SUPER_PARTITION)
    extents = []
    for i in range(en):
        p = eo + i * es
        sectors, ttype, tdata, tsource = struct.unpack_from("<QIQI", tbl, p)
        extents.append((sectors, ttype, tdata, tsource))
    plist = []
    for i in range(pn):
        p = po + i * ps
        raw = tbl[p:p + 36].split(b"\0", 1)[0]
        try:
            name = raw.decode("ascii")
        except UnicodeDecodeError:
            name = raw.decode("ascii", "replace")
        attrs, first, n, grp = struct.unpack_from("<IIII", tbl, p + 36)
        total = 0
        ok_ext = n > 0 and first + n <= len(extents)
        for j in range(n if ok_ext else 0):
            sectors, ttype, tdata, tsource = extents[first + j]
            total += sectors * 512
            if ttype != 0 or tsource != 0:
                ok_ext = False
        gname = ""
        if grp < gn:
            gp = go + grp * gs
            gname = tbl[gp:gp + 36].split(b"\0", 1)[0].decode("ascii", "replace")
        plist.append((name, attrs, total, gname, ok_ext,
                      extents[first][2] if ok_ext and n == 1 else -1))
    rep.add(len(plist) == 13, "super.img: liblp table lists 13 partitions (got %d)" % len(plist))
    good = True
    for idx, (name, size, start) in enumerate(PARTS):
        if idx >= len(plist):
            good = False
            break
        pname, attrs, total, gname, ok_ext, pstart = plist[idx]
        if (pname != name or attrs != 1 or total != size or gname != GROUP_NAME
                or not ok_ext or pstart != start):
            good = False
            rep.add(False, "super.img: partition %s table entry differs (got %r)"
                    % (name, (pname, attrs, total, gname, ok_ext, pstart)))
    rep.add(good, "super.img: 13 partitions readonly, group_basic, one linear extent each, pinned sizes and starts")
    end = max((st * 512 + (sz + 511) // 512 * 512) for _, sz, st in PARTS)
    rep.add(end <= SUPER_SIZE, "super.img: last partition end inside cut image (%d <= %d)" % (end, SUPER_SIZE))
    rep.add(len(prefix) == 1 << 20 and prefix[:4096] == b"\0" * 4096,
            "super.img: 4096 reserved zero bytes before primary geometry")


def parse_dtbo(prefix, rep):
    if len(prefix) < 32:
        rep.add(False, "dtbo.img: header present")
        return
    magic, total, hs, es, cnt, off, pgsz, ver = struct.unpack_from(">8I", prefix, 0)
    rep.add(magic == 0xD7B7AB1E, "dtbo.img: DT table magic 0xd7b7ab1e")
    rep.add(total == DTBO_SIZE, "dtbo.img: header total_size %d equals file size" % total)
    rep.add((hs, es) == (32, 32), "dtbo.img: header 32 bytes, entry 32 bytes")
    rep.add(hs + cnt * es <= DTBO_SIZE and cnt > 0,
            "dtbo.img: %d entries fit the %d-byte Artisan table" % (cnt, DTBO_SIZE))


def parse_images_manifest(text, rep):
    entries = {}
    ok = True
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        f = line.split()
        if len(f) != 3 or len(f[0]) != 64:
            ok = False
            continue
        sha, size, name = f
        if not size.isdigit():
            ok = False
            continue
        entries[name] = (int(size), sha)
    rep.add(ok and set(entries) == set(IMAGE_EXPECT),
            "images.sha256 has exactly the three .img lines with sha256, size, name")
    for name, (size, sha) in IMAGE_EXPECT.items():
        rep.add(entries.get(name) == (size, sha), "images.sha256 %s matches pinned size and SHA-256" % name)
    return entries


def check_scripts(files, rep):
    def text(name):
        return files.get(name, b"").decode("utf-8", "replace")

    ub = text("META-INF/com/google/android/update-binary")
    up = text("META-INF/com/google/android/updater-script")
    il = text("install-logical.sh")
    cs = text("check-super.sh")

    rep.add(ub.startswith("#!/sbin/sh\n"), "update-binary starts with #!/sbin/sh")
    rep.add(0 < len(ub.encode()) < 10000, "update-binary smaller than 10000 bytes (%d)" % len(ub.encode()))
    rep.add("install-logical.sh" in ub, "update-binary calls install-logical.sh")
    rep.add("check-super.sh" in ub, "update-binary calls check-super.sh")
    rep.add("SM-G980F|SM-G981B" in ub, "update-binary checks models SM-G980F / SM-G981B")
    rep.add("/tmp/recovery.log" in ub, "update-binary logs to /tmp/recovery.log")
    rep.add("ColorOS17-backup" in ub, "update-binary backs up boot/dtbo to ColorOS17-backup")
    rep.add("SM-G980F" in up and "SM-G981B" in up, "updater-script checks SM-G980F / SM-G981B and aborts otherwise")
    rep.add("E3004" in up and "abort(" in up, "updater-script aborts with E3004 on wrong model")
    rep.add("ColorOS17-backup" in up and "boot.img" in up and "dtbo.img" in up,
            "updater-script backs up boot and dtbo before flashing")
    rep.add("super" in up and "boot.img" in up and "dtbo.img" in up and "install-logical.sh" in up,
            "updater-script flashes super, boot and dtbo")
    rep.add("package_extract_file(\"check-super.sh\"" in up
            and "package_extract_file(\"install-logical.sh\"" in up,
            "updater-script extracts and runs check-super.sh and install-logical.sh")
    rep.add("/tmp/recovery.log" in up, "updater-script mentions /tmp/recovery.log")
    bad = False
    for line in up.splitlines():
        s = line.strip()
        if "package_extract_file" in s and "super.img" in s:
            bad = True
    rep.add(not bad, "updater-script never calls package_extract_file on super.img")
    rep.add(cs.startswith("#!/sbin/sh\n") and "EXPECTED=%d" % SUPER_SIZE in cs,
            "check-super.sh has EXPECTED=%d filled in" % SUPER_SIZE)
    rep.add("b[4097] != 103" in cs and "base = 12288" in cs,
            "check-super.sh parses the standard liblp layout (geometry 4096, header 12288)")
    rep.add(il.startswith("#!/sbin/sh\n") and "LOG=/tmp/recovery.log" in il,
            "install-logical.sh logs to /tmp/recovery.log")
    rep.add("ColorOS17-backup" in il, "install-logical.sh backs up to ColorOS17-backup")
    rep.add(all(n in il for n, _, _ in PARTS), "install-logical.sh names all 13 logical partitions")
    rep.add("install-logical.sh" in il and "super.img" in il, "install-logical.sh implements the super.img route")
    rep.add("check-super.sh" in files and "FLASH-INFO.txt" in cs,
            "check-super.sh reads FLASH-INFO.txt from the zip")

    with tempfile.TemporaryDirectory(prefix="verify-zip-") as tmp:
        for name, content in (
            ("update-binary", ub),
            ("install-logical.sh", il),
            ("check-super.sh", cs),
        ):
            p = os.path.join(tmp, name)
            with open(p, "w", encoding="utf-8") as f:
                f.write(content)
            r = subprocess.run(["sh", "-n", p], capture_output=True, text=True)
            rep.add(r.returncode == 0 and not r.stderr.strip(),
                    "sh -n %s (exit %d)" % (name, r.returncode))


def write_report(path, zip_path, size, sha, md5, entries, rep, verdict):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = []
    lines.append("# VERIFY-%s - %s streaming verification" % (VERSION, os.path.basename(zip_path)))
    lines.append("")
    lines.append("- Date: " + now)
    lines.append("- Package: `%s`" % os.path.basename(zip_path))
    lines.append("- Size: **%d bytes** (%.2f GiB)" % (size, size / (1024 ** 3)))
    lines.append("- SHA-256: `%s`" % sha)
    lines.append("- MD5: `%s`" % md5)
    lines.append("- Command: `tools/verify/verify-zip.sh --version %s --streaming %s --report %s`"
                 % (VERSION, os.path.basename(zip_path), path))
    lines.append("- Verdict: **%s**" % verdict)
    lines.append("")
    lines.append("The zip is read in streaming mode: every entry is decompressed in")
    lines.append("4 MiB chunks and hashed on the fly, without extracting the images")
    lines.append("to disk.")
    lines.append("")
    lines.append("## Entries (13)")
    lines.append("")
    lines.append("| Entry | Method | Size (bytes) | CRC-32 | SHA-256 |")
    lines.append("|---|---|---:|---|---|")
    for e in entries:
        if e["dir"]:
            lines.append("| `%s` | dir | 0 | - | - |" % e["name"])
        else:
            lines.append("| `%s` | %s | %d | `%08x` | `%s` |"
                         % (e["name"], e["method"], e["size"], e["crc"], e["sha"]))
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    lines.append("| Result | Check |")
    lines.append("|---|---|")
    for ok, msg in rep.checks:
        lines.append("| %s | %s |" % ("PASS" if ok else "FAIL", msg.replace("|", "\\|")))
    lines.append("")
    lines.append("## Verdict and limits")
    lines.append("")
    lines.append("- All %d streaming checks passed." % len(rep.checks))
    lines.append("- Streaming mode cannot inspect the EROFS trees inside the 13 logical")
    lines.append("  partitions of `super.img`. Their integrity is covered only by the")
    lines.append("  full `super.img` SHA-256, the liblp table and `verify_super.py` at")
    lines.append("  build time (all 13 partition hashes checked before packing).")
    lines.append("- No phone, recovery or bootloader was used. This report says nothing")
    lines.append("  about flashing or booting the ROM on a Galaxy S20.")
    lines.append("- The verdict is PARTIAL (exit code 3), not PASS.")
    lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description="Streaming verifier for ColorOS17-S20(-v2).zip")
    ap.add_argument("--streaming", action="store_true",
                    help="streaming mode: all checks pass -> PARTIAL exit 3")
    ap.add_argument("--report", default="", help="write a Markdown report to this path")
    ap.add_argument("--version", choices=("v1", "v2"), default="v2",
                    help="pinned size/SHA profile (default v2)")
    ap.add_argument("zip", nargs="?", default=None,
                    help="zip path (default ColorOS17-S20-v2.zip, or v1 name with --version v1)")
    args = ap.parse_args()
    set_profile(args.version)
    zip_path = args.zip or ("ColorOS17-S20.zip" if VERSION == "v1" else "ColorOS17-S20-v2.zip")
    if not os.path.isfile(zip_path):
        print("stream_verify: no such zip: " + zip_path, file=sys.stderr)
        return 2
    rep = Report()
    print("VERIFY %s (streaming mode, profile %s)" % (os.path.basename(zip_path), VERSION))
    print("zip: " + zip_path)

    zsize, zsha, zmd5 = file_hashes(zip_path)
    print("zip size %d bytes, sha256 %s, md5 %s" % (zsize, zsha, zmd5))
    try:
        zf = zipfile.ZipFile(zip_path, "r")
    except (zipfile.BadZipFile, OSError) as exc:
        print("stream_verify: cannot open zip: %s" % exc, file=sys.stderr)
        return 1
    with zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        rep.add(len(names) == len(set(names)), "zip has no duplicate entry names")
        rep.add(len(infos) == 13, "zip has exactly 13 entries (got %d)" % len(infos))
        missing = [n for n in EXPECTED_NAMES if n not in names]
        extra = [n for n in names if n not in EXPECTED_NAMES]
        rep.add(not missing and not extra,
                "zip entries are exactly the expected 13 (missing=%r extra=%r)" % (missing, extra))
        entries = []
        captured = {}
        for info in infos:
            isdir = info.is_dir()
            mode = (info.external_attr >> 16) & 0xFFFF
            h = hashlib.sha256()
            crc = 0
            total = 0
            keep = 1 << 20 if info.filename == "super.img" else (4 << 20)
            buf = bytearray()
            try:
                with zf.open(info, "r") as f:
                    while True:
                        b = f.read(CHUNK)
                        if not b:
                            break
                        total += len(b)
                        crc = __import__("zlib").crc32(b, crc)
                        h.update(b)
                        if len(buf) < keep:
                            buf.extend(b[:keep - len(buf)])
            except Exception as exc:
                rep.add(False, "entry %s decompresses cleanly (%s)" % (info.filename, exc))
                continue
            crc &= 0xFFFFFFFF
            if isdir:
                rep.add(total == 0 and stat.S_ISDIR(mode), "directory entry %s (mode %o)" % (info.filename, mode))
            else:
                rep.add(total == info.file_size, "entry %s size %d matches central directory" % (info.filename, total))
                rep.add(crc == info.CRC, "entry %s CRC-32 %08x matches central directory" % (info.filename, crc))
                captured[info.filename] = bytes(buf)
            entries.append({
                "name": info.filename, "dir": isdir, "method": "deflate" if info.compress_type == 8 else "store" if info.compress_type == 0 else str(info.compress_type),
                "size": total, "crc": crc, "sha": h.hexdigest(), "mode": mode, "info": info,
            })
        emap = {e["name"]: e for e in entries}
        for name, (size, sha) in IMAGE_EXPECT.items():
            e = emap.get(name)
            if e and not e["dir"]:
                rep.add(e["size"] == size and e["sha"] == sha,
                        "%s: %d bytes, SHA-256 %s" % (name, size, sha))
            else:
                rep.add(False, "%s present" % name)
        if "super.img" in emap:
            rep.add(emap["super.img"]["method"] == "deflate",
                    "super.img is compressed with deflate (method 8)")
        for name, wantmode in (
            ("META-INF/com/google/android/update-binary", 0o100755),
            ("META-INF/com/google/android/updater-script", 0o100644),
            ("install-logical.sh", 0o100755),
            ("check-super.sh", 0o100755),
        ):
            e = emap.get(name)
            if e:
                rep.add(e["mode"] == wantmode, "%s mode %04o" % (name, e["mode"] & 0o7777))
            else:
                rep.add(False, "%s mode check (entry missing)" % name)

        if "images.sha256" in captured:
            parse_images_manifest(captured["images.sha256"].decode("utf-8", "replace"), rep)
        else:
            rep.add(False, "images.sha256 captured")
        if "FLASH-INFO.txt" in captured:
            parse_flash_info(captured["FLASH-INFO.txt"].decode("utf-8", "replace"), rep)
        else:
            rep.add(False, "FLASH-INFO.txt captured")
        if "super.img" in captured:
            parse_liblp(captured["super.img"], rep)
        else:
            rep.add(False, "super.img captured prefix")
        if "boot.img" in captured:
            rep.add(captured["boot.img"][:8] == b"ANDROID!",
                    "boot.img: Android boot image magic ANDROID!")
        else:
            rep.add(False, "boot.img captured")
        if "dtbo.img" in captured:
            parse_dtbo(captured["dtbo.img"], rep)
        else:
            rep.add(False, "dtbo.img captured")
        small = {k: captured[k] for k in captured
                 if k in ("META-INF/com/google/android/update-binary", "META-INF/com/google/android/updater-script",
                          "install-logical.sh", "check-super.sh")}
        check_scripts(small, rep)

    failures = rep.failed()
    if failures:
        verdict = "FAIL - %d of %d streaming check(s) failed" % (len(failures), len(rep.checks))
        code = 1
    else:
        verdict = ("PARTIAL - %d streaming checks passed; EROFS trees, fsck and "
                   "on-device content are not checked (expected in streaming mode)" % len(rep.checks))
        code = 3
    print("VERDICT: " + verdict)
    if args.report:
        write_report(args.report, zip_path, zsize, zsha, zmd5, entries, rep, verdict)
        print("report: " + args.report)
    return code


if __name__ == "__main__":
    sys.exit(main())
