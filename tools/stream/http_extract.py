#!/usr/bin/env python3
"""Extract one full partition image from the OnePlus 15 EU OTA over HTTP Range.

The OTA ZIP is streamed from the CDN; no full copy is written to disk. The
downloadCheck URL is resolved like the system updater does (header
`userId: oplus-ota|16002018`), so it can be re-resolved when the short-lived
CDN signature expires.

Usage:
  OTA_CHECK='https://.../downloadCheck?...' python3 tools/stream/http_extract.py <partition> <out.img>
or:
  OTA_URL='https://gauss-...zip?sign=...' python3 tools/stream/http_extract.py <partition> <out.img>

Operations handled: REPLACE (0), REPLACE_BZ (1), ZERO (6), REPLACE_ZSTD (8).
The output is pre-sized to the partition size; ZERO blocks stay sparse.
Prints the partition size and SHA-256 of the image.

GPL-3.0-or-later. Part of camzzz67/coloros17-s20.
"""
import bz2
import hashlib
import json
import os
import struct
import subprocess
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feed import fields  # noqa: E402

UA = "Dalvik/2.1.0 (Linux; Android 16)"
OTA_HEADERS = {
    "User-Agent": UA,
    "userId": "oplus-ota|16002018",
    "Accept": "*/*",
    "Accept-Encoding": "identity",
}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def resolve_check(url):
    """HEAD the downloadCheck URL without following redirects -> CDN URL."""
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, method="HEAD", headers=OTA_HEADERS)
    try:
        opener.open(req, timeout=60)
        raise SystemExit("downloadCheck did not redirect")
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location") or e.headers.get("location")
        if e.code in (301, 302, 303, 307, 308) and loc:
            return loc
        raise SystemExit("downloadCheck HTTP %d: no Location" % e.code)


class OtaSource:
    def __init__(self):
        self.check = os.environ.get("OTA_CHECK", "").strip()
        self.url = os.environ.get("OTA_URL", "").strip()
        if not self.url and self.check:
            self.url = resolve_check(self.check)

    def refresh(self):
        if not self.check:
            raise SystemExit("CDN URL refused and OTA_CHECK is not set")
        self.url = resolve_check(self.check)

    def fetch(self, start, end):
        """Fetch bytes [start, end] inclusive with curl (HTTP/1.1, Range)."""
        for attempt in range(3):
            cmd = ["curl", "--http1.1", "-sS", "--fail", "--max-time", "600",
                   "-H", "User-Agent: " + UA,
                   "-r", "%d-%d" % (start, end), self.url]
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if p.returncode == 0 and len(p.stdout) == end - start + 1:
                return p.stdout
            if attempt < 2 and self.check:
                self.refresh()
                continue
            raise SystemExit("range %d-%d failed (rc=%d, %d bytes): %s"
                             % (start, end, p.returncode, len(p.stdout),
                                p.stderr.decode("utf-8", "replace")[:200]))

    def stream(self, start, end):
        """Yield bytes of [start, end] from one curl process, re-resolving on error."""
        cmd = ["curl", "--http1.1", "-sS", "--fail", "--max-time", "1800",
               "-H", "User-Agent: " + UA,
               "-r", "%d-%d" % (start, end), self.url]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             bufsize=1024 * 1024)
        try:
            while True:
                b = p.stdout.read(1024 * 1024)
                if not b:
                    break
                yield b
        finally:
            p.stdout.close()
            rc = p.wait()
            if rc != 0:
                raise SystemExit("stream range %d-%d failed rc=%d: %s"
                                 % (start, end, rc,
                                    p.stderr.read().decode("utf-8", "replace")[:200]))


