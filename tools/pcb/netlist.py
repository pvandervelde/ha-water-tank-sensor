#!/usr/bin/env python3
"""Parse a KiCad S-expression netlist (kicad-cli sch export netlist) and
print or diff its connectivity.

Usage:
    netlist.py show  <file.net>          list components and nets
    netlist.py diff  <a.net> <b.net>     compare connectivity (ignores net names
                                         of unnamed nets and ordering)
    netlist.py json  <file.net>          dump {nets, comps} as JSON
"""
import json
import sys


def parse_sexpr(text):
    tokens = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in '()':
            tokens.append(c)
            i += 1
        elif c.isspace():
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == '\\':
                    j += 1
                buf.append(text[j])
                j += 1
            tokens.append(('s', ''.join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()':
                j += 1
            tokens.append(('a', text[i:j]))
            i = j
    stack = [[]]
    for t in tokens:
        if t == '(':
            stack.append([])
        elif t == ')':
            e = stack.pop()
            stack[-1].append(e)
        else:
            stack[-1].append(t[1])
    return stack[0][0]


def find(node, key):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def first(node, key, default=None):
    r = find(node, key)
    return r[0] if r else default


def load(path):
    root = parse_sexpr(open(path, encoding='utf-8').read())
    comps = {}
    for comp in find(first(root, 'components'), 'comp'):
        ref = first(comp, 'ref')[1]
        val = first(comp, 'value')
        fp = first(comp, 'footprint')
        fields = {}
        f = first(comp, 'fields')
        if f:
            for fld in find(f, 'field'):
                name = first(fld, 'name')[1]
                fields[name] = fld[2] if len(fld) > 2 and isinstance(fld[2], str) else ''
        comps[ref] = {
            'value': val[1] if val and len(val) > 1 else '',
            'footprint': fp[1] if fp and len(fp) > 1 else '',
            'fields': fields,
        }
    nets = {}
    for net in find(first(root, 'nets'), 'net'):
        name = first(net, 'name')[1]
        nodes = []
        for nd in find(net, 'node'):
            nodes.append((first(nd, 'ref')[1], first(nd, 'pin')[1]))
        nets[name] = sorted(nodes)
    return comps, nets


def canonical(nets):
    """Connectivity as a set of frozensets of (ref, pin); net names ignored."""
    return {frozenset(nodes) for nodes in nets.values()}


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == 'show':
        comps, nets = load(argv[2])
        real = [r for r in comps if not r.startswith('#')]
        print(f'components: {len(real)}  nets: {len(nets)}')
        for name, nodes in sorted(nets.items()):
            print(f'{name:28s} {len(nodes):2d}  ' + ' '.join(f'{r}.{p}' for r, p in nodes))
        return 0
    if cmd == 'json':
        comps, nets = load(argv[2])
        json.dump({'comps': comps, 'nets': nets}, sys.stdout, indent=1)
        return 0
    if cmd == 'diff':
        ca, na = load(argv[2])
        cb, nb = load(argv[3])
        rc = 0
        ra = {r for r in ca if not r.startswith('#')}
        rb = {r for r in cb if not r.startswith('#')}
        for r in sorted(ra - rb):
            print(f'- component {r}')
            rc = 1
        for r in sorted(rb - ra):
            print(f'+ component {r}')
            rc = 1
        sa, sb = canonical(na), canonical(nb)
        name_a = {frozenset(v): k for k, v in na.items()}
        name_b = {frozenset(v): k for k, v in nb.items()}
        for s in sorted(sa - sb, key=sorted):
            print(f'- net {name_a[s]}: ' + ' '.join(f'{r}.{p}' for r, p in sorted(s)))
            rc = 1
        for s in sorted(sb - sa, key=sorted):
            print(f'+ net {name_b[s]}: ' + ' '.join(f'{r}.{p}' for r, p in sorted(s)))
            rc = 1
        renamed = [(name_a[s], name_b[s]) for s in sa & sb if name_a[s] != name_b[s]]
        for a, b in sorted(renamed):
            print(f'~ net renamed {a} -> {b}')
        if rc == 0:
            print(f'connectivity identical: {len(ra)} components, {len(sa)} nets')
        return rc
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
