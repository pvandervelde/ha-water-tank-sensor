#!/usr/bin/env python3
"""Generate the KiCad footprint for SW3, a Yuen Fung MT-0-202-A101-M200-RS
miniature DPDT toggle switch (LCSC/JLC C1788494), board-mounted with its
solder tabs through the PCB and the lever pointing away from the board.

Source: Yuen Fung drawing SP-D-007 "MT-0-202-A101-M200-RS", 2023-04-24
(LCSC datasheet for C1788494), cross-checked against the EasyEDA footprint
that LCSC publishes for the same part.

    body (front view)           12.7 (B) x 13.1 (A) mm
    tab rows (along 13.1 side)  4.70 mm pitch (drawing dim F: 4.7 / 4.7)
    pole columns (along 12.7)   4.86 mm pitch (drawing, bottom side view)
    tab cross-section           2.00 x 0.80 mm, 4.0 mm long (dims H, G)
    bushing                     M6 x 0.75, panel hole 6.0 mm + 2.4 mm key

Bottom view in the drawing: left column 6-5-4, right column 3-2-1 (top to
bottom). Seen from the PCB top side this mirrors to: left column 3-2-1,
right column 6-5-4, which matches LCSC's EasyEDA footprint.

Pin functions (project convention): common A = 2, throws A = 1/3;
common B = 5, throws B = 4/6.

Hole: 2.5 mm round finished hole (tab diagonal is 2.15 mm), 3.5 mm pad,
same as LCSC's footprint. Avoids milled slots, which JLC charges extra for.

Usage: make_sw3_footprint.py <output.kicad_mod>
"""
import sys
import uuid

NAME = 'MT-0-202_DPDT_PC_pin'
ROW = 4.70           # pitch between tab rows (y)
COL = 4.86           # pitch between pole columns (x)
DRILL = 2.5
PAD = 3.5
BODY_X = 12.7
BODY_Y = 13.1


def u():
    return f'(uuid "{uuid.uuid4()}")'


def line(x1, y1, x2, y2, layer, w):
    return (f'  (fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}") {u()})')


def rect(x1, y1, x2, y2, layer, w):
    return (f'  (fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}") {u()})')


def text(kind, value, x, y, layer, hide=False, size=1.0):
    h = ' (hide yes)' if hide else ''
    return (f'  (fp_text {kind} "{value}" (at {x:.3f} {y:.3f} 0) (layer "{layer}"){h} {u()}\n'
            f'    (effects (font (size {size} {size}) (thickness {size * 0.15:.3f}))))')


def prop(name, value, x, y, layer, hide=False):
    h = '\n    (hide yes)' if hide else ''
    return (f'  (property "{name}" "{value}" (at {x:.3f} {y:.3f} 0) (layer "{layer}"){h} {u()}\n'
            f'    (effects (font (size 1 1) (thickness 0.15))))')


def main(out):
    hx, hy = BODY_X / 2, BODY_Y / 2
    # pin -> (x, y) in top view; y grows downwards in KiCad
    pins = {
        '3': (-COL / 2, -ROW), '2': (-COL / 2, 0.0), '1': (-COL / 2, ROW),
        '6': (COL / 2, -ROW), '5': (COL / 2, 0.0), '4': (COL / 2, ROW),
    }
    L = []
    L.append(f'(footprint "{NAME}"')
    L.append('  (version 20241229)')
    L.append('  (generator "tank_v2_make_sw3_footprint")')
    L.append('  (layer "F.Cu")')
    L.append('  (descr "Yuen Fung MT-0-202-A101-M200-RS miniature DPDT toggle (LCSC C1788494), '
             'PCB mount, 4.70 x 4.86 mm tab grid, 2.5 mm holes. Drawing SP-D-007 2023-04-24")')
    L.append('  (tags "toggle switch DPDT MTS-202 Yuen Fung")')
    L.append(prop('Reference', 'REF**', 0, -hy - 2.4, 'F.SilkS'))
    L.append(prop('Value', NAME, 0, hy + 2.4, 'F.Fab'))
    L.append(prop('Datasheet', 'https://www.lcsc.com/product-detail/C1788494.html', 0, 0, 'F.Fab', True))
    L.append(prop('Description', 'MT-0-202 DPDT toggle, PCB mount', 0, 0, 'F.Fab', True))
    L.append('  (attr through_hole)')
    # fabrication outline: body plus keyway mark on the 3/6 end
    L.append(rect(-hx, -hy, hx, hy, 'F.Fab', 0.1))
    L.append(text('user', '${REFERENCE}', 0, 0, 'F.Fab', size=0.8))
    # silkscreen outline, offset 0.12 mm outside the body, gaps around pads
    s = 0.12
    L.append(rect(-hx - s, -hy - s, hx + s, hy + s, 'F.SilkS', 0.12))
    # pin-1 marker
    p1x, p1y = pins['1']
    L.append(line(-hx - s - 0.6, p1y, -hx - s - 0.1, p1y, 'F.SilkS', 0.2))
    # ON / OFF hint: lever toward the 3/6 end makes 2-1 and 5-4 (verify with a meter)
    L.append(text('user', 'ON', 0, -hy - 0.9, 'F.SilkS', size=0.8))
    L.append(text('user', 'OFF', 0, hy + 0.9, 'F.SilkS', size=0.8))
    # courtyard
    c = 0.25
    L.append(rect(-hx - c, -hy - c, hx + c, hy + c, 'F.CrtYd', 0.05))
    for num, (x, y) in sorted(pins.items()):
        shape = 'rect' if num == '1' else 'circle'
        L.append(f'  (pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {PAD} {PAD}) '
                 f'(drill {DRILL}) (layers "*.Cu" "*.Mask") (remove_unused_layers no) {u()})')
    L.append(')')
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
