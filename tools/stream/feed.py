#!/usr/bin/env python3
"""Streaming reader for the OnePlus 15 EU full OTA (ColorOS 17, Android 17).

The OTA zip is never written as one file. It is read as a virtual file split
into parts (default: /tmp/ota_parts/part_0 .. part_3, fetched with HTTP Range)
or as a single local file. The tool reads the ZIP central directory, decodes
the update_engine payload manifest (protobuf decoded by hand, no protobuf
module), and rebuilds any prefix of a partition for inspection.

Usage:
  OTA_PARTS=file1,file2,... python3 tools/stream/feed.py super
  OTA_PARTS=... python3 tools/stream/feed.py prefix system 134217728 out.bin

`super` prints EROFS superblock fields for every partition that starts with one.
`prefix` rebuilds the first N bytes of a partition from its payload operations
(REPLACE, REPLACE_BZ, ZERO, REPLACE_ZSTD). Uses zstd for REPLACE_ZSTD.

Measurement helper for camzzz67/coloros17-s20. GPL-3.0-or-later.
"""
import bz2, io, os, struct, subprocess, sys

DEFAULT_PARTS = ['/tmp/ota_parts/part_%d' % i for i in range(4)]

def get_parts():
    env = os.environ.get('OTA_PARTS')
    if env:
        return [p for p in env.split(',') if p]
    if os.path.exists(DEFAULT_PARTS[0]):
        return DEFAULT_PARTS
    if os.path.exists('/tmp/ota.zip'):
        return ['/tmp/ota.zip']
    raise SystemExit('set OTA_PARTS to a comma-separated list of parts, or /tmp/ota.zip')

class PartFile(io.RawIOBase):
    """Read-only seekable file made of ordered parts."""
    def __init__(s, parts):
        s.parts = parts
        s.sizes = [os.path.getsize(p) for p in parts]
        s.offs = [0]
        for z in s.sizes:
            s.offs.append(s.offs[-1] + z)
        s.size = s.offs[-1]
        s.pos = 0
    def readable(s): return True
    def seekable(s): return True
    def seek(s, off, whence=0):
        p = off if whence == 0 else (s.pos + off if whence == 1 else s.size + off)
        s.pos = max(0, min(p, s.size)); return s.pos
    def tell(s): return s.pos
    def readinto(s, b):
        n = len(b); p = s.pos
        if p >= s.size: return 0
        n = min(n, s.size - p); done = 0
        while done < n:
            idx = next(i for i in range(len(s.offs) - 1) if s.offs[i] <= p < s.offs[i + 1])
            take = min(n - done, s.offs[idx + 1] - p)
            with open(s.parts[idx], 'rb') as f:
                f.seek(p - s.offs[idx]); d = f.read(take)
            if not d: break
            b[done:done + len(d)] = d; done += len(d); p += len(d)
        s.pos = p; return done
    def read(s, n=-1):
        if n < 0: n = s.size - s.pos
        buf = bytearray(n); got = s.readinto(buf); return bytes(buf[:got])

def varint(b, o):
    v = 0; s = 0
    while True:
        x = b[o]; o += 1; v |= (x & 0x7f) << s
        if not x & 0x80: return v, o
        s += 7

def fields(b):
    o = 0; out = {}
    while o < len(b):
        k, o = varint(b, o); n, w = k >> 3, k & 7
        if w == 0: v, o = varint(b, o)
        elif w == 1: v = int.from_bytes(b[o:o + 8], 'big'); o += 8
        elif w == 2:
            l, o = varint(b, o); v = b[o:o + l]; o += l
        elif w == 5: v = int.from_bytes(b[o:o + 4], 'big'); o += 4
        else: raise ValueError('wire %d' % w)
        out.setdefault(n, []).append(v)
    return out

