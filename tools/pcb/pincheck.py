#!/usr/bin/env python3
"""Check that every footprint assigned in a schematic exists and that the
symbol's pin numbers match the footprint's pad numbers.

Usage:
    pincheck.py <schematic.kicad_sch> <libdir>=<path> [<libdir>=<path> ...]
                [--pins REF[,REF...]]

<libdir>=<path> maps a footprint library nickname to a .pretty directory, e.g.
    Package_TO_SOT_SMD=/usr/share/kicad/footprints/Package_TO_SOT_SMD.pretty
A bare path to a directory full of *.pretty folders is also accepted.

--pins prints the full pin number -> name -> pad table for the given refs.
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from netlist import parse_sexpr, find, first  # noqa: E402


def symbol_pins(libsym):
    """Return {number: name} for a lib_symbols entry (unit 0/1 and all units)."""
    pins = {}

    def walk(node):
        for c in node[1:]:
            if not isinstance(c, list) or not c:
                continue
            if c[0] == 'pin':
                num = first(c, 'number')[1]
                name = first(c, 'name')[1]
                pins[num] = name
            elif c[0] == 'symbol':
                walk(c)
    walk(libsym)
    return pins


def footprint_pads(path):
    root = parse_sexpr(open(path, encoding='utf-8').read())
    pads = defaultdict(list)
    for p in find(root, 'pad'):
        num = p[1]
        ptype = p[2]
        at = first(p, 'at')
        pads[num].append((ptype, float(at[1]), float(at[2])))
    return pads


def main(argv):
    sch = argv[1]
    libs = {}
    show = set()
    args = argv[2:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--pins':
            show = set(args[i + 1].split(','))
            i += 2
            continue
        if '=' in a:
            k, v = a.split('=', 1)
            libs[k] = v
        else:
            for d in os.listdir(a):
                if d.endswith('.pretty'):
                    libs.setdefault(d[:-7], os.path.join(a, d))
        i += 1

    root = parse_sexpr(open(sch, encoding='utf-8').read())
    libsyms = {s[1]: s for s in find(first(root, 'lib_symbols'), 'symbol')}

    rows = []
    for s in find(root, 'symbol'):
        lib_id = first(s, 'lib_id')
        if not lib_id:
            continue
        props = {p[1]: p[2] for p in find(s, 'property')}
        ref = props.get('Reference', '?')
        if ref.startswith('#'):
            continue
        fp = props.get('Footprint', '')
        pins = symbol_pins(libsyms[lib_id[1]])
        status = []
        if ':' not in fp:
            rows.append((ref, fp, 'NO FOOTPRINT', ''))
            continue
        nick, name = fp.split(':', 1)
        if nick not in libs:
            rows.append((ref, fp, f'library {nick} not found', ''))
            continue
        path = os.path.join(libs[nick], name + '.kicad_mod')
        if not os.path.exists(path):
            rows.append((ref, fp, 'footprint MISSING', ''))
            continue
        pads = footprint_pads(path)
        padnums = {k for k in pads if k != ''}
        pinnums = set(pins)
        missing_pad = sorted(pinnums - padnums)
        unused_pad = sorted(padnums - pinnums)
        if missing_pad:
            status.append('pins without pad: ' + ','.join(missing_pad))
        if unused_pad:
            status.append('pads without pin: ' + ','.join(unused_pad))
        rows.append((ref, fp, 'OK' if not missing_pad else 'MISMATCH', '; '.join(status)))
        if ref in show:
            print(f'--- {ref} {fp}')
            for n in sorted(set(pins) | padnums, key=lambda x: (len(x), x)):
                pd = pads.get(n)
                where = ' '.join(f'{t}@({x:+.2f},{y:+.2f})' for t, x, y in pd) if pd else '-'
                print(f'  {n:>4}  {pins.get(n, "-"):14s} {where}')

    rows.sort(key=lambda r: (r[0].rstrip('0123456789'), int(''.join(c for c in r[0] if c.isdigit()) or 0)))
    w = max(len(r[1]) for r in rows)
    for r in rows:
        print(f'{r[0]:5s} {r[1]:{w}s} {r[2]:10s} {r[3]}')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