def get_manifest(src):
    head = src.fetch(0, 4095)
    if head[:4] != b"PK\x03\x04":
        raise SystemExit("not a ZIP local header")
    fnl, exl = struct.unpack_from("<HH", head, 26)
    data0 = 30 + fnl + exl
    hdr = src.fetch(data0, data0 + 23)
    if hdr[:4] != b"CrAU":
        raise SystemExit("not an update_engine payload")
    ver, msize, msig = struct.unpack(">QQI", hdr[4:24])
    man = src.fetch(data0 + 24, data0 + 24 + msize - 1)
    blob0 = data0 + 24 + msize + msig
    top = fields(man)
    block_size = top[3][0]
    parts = {}
    for p in top[13]:
        pf = fields(p)
        name = pf[1][0].decode()
        size = fields(pf[7][0])[1][0]
        ops = []
        for opb in pf.get(8, []):
            f = fields(opb)
            ops.append({
                "type": f[1][0],
                "off": f.get(2, [0])[0],
                "len": f.get(3, [0])[0],
                "dst": [(fields(e)[1][0], fields(e)[2][0]) for e in f.get(6, [])],
            })
        parts[name] = {"size": size, "ops": ops}
    return data0, blob0, block_size, parts


class Reader:
    def __init__(self, it):
        self.it = it
        self.buf = bytearray()
        self.pos = 0

    def _fill(self, n):
        while len(self.buf) < n:
            try:
                self.buf.extend(next(self.it))
            except StopIteration:
                raise SystemExit("stream ended early (%d bytes buffered, need %d)"
                                 % (len(self.buf), n))

    def read(self, n):
        self._fill(n)
        out = bytes(self.buf[:n])
        del self.buf[:n]
        self.pos += n
        return out

    def skip(self, n):
        while n > 0:
            take = min(n, len(self.buf))
            if take:
                del self.buf[:take]
                self.pos += take
                n -= take
            else:
                try:
                    chunk = next(self.it)
                except StopIteration:
                    raise SystemExit("stream ended early while skipping")
                self.buf.extend(chunk)


def decompress(op, data):
    t = op["type"]
    if t == 0:
        return data
    if t == 1:
        return bz2.decompress(data)
    if t == 8:
        p = subprocess.run(["zstd", "-d", "-c"], input=data,
                           stdout=subprocess.PIPE, check=True)
        return p.stdout
    raise SystemExit("unsupported operation type %d" % t)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: http_extract.py <partition> <out.img>")
    name, outp = sys.argv[1], sys.argv[2]
    src = OtaSource()
    data0, blob0, bs, parts = get_manifest(src)
    if name not in parts:
        raise SystemExit("unknown partition: %s" % name)
    info = parts[name]
    ops = [o for o in info["ops"] if o["type"] != 6]
    nz = [o for o in ops if o["len"] > 0]
    if not nz:
        raise SystemExit("partition %s has no data operations" % name)
    offs = [o["off"] for o in nz]
    if offs != sorted(offs):
        raise SystemExit("data offsets of %s are not sorted" % name)
    base = offs[0]
    start = blob0 + base
    end = blob0 + max(o["off"] + o["len"] for o in nz) - 1
    tmp = outp + ".part"
    try:
        with open(tmp, "wb") as out:
            out.truncate(info["size"])
            rd = Reader(src.stream(start, end))
            rd.pos = base
            for op in ops:
                if op["len"] == 0:
                    continue
                if rd.pos != op["off"]:
                    if rd.pos > op["off"]:
                        raise SystemExit("overlapping data at %d > %d"
                                         % (rd.pos, op["off"]))
                    rd.skip(op["off"] - rd.pos)
                raw = rd.read(op["len"])
                if op["type"] == 6:
                    continue
                data = decompress(op, raw)
                o = 0
                for blk, num in op["dst"]:
                    n = bs * num
                    chunk = data[o:o + n]
                    if len(chunk) != n:
                        raise SystemExit("short data for op type %d at block %d"
                                         % (op["type"], blk))
                    out.seek(blk * bs)
                    out.write(chunk)
                    o += n
                if o != len(data):
                    raise SystemExit("extra data in op type %d: %d != %d"
                                     % (op["type"], o, len(data)))
        os.replace(tmp, outp)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    h = hashlib.sha256()
    with open(outp, "rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    print("%s size=%d blob=%d..%d sha256=%s"
          % (name, info["size"], offs[0], max(o["off"] + o["len"] for o in nz),
             h.hexdigest()))


if __name__ == "__main__":
    main()
