#!/usr/bin/env python3
"""Write the JLCPCB placement file (CPL), with rotations and centres converted from
KiCad's footprints to JLC's. Run inside the toolchain container.

Usage: make_cpl.py <board.kicad_pcb> <bom.csv> <jlc-footprints.json> <out.csv> [--report FILE]

JLC's library footprints often have a different zero angle and origin from KiCad's. For
each part this finds the turn (0/90/180/270) and shift that lay JLC's pads over KiCad's
pads of the same number. Every designator in the BOM must be on the board.
"""
import csv
import json
import math
import sys

import pcbnew


def rot(p, deg):
    a = math.radians(deg)
    return p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)


def unique(pads):
    """Pads whose number occurs once, as {number: (x, y)}."""
    seen = {}
    for n, x, y in pads:
        seen.setdefault(n, []).append((x, y))
    return {n: v[0] for n, v in seen.items() if len(v) == 1 and n}


def fit(kicad, jlc):
    """(turn, shift, worst pad error in mm, how it was matched) from JLC's pads to KiCad's."""
    k, j = unique(kicad), unique(jlc)
    common = sorted(set(k) & set(j))
    if len(common) >= 2:
        how, pairs = f'{len(common)} pad numbers', lambda t: [(k[n], rot(j[n], t)) for n in common]
    else:  # numbering differs (push buttons): match each pad to the nearest one
        how = 'pad positions'

        def pairs(t):
            js = [rot(p[1:], t) for p in jlc]
            return [(q[1:], min(js, key=lambda r: math.dist(r, q[1:]))) for q in kicad]
    best = None
    for turn in (0, 90, 180, 270):
        ps = pairs(turn)
        shift = tuple(sum(a[i] - b[i] for a, b in ps) / len(ps) for i in (0, 1))
        err = max(math.dist(a, (b[0] + shift[0], b[1] + shift[1])) for a, b in ps)
        if best is None or err < best[2] - 0.01:
            best = (turn, shift, err, how)
    return best


def main(argv):
    board = pcbnew.LoadBoard(argv[1])
    origin = board.GetDesignSettings().GetAuxOrigin()
    library = json.load(open(argv[3], encoding='utf-8'))
    with open(argv[2], newline='', encoding='utf-8') as f:
        bom = [(ref, row['LCSC Part #']) for row in csv.DictReader(f) for ref in row['Designator'].split(',')]
    rows, report, bad = [], [], []
    for ref, code in bom:
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            sys.exit(f'{ref} is in the BOM but not on the board')
        angle = fp.GetOrientationDegrees()
        pos = fp.GetPosition() - origin
        x, y = pcbnew.ToMM(pos.x), -pcbnew.ToMM(pos.y)
        pads = []
        for p in fp.Pads():
            q = p.GetPosition() - fp.GetPosition()
            pads.append((p.GetNumber(), *rot((pcbnew.ToMM(q.x), -pcbnew.ToMM(q.y)), -angle)))
        if code not in library:
            sys.exit(f'{ref}: {code} is missing from {argv[3]}; run jlc_footprints.py again')
        if library.get(code):
            turn, shift, err, how = fit(pads, library[code]['pads'])
        else:
            turn, shift, err, how = 0, (0, 0), 0, 'no JLC footprint; unchanged'
        if err > 0.6:
            bad.append(f'{ref} ({err:.2f} mm)')
        dx, dy = rot(shift, angle)
        final = (angle + turn) % 360
        rows.append([ref, f'{x + dx:.3f}mm', f'{y + dy:.3f}mm', 'Top', f'{final:g}'])
        report.append([ref, code, f'{angle % 360:g}', turn, f'{final:g}', f'{shift[0]:.2f}', f'{shift[1]:.2f}', f'{err:.2f}', how])
    with open(argv[4], 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        w.writerows(rows)
    if '--report' in argv:
        with open(argv[argv.index('--report') + 1], 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['Designator', 'LCSC', 'KiCad angle', 'Added turn', 'CPL angle', 'Shift X', 'Shift Y',
                        'Worst pad mismatch (mm)', 'Matched by'])
            w.writerows(report)
    print(f'{argv[4]}: {len(rows)} parts, {sum(1 for r in report if r[3])} with a corrected rotation')
    unknown = [r[0] for r in report if r[8].startswith('no JLC')]
    if unknown:
        print('no JLC footprint to compare with:', ', '.join(unknown))
    if bad:
        print('pads do not line up, check by hand:', ', '.join(bad))


if __name__ == '__main__':
    sys.exit(main(sys.argv))
