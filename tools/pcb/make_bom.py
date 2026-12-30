#!/usr/bin/env python3
"""Build BOM CSVs from an ungrouped kicad-cli BOM export (see load_parts).

Usage:
    make_bom.py <parts.csv> notes  <out.csv>   grouped BOM with live JLC stock
    make_bom.py <parts.csv> jlc    <out.csv> [--exclude REF,REF...]
                                                 JLC upload format:
                                                 Comment,Designator,Footprint,LCSC Part #

DNP parts, parts excluded from the BOM and refs starting with '#' are skipped.
"""
import csv
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))


def natural(ref):
    m = re.match(r'([A-Za-z]+)(\d+)', ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def load_parts(path):
    """Read an ungrouped kicad-cli BOM export:
    kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,MPN,Description,${DNP}'
              --group-by '' --exclude-dnp -o parts.csv <sch>
    kicad-cli already drops symbols marked 'exclude from BOM'."""
    parts = []
    with open(path, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            ref = row['Reference']
            if ref.startswith('#'):
                continue
            parts.append({
                'ref': ref,
                'value': row['Value'],
                'footprint': row['Footprint'],
                'lcsc': row.get('LCSC', ''),
                'mpn': row.get('MPN', ''),
                'desc': row.get('Description', ''),
                'dnp': bool(row.get('${DNP}', '').strip() or row.get('DNP', '').strip()),
            })
    return parts


def group(parts):
    groups = {}
    for p in parts:
        key = (p['value'], p['footprint'], p['lcsc'])
        groups.setdefault(key, []).append(p)
    out = []
    for (value, fp, lcsc), ps in groups.items():
        ps.sort(key=lambda p: natural(p['ref']))
        out.append({'value': value, 'footprint': fp, 'lcsc': lcsc, 'parts': ps})
    out.sort(key=lambda g: natural(g['parts'][0]['ref']))
    return out


def main(argv):
    net, mode, out = argv[1], argv[2], argv[3]
    exclude = set()
    if '--exclude' in argv:
        exclude = set(argv[argv.index('--exclude') + 1].split(','))
    parts = [p for p in load_parts(net) if not p['dnp'] and p['ref'] not in exclude]
    groups = group(parts)
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        if mode == 'jlc':
            w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
            for g in groups:
                w.writerow([g['value'], ','.join(p['ref'] for p in g['parts']),
                            g['footprint'].split(':', 1)[-1], g['lcsc']])
        elif mode == 'notes':
            import jlc_lookup
            today = datetime.date.today().isoformat()
            w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN', 'Qty',
                        'JLC type', f'Stock {today}', 'Notes'])
            for g in groups:
                kind, stock = '', ''
                if g['lcsc']:
                    hit = [x for x in jlc_lookup.search(g['lcsc'], 5)
                           if x['componentCode'] == g['lcsc']]
                    if hit:
                        kind, stock = jlc_lookup.kind(hit[0]), hit[0].get('stockCount', 0)
                    else:
                        kind, stock = 'NOT FOUND', 0
                notes = '; '.join(dict.fromkeys(p['desc'] for p in g['parts'] if p['desc']))
                w.writerow([g['value'], ','.join(p['ref'] for p in g['parts']),
                            g['footprint'].split(':', 1)[-1], g['lcsc'], g['parts'][0]['mpn'],
                            len(g['parts']), kind, stock, notes])
        else:
            sys.exit('mode must be notes or jlc')
    print(f'{out}: {len(groups)} lines, {len(parts)} parts')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
