#!/usr/bin/env python3
"""Move a generated schematic onto KiCad's 1.27 mm connection grid.

Usage: snap_schematic.py <schematic.kicad_sch> [--grid 1.27]

Works on schematics where every top-level item is written on one line (the
format the v2 generator produced, before KiCad reformats the file):

- symbols: the origin is snapped, and the symbol's field positions move with it
  by the same offset, so the labels stay where they were relative to the part.
  Library pin offsets must already be grid multiples (checked).
- wires, junctions, no-connects, labels, text and rectangles: every coordinate
  is snapped.

Because pins sit at origin + (grid multiple), snapping the origin and the wire
end that touched the pin moves both to the same point, so connectivity is kept.
Always confirm with a netlist diff (tools/pcb/netlist.py diff).
"""
import re
import sys

NUM = r'(-?\d+(?:\.\d+)?)'


def fmt(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def main(argv):
    path = argv[1]
    grid = float(argv[argv.index('--grid') + 1]) if '--grid' in argv else 1.27
    snap = lambda v: round(round(float(v) / grid) * grid, 4)  # noqa: E731

    text = open(path, encoding='utf-8').read()
    lines = text.split('\n')
    start = next(i for i, l in enumerate(lines) if l.startswith('(lib_symbols'))
    # end of lib_symbols: first top-level item after it
    end = next(i for i in range(start + 1, len(lines))
               if re.match(r'\((symbol \(lib_id|wire|junction|label|global_label|no_connect|text|rectangle)\b', lines[i]))

    libtext = '\n'.join(lines[start:end])
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ' + NUM + ' ' + NUM, libtext):
        for v in m.groups():
            q = float(v) / grid
            if abs(q - round(q)) > 1e-6:
                sys.exit(f'library pin offset {v} is not on the {grid} mm grid; refusing to snap')

    moved = 0
    for i in range(end, len(lines)):
        line = lines[i]
        if line.startswith('(symbol (lib_id'):
            m = re.match(r'(\(symbol \(lib_id "[^"]+"\) \(at )' + NUM + ' ' + NUM, line)
            x, y = float(m.group(2)), float(m.group(3))
            dx, dy = snap(x) - x, snap(y) - y
            if abs(dx) < 1e-9 and abs(dy) < 1e-9:
                continue

            def shift(mm):
                return f'(at {fmt(float(mm.group(1)) + dx)} {fmt(float(mm.group(2)) + dy)}'
            lines[i] = re.sub(r'\(at ' + NUM + ' ' + NUM, shift, line)
            moved += 1
        elif re.match(r'\((wire|junction|label|global_label|no_connect|text|rectangle|bus)\b', line):
            def sn(mm):
                return f'({mm.group(1)} {fmt(snap(mm.group(2)))} {fmt(snap(mm.group(3)))}'
            new = re.sub(r'\((at|xy|start|end) ' + NUM + ' ' + NUM, sn, line)
            if new != line:
                lines[i] = new
                moved += 1
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'snapped {moved} item(s) to a {grid} mm grid')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
