#!/usr/bin/env python3
"""List selected directories of the OnePlus 15 EU OTA EROFS partitions.

Checks GMS applications, VINTF manifests, HAL services and camera libraries
with sparse prefix images (160 MiB by default). Output:
work/measure/gms_vintf_lists.txt.

Usage: python3 tools/stream/gms_vintf.py
Requires erofs-utils 1.9.4 and libdeflate.so.0 (see README.md).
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

def run(args):
    p = subprocess.run([EROFSPATH] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV)
    return p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')

def names_only(so):
    keep = []; ok = False
    for ln in so.splitlines():
        if ln.strip().startswith('NID TYPE'):
            ok = True; continue
        if ok and ln.strip():
            parts = ln.split()
            if len(parts) >= 3 and parts[1].isdigit():
                keep.append(parts[2])
    return keep

TARGETS = {
    'product': ['/app', '/priv-app', '/etc/permissions', '/etc/vintf', '/lib64', '/lib'],
    'system_ext': ['/app', '/priv-app', '/etc/permissions', '/etc/vintf', '/lib64'],
    'system': ['/system/app', '/system/priv-app', '/system/etc/permissions', '/system/etc/vintf'],
    'vendor': ['/etc/vintf', '/bin/hw', '/lib64/hw', '/lib64'],
    'odm': ['/etc/vintf', '/bin/hw', '/lib64/hw', '/etc/permissions', '/priv-app', '/app'],
    'my_product': ['/app', '/priv-app', '/etc/permissions', '/del-app-pre'],
    'my_stock': ['/app', '/priv-app', '/del-app'],
}

def main(mb=160):
    pl = Payload()
    lines = []
    for name, dirs in TARGETS.items():
        size = pl.parts[name]['size']
        pref = min(size, mb * 1024 * 1024)
        tmp = os.path.join(ROOT, 'work', '_tmp2.img')
        d = pl.prefix(name, pref)
        with open(tmp, 'wb') as f:
            f.write(d)
        if len(d) < size:
            with open(tmp, 'r+b') as f:
                f.truncate(size)
        for path in dirs:
            so, se = run(['--ls', '--path=' + path, tmp])
            lines.append('\n### %s %s\n' % (name, path))
            lines.append(' '.join(names_only(so)[:4000]) + '\n')
        os.remove(tmp)
        print('done', name, flush=True)
    open(os.path.join(OUT, 'gms_vintf_lists.txt'), 'w').write(''.join(lines))

if __name__ == '__main__':
    main()
