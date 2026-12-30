#!/usr/bin/env python3
"""Save the pad positions of the JLC/LCSC library footprint of every part in a BOM.
make_cpl.py compares them with the KiCad footprints to work out part rotations.
Runs on the host; needs network access. Only part numbers are sent.

Usage: jlc_footprints.py <BOM-JLCPCB.csv> <out.json> [--from DIR]

The result is committed, so this is only needed when a part changes. Parts already in
<out.json> are not fetched again. EasyEDA refuses (HTTP 403) after many requests in a row;
wait before trying again. --from reads saved responses (<code>.json) instead of the network.
"""
import csv
import json
import os
import sys
import urllib.error
import urllib.request

URL = 'https://easyeda.com/api/products/{}/components?version=6.5.22'
UNIT = 0.254  # EasyEDA units are 10 mil


def download(code):
    req = urllib.request.Request(URL.format(code), headers={'User-Agent': 'Mozilla/5.0 (pcb-tools)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def simplify(response):
    result = response.get('result')
    if not result:
        return None
    package = result['packageDetail']
    head = package['dataStr']['head']
    pads = []
    for shape in package['dataStr']['shape']:
        f = shape.split('~')
        if f[0] == 'PAD':  # y is flipped: up is positive, as in a placement file
            pads.append([f[8], round((float(f[2]) - float(head['x'])) * UNIT, 3),
                         round((float(head['y']) - float(f[3])) * UNIT, 3)])
    return {'package': package['title'], 'pads': pads}


def main(argv):
    with open(argv[1], newline='', encoding='utf-8') as f:
        codes = sorted({row['LCSC Part #'] for row in csv.DictReader(f)})
    folder = argv[argv.index('--from') + 1] if '--from' in argv else None
    known = json.load(open(argv[2], encoding='utf-8')) if os.path.exists(argv[2]) else {}
    out = {}
    for code in codes:
        if known.get(code):
            out[code] = known[code]
            continue
        try:
            out[code] = simplify(json.load(open(os.path.join(folder, f'{code}.json'), encoding='utf-8'))
                                 if folder else download(code))
        except urllib.error.HTTPError as e:
            sys.exit(f'{code}: EasyEDA answered {e.code} {e.reason}; nothing written')
        if out[code] is None:
            print(f'{code}: no library footprint')
    with open(argv[2], 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in out.items()) + '\n}\n')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
