#!/usr/bin/env python3
"""Check exported Gerber and drill files against the board they came from.
Usage: check_fab.py <board.kicad_pcb> <gerber dir>"""
import glob
import os
import re
import sys
from collections import Counter

import pcbnew


def drill_hits(path):
    """Counter of drill sizes in an Excellon file; a slot (G85 or routed) counts once."""
    tools, hits, tool = {}, Counter(), None
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if m := re.match(r'T(\d+)C([\d.]+)', line):
            tools[m[1]] = round(float(m[2]), 3)
        elif m := re.fullmatch(r'T(\d+)', line):
            tool = tools.get(m[1])
        elif line.startswith('X') and tool:
            hits[tool] += 1
    return hits


def main(argv):
    board, folder = pcbnew.LoadBoard(argv[1]), argv[2]
    want = {'PTH': Counter(), 'NPTH': Counter()}
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            want['PTH'][round(pcbnew.ToMM(t.GetDrillValue()), 3)] += 1
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSize().x:
                kind = 'NPTH' if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else 'PTH'
                want[kind][round(pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y)), 3)] += 1
    problems = []
    for kind in want:
        got = drill_hits(glob.glob(os.path.join(folder, f'*-{kind}.drl'))[0])
        print(f'{kind} holes: {dict(sorted(got.items()))}')
        if got != want[kind]:
            problems.append(f'{kind} holes differ from the board: {dict(want[kind])}')
    exts = ('gtl', 'gbl', 'gts', 'gbs', 'gtp', 'gbp', 'gto', 'gbo', 'gm1')
    for ext in exts:
        files = glob.glob(os.path.join(folder, f'*.{ext}'))
        if len(files) != 1:
            problems.append(f'expected one .{ext} file, found {len(files)}')
        elif ext in ('gtl', 'gbl', 'gts', 'gbs', 'gtp', 'gto', 'gm1') and 'D0' not in open(files[0]).read():
            problems.append(f'.{ext} is empty')
    if problems:
        sys.exit('\n'.join(problems))
    print(f'{len(exts)} Gerber layers present, holes match the board')


if __name__ == '__main__':
    main(sys.argv)