class Payload:
    def __init__(self, path=None):
        self.f = PartFile(path or get_parts())
        self.f.seek(0); h = self.f.read(30)
        if h[:4] != b'PK\x03\x04':
            raise SystemExit('not a ZIP local header at offset 0')
        fnl, exl = struct.unpack('<HH', h[26:30])
        self.data0 = 30 + fnl + exl  # payload.bin data offset in the zip
        self.f.seek(self.data0)
        hdr = self.f.read(24)
        assert hdr[:4] == b'CrAU', 'not an update_engine payload'
        ver, msize, msig = struct.unpack('>QQI', hdr[4:24])
        man = self.f.read(msize)
        self.blob0 = self.data0 + 24 + msize + msig
        top = fields(man)
        self.block_size = top[3][0]
        self.parts = {}
        self.order = []
        for p in top[13]:
            pf = fields(p); name = pf[1][0].decode()
            npi = fields(pf[7][0]); size = npi[1][0]
            ops = []
            for opb in pf.get(8, []):
                f = fields(opb)
                ops.append({'type': f[1][0], 'off': f.get(2, [0])[0], 'len': f.get(3, [0])[0],
                            'dst': [(fields(e)[1][0], fields(e)[2][0]) for e in f.get(6, [])]})
            self.parts[name] = {'size': size, 'ops': ops}
            self.order.append(name)
    def blob(self, op):
        self.f.seek(self.blob0 + op['off'])
        return self.f.read(op['len'])
    def decompress(self, op):
        t = op['type']; d = self.blob(op)
        if t == 0: return d
        if t == 6: return b'\0' * (self.block_size * sum(n for _, n in op['dst']))
        if t == 1: return bz2.decompress(d)
        if t == 8:
            p = subprocess.run(['zstd', '-d', '-c'], input=d, stdout=subprocess.PIPE, check=True)
            return p.stdout
        raise ValueError('unsupported operation type %d' % t)
    def prefix(self, name, nbytes):
        """Rebuild the first nbytes of a partition; return the bytes produced."""
        info = self.parts[name]
        bs = self.block_size
        want = (nbytes + bs - 1) // bs
        out = bytearray(nbytes)
        covered = 0
        for op in info['ops']:
            data = None
            for start, num in op['dst']:
                if start >= want: continue
                if data is None: data = self.decompress(op)
                o = 0
                for s2, n2 in op['dst']:
                    if s2 == start and n2 == num: break
                    o += bs * n2
                take_blocks = min(num, want - start)
                b0 = start * bs; b1 = min(nbytes, b0 + take_blocks * bs)
                out[b0:b1] = data[o:o + (b1 - b0)]
                covered = max(covered, b1)
            if covered >= nbytes: break
        return bytes(out[:covered])

if __name__ == '__main__':
    pl = Payload()
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'prefix':
        name, nbytes, outp = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        d = pl.prefix(name, nbytes)
        with open(outp, 'wb') as f: f.write(d)
        print(name, len(d))
    elif cmd == 'super':
        for name in pl.order:
            info = pl.parts[name]
            if info['size'] < 1024 + 96: continue
            try:
                d = pl.prefix(name, 4096)
            except Exception as e:
                print(name, 'ERR', e); continue
            if len(d) >= 2048 and struct.unpack_from('<I', d, 1024)[0] == 0xE0F5E1E2:
                sb = d[1024:2048]
                magic, csum, compat = struct.unpack_from('<III', sb, 0)
                blkszbits = sb[12]
                root_nid = struct.unpack_from('<H', sb, 14)[0]
                inos, btime = struct.unpack_from('<QQ', sb, 16)
                blocks, meta_blk, xattr_blk = struct.unpack_from('<III', sb, 36)
                vol = sb[64:80].rstrip(b'\0').decode('utf-8', 'replace')
                incompat, = struct.unpack_from('<I', sb, 80)
                compr_algs, = struct.unpack_from('<H', sb, 84)
                print(f"{name:16s} EROFS compat=0x{compat:x} incompat=0x{incompat:x} blkszbits={blkszbits} block={1<<blkszbits} root_nid={root_nid} inos={inos} blocks={blocks} btime={btime} compr=0x{compr_algs:x}")
            else:
                print(f"{name:16s} not-erofs size={info['size']}")
    else:
        print('usage: feed.py super | feed.py prefix <partition> <bytes> <out-file>')
