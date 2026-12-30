#!/usr/bin/env python3
"""Look up parts in the JLCPCB assembly library.

Usage:
    jlc_lookup.py "<keyword>" [--basic] [-n N]    search (e.g. "100nF 0603 50V X7R")
    jlc_lookup.py C25804 C14663 ...               look up exact LCSC numbers

Prints: LCSC code, Basic/Extended/Preferred, stock, package, model, description.
Uses JLC's public parts search endpoint; results reflect stock at query time.
"""
import json
import sys
import urllib.request

URL = 'https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList'
TYPES = {'base': 'Basic', 'expand': 'Extended'}


def search(keyword, page_size=25):
    body = json.dumps({'keyword': keyword, 'currentPage': 1, 'pageSize': page_size}).encode()
    req = urllib.request.Request(URL, data=body, headers={
        'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0 (pcb-tools)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return (data.get('data') or {}).get('componentPageInfo', {}).get('list') or []


def kind(p):
    t = TYPES.get(p.get('componentLibraryType'), p.get('componentLibraryType'))
    if t == 'Extended' and p.get('preferredComponentFlag'):
        t = 'Preferred'
    return t


def fmt(p):
    return (f"{p['componentCode']:>10s}  {kind(p):9s} {p.get('stockCount', 0):>10d}  "
            f"{(p.get('componentSpecificationEn') or ''):14.14s} "
            f"{(p.get('componentModelEn') or ''):26.26s} {(p.get('describe') or '')[:90]}")


def main(argv):
    args = argv[1:]
    basic = '--basic' in args
    n = 8
    if '-n' in args:
        n = int(args[args.index('-n') + 1])
        del args[args.index('-n'):args.index('-n') + 2]
    args = [a for a in args if a != '--basic']
    if all(a.upper().startswith('C') and a[1:].isdigit() for a in args):
        for code in args:
            hits = [p for p in search(code, 5) if p['componentCode'] == code.upper()]
            print(fmt(hits[0]) if hits else f'{code:>10s}  NOT FOUND')
        return 0
    hits = search(' '.join(args), 50)
    if basic:
        hits = [p for p in hits if kind(p) in ('Basic', 'Preferred')]
    hits.sort(key=lambda p: (kind(p) not in ('Basic', 'Preferred'), -p.get('stockCount', 0)))
    for p in hits[:n]:
        print(fmt(p))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
