#!/usr/bin/env python3
"""Set symbol fields (e.g. LCSC, MPN) on placed symbols in a KiCad schematic.

Usage:
    set_fields.py <schematic.kicad_sch> <fields.csv> [--force]

fields.csv has a header row. Column 'Designator' holds one or more refs
separated by commas; every other column is a field name. Empty cells are left
alone. Existing non-empty values are only overwritten when they are equal to
the new value or when --force is given; otherwise the script stops, so a part
that already has an LCSC number is never swapped silently.

Works on schematics where each placed symbol is written on a single line (as
the generated v2 schematic is). Fields are added hidden, at the symbol origin.
"""
import csv
import re
import sys


def esc(v):
    return v.replace('\\', '\\\\').replace('"', '\\"')


def main(argv):
    sch, table = argv[1], argv[2]
    force = '--force' in argv
    wanted = {}
    with open(table, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            refs = [r.strip() for r in row.pop('Designator').split(',') if r.strip()]
            fields = {k: v.strip() for k, v in row.items() if k and v and v.strip()}
            for r in refs:
                wanted[r] = fields
    lines = open(sch, encoding='utf-8').read().split('\n')
    done = set()
    changes = 0
    for i, line in enumerate(lines):
        if not line.startswith('(symbol (lib_id'):
            continue
        m = re.search(r'\(property "Reference" "([^"]+)"', line)
        if not m or m.group(1) not in wanted:
            continue
        ref = m.group(1)
        at = re.match(r'\(symbol \(lib_id "[^"]+"\) \(at ([-\d.]+) ([-\d.]+)', line)
        x, y = at.group(1), at.group(2)
        for name, value in wanted[ref].items():
            pm = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % re.escape(name), line)
            if pm:
                old = pm.group(1)
                if old == esc(value):
                    continue
                if old and not force:
                    sys.exit(f'{ref}: {name} is already "{old}", refusing to change to "{value}" (use --force)')
                line = line[:pm.start(1)] + esc(value) + line[pm.end(1):]
            else:
                prop = (f'(property "{name}" "{esc(value)}" (at {x} {y} 0) '
                        f'(effects (font (size 1.27 1.27)) hide)) ')
                pos = line.index('(pin ')
                line = line[:pos] + prop + line[pos:]
            changes += 1
        lines[i] = line
        done.add(ref)
    missing = sorted(set(wanted) - done)
    if missing:
        sys.exit('not found in schematic: ' + ', '.join(missing))
    open(sch, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'{changes} field(s) set on {len(done)} symbol(s)')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
