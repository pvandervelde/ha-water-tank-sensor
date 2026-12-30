#!/usr/bin/env python3
"""Set symbol fields (e.g. LCSC, MPN) on placed symbols in a KiCad schematic.

Usage:
    set_fields.py <schematic.kicad_sch> <fields.csv> [--force]

fields.csv has a header row. Column 'Designator' holds one or more refs
separated by commas; every other column is a field name. Empty cells are left
alone. Existing non-empty values are only overwritten when they are equal to
the new value or when --force is given; otherwise the script stops, so a part
that already has an LCSC number is never swapped silently.

Works with any formatting (single-line generated files or KiCad-saved files).
New fields are added hidden, at the symbol origin; KiCad reformats them on save.
"""
import csv
import re
import sys


def esc(v):
    return v.replace('\\', '\\\\').replace('"', '\\"')


def placed_symbols(text):
    """Yield (start, end) of every placed symbol: a '(symbol' directly inside
    the root '(kicad_sch' that has a lib_id (lib_symbols entries sit deeper)."""
    depth = 0
    instr = esc_ = False
    start = None
    for i, c in enumerate(text):
        if instr:
            if esc_:
                esc_ = False
            elif c == '\\':
                esc_ = True
            elif c == '"':
                instr = False
            continue
        if c == '"':
            instr = True
        elif c == '(':
            if depth == 1 and text.startswith('(symbol', i) and re.match(r'\(symbol\s*\(lib_id', text[i:i + 40]):
                start = i
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 1 and start is not None:
                yield start, i + 1
                start = None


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
    text = open(sch, encoding='utf-8').read()
    done = set()
    changes = 0
    out = []
    pos = 0
    for start, end in placed_symbols(text):
        block = text[start:end]
        m = re.search(r'\(property "Reference" "([^"]+)"', block)
        if not m or m.group(1) not in wanted:
            continue
        ref = m.group(1)
        at = re.search(r'\(at ([-\d.]+) ([-\d.]+)', block)
        x, y = at.group(1), at.group(2)
        for name, value in wanted[ref].items():
            pm = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % re.escape(name), block)
            if pm:
                old = pm.group(1)
                if old == esc(value):
                    continue
                if old and not force:
                    sys.exit(f'{ref}: {name} is already "{old}", refusing to change to "{value}" (use --force)')
                block = block[:pm.start(1)] + esc(value) + block[pm.end(1):]
            else:
                prop = (f'(property "{name}" "{esc(value)}" (at {x} {y} 0) '
                        f'(effects (font (size 1.27 1.27)) (hide yes))) ')
                ins = re.search(r'\(pin ', block).start()
                block = block[:ins] + prop + block[ins:]
            changes += 1
        out.append(text[pos:start])
        out.append(block)
        pos = end
        done.add(ref)
    out.append(text[pos:])
    missing = sorted(set(wanted) - done)
    if missing:
        sys.exit('not found in schematic: ' + ', '.join(missing))
    open(sch, 'w', encoding='utf-8').write(''.join(out))
    print(f'{changes} field(s) set on {len(done)} symbol(s)')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
