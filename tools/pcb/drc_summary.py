#!/usr/bin/env python3
"""Summarise a kicad-cli DRC JSON report.

Usage: drc_summary.py <drc.json> [--all]   (--all lists every item, not just counts)
"""
import collections
import json
import sys


def main(argv):
    d = json.load(open(argv[1], encoding='utf-8'))
    show = '--all' in argv
    for key in ('violations', 'unconnected_items', 'schematic_parity'):
        items = d.get(key, [])
        by_sev = collections.Counter(x['severity'] for x in items)
        print(f'{key}: {len(items)} {dict(by_sev)}')
        for typ, n in collections.Counter(x['type'] for x in items).most_common():
            print(f'  {typ}: {n}')
            if show or key != 'unconnected_items':
                for x in [x for x in items if x['type'] == typ][:None if show else 6]:
                    print('     ', x['description'], '|', '; '.join(i['description'] for i in x['items']))


if __name__ == '__main__':
    sys.exit(main(sys.argv))
