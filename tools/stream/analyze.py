#!/usr/bin/env python3
"""Measure EROFS partitions of the OnePlus 15 EU OTA with sparse prefix images.

For each requested partition, rebuild a prefix (default 160 MiB) with
feed.py, extend it to the full partition size as a sparse file, and dump:
  - `dump.erofs --ls --path=/` (root directory)
  - `dump.erofs --cat --path=<build.prop candidates>` when present
Output goes to work/measure/props_<partition>.txt. Temporary images are
removed after each partition.

Usage: python3 tools/stream/analyze.py [--mb N] [partition ...]
Requires erofs-utils 1.9.4 and libdeflate.so.0 in erofs-deps/ (see README.md).
GPL-3.0-or-later.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feed import Payload

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.path.join(ROOT, 'work', 'measure')
os.makedirs(OUT, exist_ok=True)
EROFSPATH = os.environ.get('DUMP_EROFS', '/tmp/erofs/root/usr/bin/dump.erofs')
LIBDIR = os.path.join(ROOT, 'work', 'erofs-deps', 'usr', 'lib', 'x86_64-linux-gnu')
ENV = dict(os.environ, LD_LIBRARY_PATH=os.environ.get('EROFSO_LIB', LIBDIR))

PARTS = ['system', 'system_ext', 'product', 'vendor', 'system_dlkm', 'odm',
         'my_product', 'my_stock', 'my_region', 'my_engineering', 'my_heytap',
         'my_carrier', 'my_bigball', 'my_manifest']
PROPS = ['/build.prop', '/system/build.prop', '/etc/build.prop', '/default.prop',
         '/prop.default', '/system_ext/etc/build.prop', '/product/build.prop',
         '/vendor/build.prop']

def run(args):
    p = subprocess.run([EROFSPATH] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV)
    return p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')

def main(which, prefix_mb=160):
    pl = Payload()
    for name in which:
        size = pl.parts[name]['size']
        pref = min(size, prefix_mb * 1024 * 1024)
        tmp = os.path.join(ROOT, 'work', '_tmp.img')
        d = pl.prefix(name, pref)
        with open(tmp, 'wb') as f:
            f.write(d)
        if len(d) < size:
            with open(tmp, 'r+b') as f:
                f.truncate(size)
        out = []
        so, se = run(['--ls', '--path=/', tmp])
        out.append('### ls /\n' + so)
        for path in PROPS:
            so, se = run(['--cat', '--path=' + path, tmp])
            if so.strip() and 'not found' not in so[:400] and len(so) > 50 and '<E>' not in so[:200]:
                out.append('\n### cat %s\n' % path + so)
        open(os.path.join(OUT, 'props_%s.txt' % name), 'w').write(''.join(out))
        print(name, 'prefix', pref, 'written', flush=True)
        os.remove(tmp)

if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--mb':
        mb = int(args[1]); which = args[2:]
    else:
        mb = 160; which = args or PARTS
    main(which, mb)
