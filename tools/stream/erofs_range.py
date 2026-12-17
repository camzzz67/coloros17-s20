#!/usr/bin/env python3
"""Read files inside EROFS partitions of the OTA over HTTP Range only.

No partition is written to disk. The OTA manifest maps each 4 KiB block of a
partition to one update_engine operation; a requested block is fetched as its
compressed operation over Range, decompressed in memory, and cached (LRU).
The EROFS reader handles flat plain, flat inline and chunk-compressed inodes
(LZ4 and zstd pclusters).

Usage:
  OTA_CHECK='https://.../downloadCheck?...' python3 tools/stream/erofs_range.py \
      --part system --list /system/etc/vintf
  ... --part system --get /system/build.prop
  ... --part product --stat /etc/vintf/manifest

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import argparse
import bz2
import hashlib
import os
import stat
import struct
import subprocess
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http_extract import OtaSource, get_manifest  # noqa: E402

EROFS_MAGIC = 0xE0F5E1E2
LZ4_SHIFTED_MAX = 15


def lz4_block(src, out_len):
    out = bytearray()
    i = 0
    n = len(src)
    while i < n and len(out) < out_len:
        token = src[i]
        i += 1
        lit = token >> 4
        if lit == 15:
            while i < n:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        if i + lit > n:
            raise ValueError("lz4: literals past the end")
        out += src[i:i + lit]
        i += lit
        if i + 1 >= n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        mlen = token & 15
        if mlen == 15:
            while i < n:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        mlen += 4
        start = len(out) - offset
        if start < 0:
            raise ValueError("lz4: match before start")
        for k in range(mlen):
            if start + k >= len(out):
                raise ValueError("lz4: match past the end")
            out.append(out[start + k])
    return bytes(out[:out_len])


def pcluster(src, algorithm, want):
    if algorithm == 3:
        done = subprocess.run(["zstd", "-d", "-c"], input=src,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if done.returncode != 0:
            raise ValueError("zstd pcluster: %s"
                             % done.stderr.decode("utf-8", "replace").strip())
        return done.stdout[:want]
    start = 0
    if src and src[0] == 0:
        start = len(src) - len(src.lstrip(b"\0"))
    return lz4_block(src[start:], want)


class OtaBlockDevice:
    """Block reader for one partition, backed by OTA Range requests."""

    BLOCK = 4096

    def __init__(self, src, blob0, parts, name, ops_cache=6):
        if name not in parts:
            raise SystemExit("unknown partition: %s" % name)
        self.src = src
        self.blob0 = blob0
        self.name = name
        self.size = parts[name]["size"]
        self.ops = parts[name]["ops"]
        self.ops_cache = OrderedDict()
        self.ops_cache_max = ops_cache
        self.cache = OrderedDict()
        self.cache_max = 256
        self.bytes_fetched = 0
        self.range_requests = 0
        # dst block -> op index
        self.extents = []
        for i, op in enumerate(self.ops):
            if op["type"] == 6:
                # ZERO ops may have dst extents too
                pass
            for blk, num in op["dst"]:
                if num:
                    self.extents.append((blk, blk + num, i))
        self.extents.sort()

    def _fetch(self, start, end):
        self.range_requests += 1
        self.bytes_fetched += end - start + 1
        return self.src.fetch(start, end)

    def _op_data(self, oi):
        if oi in self.ops_cache:
            self.ops_cache.move_to_end(oi)
            return self.ops_cache[oi]
        op = self.ops[oi]
        if op["type"] == 6:
            n = sum(num for _, num in op["dst"]) * self.BLOCK
            data = bytes(n)
        elif op["type"] == 0:
            start = self.blob0 + op["off"]
            data = self._fetch(start, start + op["len"] - 1)
        else:
            start = self.blob0 + op["off"]
            raw = self._fetch(start, start + op["len"] - 1)
            if op["type"] == 1:
                data = bz2.decompress(raw)
            elif op["type"] == 8:
                p = subprocess.run(["zstd", "-d", "-c"], input=raw,
                                   stdout=subprocess.PIPE, check=True)
                data = p.stdout
            else:
                raise ValueError("unsupported OTA op type %d" % op["type"])
        self.ops_cache[oi] = data
        while len(self.ops_cache) > self.ops_cache_max:
            self.ops_cache.popitem(last=False)
        return data

    def _block_index(self, blk):
        # binary search for extent containing blk
        lo, hi = 0, len(self.extents)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.extents[mid][0] <= blk:
                lo = mid + 1
            else:
                hi = mid
        if lo == 0:
            raise ValueError("block %d not mapped in %s" % (blk, self.name))
        start, end, oi = self.extents[lo - 1]
        if not (start <= blk < end):
            raise ValueError("block %d not mapped in %s" % (blk, self.name))
        op = self.ops[oi]
        # position of blk inside the concatenation of dst extents of this op
        k = 0
        for dblk, num in op["dst"]:
            if dblk <= blk < dblk + num:
                off = (blk - dblk) * self.BLOCK
                data = self._op_data(oi)
                return data[off:off + self.BLOCK], k
            k += num
        raise ValueError("block %d outside op dst extents" % blk)

    def _block(self, blk):
        if blk in self.cache:
            self.cache.move_to_end(blk)
            return self.cache[blk]
        data, _ = self._block_index(blk)
        self.cache[blk] = data
        while len(self.cache) > self.cache_max:
            self.cache.popitem(last=False)
        return data

    def read(self, off, length):
        if off < 0 or length <= 0:
            return b""
        if off + length > self.size:
            length = self.size - off
        out = bytearray()
        pos = off
        end = off + length
        while pos < end:
            blk = pos // self.BLOCK
            inblk = pos % self.BLOCK
            take = min(self.BLOCK - inblk, end - pos)
            data = self._block(blk)
            out += data[inblk:inblk + take]
            pos += take
        return bytes(out)


class ErofsImage:
    def __init__(self, dev):
        self.dev = dev
        self.size = dev.size
        sb = dev.read(1024, 128)
        if len(sb) < 128 or struct.unpack_from("<I", sb, 0)[0] != EROFS_MAGIC:
            raise ValueError("%s: no erofs superblock" % dev.name)
        self.sb = sb
        self.blksz = 1 << sb[12]
        self.root_nid = struct.unpack_from("<H", sb, 14)[0]
        self.meta_blk = struct.unpack_from("<I", sb, 40)[0]
        self.inos = struct.unpack_from("<Q", sb, 16)[0]
        self.feature_compat = struct.unpack_from("<I", sb, 80)[0]
        self.feature_incompat = struct.unpack_from("<I", sb, 84)[0]

    def read(self, off, length):
        return self.dev.read(off, length)

    def inode_at(self, nid):
        base = self.meta_blk * self.blksz + nid * 32
        raw = self.read(base, 64)
        if len(raw) < 32:
            raise ValueError("inode %d past the end" % nid)
        fmt, xic = struct.unpack_from("<HH", raw, 0)
        extended = fmt & 1
        ino = {"nid": nid, "base": base, "layout": (fmt >> 1) & 7,
               "isize": 64 if extended else 32}
        ino["mode"] = struct.unpack_from("<H", raw, 4)[0]
        if extended:
            ino["size"] = struct.unpack_from("<Q", raw, 8)[0]
            ino["blkaddr"] = struct.unpack_from("<I", raw, 16)[0]
        else:
            ino["size"] = struct.unpack_from("<I", raw, 8)[0]
            ino["blkaddr"] = struct.unpack_from("<I", raw, 16)[0]
        ino["xattr"] = 0 if xic == 0 else 8 + 4 * xic
        return ino

    def readfile(self, ino):
        base = ino["base"]
        if ino["layout"] == 0:
            return self.read(ino["blkaddr"] * self.blksz, ino["size"])
        if ino["layout"] == 2:
            inline_at = base + ino["isize"] + ino["xattr"]
            inline_len = ino["size"] % self.blksz
            head_len = ino["size"] - inline_len
            out = b""
            if head_len:
                out += self.read(ino["blkaddr"] * self.blksz, head_len)
            if inline_len:
                out += self.read(inline_at, inline_len)
            return out
        if ino["layout"] == 3:
            return self._readfile_compact(ino)
        raise ValueError("nid %d: datalayout %d is not read"
                         % (ino["nid"], ino["layout"]))

    def _decode_compacted(self, blob, encodebits, i, lobits=12, lomask=0xfff):
        bit = encodebits * i
        v = int.from_bytes(blob[bit // 8:bit // 8 + 4], "little") >> (bit & 7)
        return v & lomask, (v >> lobits) & 3

    def _load_compact_entry(self, ino, lcn, hdr):
        totalidx = (ino["size"] + self.blksz - 1) // self.blksz
        ebase = hdr + 8
        advise = struct.unpack_from("<H", self.read(hdr, 8), 4)[0]
        c4 = ((32 - ebase % 32) // 4) & 7
        c2 = 0
        if (advise & 1) and c4 < totalidx:
            c2 = ((totalidx - c4) // 16) * 16
        pos = ebase
        shift = 2
        l = lcn
        if l >= c4:
            pos += c4 * 4
            l -= c4
            if l < c2:
                shift = 1
            else:
                pos += c2 * 2
                l -= c2
        pos += l << shift
        vcnt = 2 if shift == 2 else 16
        span = vcnt << shift
        pack_base = pos // self.blksz * self.blksz + (pos % self.blksz // span) * span
        blob = self.read(pack_base, span)
        encodebits = (span - 4) * 8 // vcnt
        i = (pos - pack_base) >> shift
        lo, typ = self._decode_compacted(blob, encodebits, i)
        if typ == 2:
            # NONHEAD: compressed block count, delta to head, or pack-tail delta
            if lo & 0x800:
                return {"type": typ, "lo": lo, "delta0": 1,
                        "cblks": lo & ~0x800, "pblk": None, "clusterofs": 4096}
            if i + 1 != vcnt:
                return {"type": typ, "lo": lo, "delta0": lo,
                        "cblks": 0, "pblk": None, "clusterofs": 4096}
            prev_lo, prev_typ = self._decode_compacted(blob, encodebits, i - 1)
            if prev_typ != 2:
                prev_lo = 0
            elif prev_lo & 0x800:
                prev_lo = 1
            return {"type": typ, "lo": lo, "delta0": prev_lo + 1,
                    "cblks": 0, "pblk": None, "clusterofs": 4096}
        big = bool(advise & 2)
        if not big:
            nblk = 1
            j = i
            while j > 0:
                j -= 1
                lo2, t2 = self._decode_compacted(blob, encodebits, j)
                if t2 == 2:
                    j -= lo2
                if j >= 0:
                    nblk += 1
        else:
            nblk = 0
            j = i
            while j > 0:
                j -= 1
                lo2, t2 = self._decode_compacted(blob, encodebits, j)
                if t2 == 2:
                    if lo2 & 0x800:
                        j -= 1
                        nblk += lo2 & ~0x800
                        continue
                    if lo2 <= 1:
                        raise ValueError("nid %d: bad compact delta" % ino["nid"])
                    j -= lo2 - 2
                    continue
                nblk += 1
        tail = struct.unpack_from("<I", blob, span - 4)[0]
        return {"type": typ, "lo": lo, "pblk": tail + nblk,
                "clusterofs": lo, "delta0": 0, "cblks": 0}

    def _readfile_compact(self, ino):
        hdr = (ino["base"] + ino["isize"] + ino["xattr"] + 7) & ~7
        raw = self.read(hdr, 8)
        advise = struct.unpack_from("<H", raw, 4)[0]
        alg = (raw[6] & 15, raw[6] >> 4)
        lclusterbits = 12 + (raw[7] & 7)
        if lclusterbits != 12:
            raise ValueError("nid %d: lclusterbits %d is not 12"
                             % (ino["nid"], lclusterbits))
        if advise & 0x20:
            raise ValueError("nid %d: fragment pcluster not handled" % ino["nid"])
        if advise & 0x08:
            raise ValueError("nid %d: inline pcluster not handled" % ino["nid"])
        totalidx = (ino["size"] + self.blksz - 1) // self.blksz
        entries = [self._load_compact_entry(ino, lcn, hdr)
                   for lcn in range(totalidx)]
        out = bytearray(ino["size"])
        filled = 0
        lcn = 0
        while lcn < totalidx:
            e = entries[lcn]
            if e["type"] == 2:
                lcn += 1
                continue
            la = lcn * 4096 + e["clusterofs"]
            if la >= ino["size"]:
                break
            nxt = lcn + 1
            while nxt < totalidx and entries[nxt]["type"] == 2:
                nxt += 1
            if nxt < totalidx:
                end = nxt * 4096 + entries[nxt]["clusterofs"]
            else:
                end = ino["size"]
            llen = min(end, ino["size"]) - la
            if llen <= 0:
                lcn = max(nxt, lcn + 1)
                continue
            if e["type"] == 0:
                plen = 4096
            else:
                big = bool(advise & (2 if e["type"] == 1 else 4))
                cblks = 0
                if big and lcn + 1 < totalidx and entries[lcn + 1]["type"] == 2:
                    cblks = entries[lcn + 1]["cblks"]
                plen = (cblks or 1) * 4096
            rawp = self.read(e["pblk"] * self.blksz, plen)
            if e["type"] == 0:
                # plain pcluster (shifted/interlaced)
                if advise & 0x10:
                    data = rawp[e["clusterofs"]:e["clusterofs"] + llen]
                else:
                    data = rawp[:llen]
            else:
                algo = alg[0] if e["type"] == 1 else alg[1]
                data = pcluster(rawp, algo, llen)
                if len(data) < llen:
                    raise ValueError("nid %d: pcluster %d gave %d of %d bytes"
                                     % (ino["nid"], e["pblk"], len(data), llen))
            out[la:la + llen] = data[:llen]
            filled += llen
            lcn = max(nxt, lcn + 1)
        if filled != ino["size"]:
            raise ValueError("nid %d: %d bytes decoded, %d declared"
                             % (ino["nid"], filled, ino["size"]))
        return bytes(out)

    def dirents(self, ino):
        if stat.S_IFMT(ino["mode"]) != stat.S_IFDIR:
            raise ValueError("nid %d is not a directory" % ino["nid"])
        data = self.readfile(ino)
        out = []
        for start in range(0, len(data), self.blksz):
            block = data[start:start + self.blksz]
            if len(block) < 12:
                break
            first = struct.unpack_from("<H", block, 8)[0]
            if first == 0 or first > len(block):
                continue
            count = first // 12
            for index in range(count):
                off = index * 12
                nid, nameoff, ftype, _ = struct.unpack_from("<QHBB", block, off)
                if nameoff < 12 or nameoff >= len(block):
                    continue
                if index + 1 < count:
                    end = struct.unpack_from("<H", block, off + 12 + 8)[0]
                else:
                    end = len(block)
                if end <= nameoff or end > len(block):
                    end = len(block)
                chunk = block[nameoff:end]
                cut = chunk.find(b"\0")
                if cut >= 0:
                    chunk = chunk[:cut]
                if not chunk or len(chunk) > 255:
                    continue
                try:
                    name = chunk.decode("ascii")
                except UnicodeDecodeError:
                    continue
                if name:
                    out.append((name, nid, ftype))
        return out

    def lookup(self, path):
        pending = [p for p in path.split("/") if p]
        ino = self.inode_at(self.root_nid)
        hops = 0
        while pending:
            part = pending.pop(0)
            if part == ".":
                continue
            if stat.S_IFMT(ino["mode"]) != stat.S_IFDIR:
                raise FileNotFoundError(path)
            found = None
            for name, nid, _ftype in self.dirents(ino):
                if name == part:
                    found = nid
                    break
            if found is None:
                raise FileNotFoundError(path)
            ino = self.inode_at(found)
            if stat.S_IFMT(ino["mode"]) == stat.S_IFLNK:
                hops += 1
                if hops > 40:
                    raise FileNotFoundError(path)
                target = self.readfile(ino).decode("utf-8", "replace")
                if target.startswith("/"):
                    ino = self.inode_at(self.root_nid)
                pending = [p for p in target.split("/") if p] + pending
        return ino

    def listdir(self, path):
        ino = self.lookup(path)
        rows = []
        for name, nid, _ftype in self.dirents(ino):
            if name in (".", ".."):
                continue
            child = self.inode_at(nid)
            kind = "dir" if stat.S_IFMT(child["mode"]) == stat.S_IFDIR else (
                "link" if stat.S_IFMT(child["mode"]) == stat.S_IFLNK else "file")
            rows.append((name, kind, child["size"], child))
        return rows

    def get(self, path):
        return self.readfile(self.lookup(path))


class OtaErofs:
    def __init__(self, ops_cache=6):
        self.src = OtaSource()
        self.data0, self.blob0, self.bs, self.parts = get_manifest(self.src)
        self.ops_cache = ops_cache
        self.images = {}
        self.manifest_bytes = self.blob0 - self.data0 - 24

    def image(self, name):
        if name not in self.images:
            dev = OtaBlockDevice(self.src, self.blob0, self.parts, name,
                                 ops_cache=self.ops_cache)
            self.images[name] = ErofsImage(dev)
        return self.images[name]

    def stats(self):
        out = {}
        for name, img in self.images.items():
            dev = img.dev
            out[name] = {
                "ranges": dev.range_requests,
                "bytes": dev.bytes_fetched,
                "ops_cached": len(dev.ops_cache),
            }
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", metavar="PATH")
    g.add_argument("--get", metavar="PATH")
    g.add_argument("--stat", metavar="PATH")
    ap.add_argument("--out", help="write --get output to this file")
    a = ap.parse_args()
    ota = OtaErofs()
    img = ota.image(a.part)
    if a.list:
        for name, kind, size, _ino in sorted(img.listdir(a.list)):
            print("%-8s %10d %s" % (kind, size, name))
    elif a.stat:
        ino = img.lookup(a.stat)
        print("mode=%o size=%d nid=%d layout=%d"
              % (ino["mode"], ino["size"], ino["nid"], ino["layout"]))
    else:
        data = img.get(a.get)
        if a.out:
            with open(a.out, "wb") as f:
                f.write(data)
            print("%s -> %s (%d bytes, sha256 %s)"
                  % (a.get, a.out, len(data), hashlib.sha256(data).hexdigest()))
        else:
            sys.stdout.buffer.write(data)
    st = ota.stats().get(a.part, {})
    print("range=%d bytes=%d" % (st.get("ranges", 0), st.get("bytes", 0)),
          file=sys.stderr)


if __name__ == "__main__":
    main()
