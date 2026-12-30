#!/usr/bin/env python3
"""Draw the enclosure floor plan (bosses, screw posts, board, battery, charger).

Usage: enclosure_plan.py <out.svg>

Coordinates are in mm, origin at the centre of the inside of the box, +x to the
right, +y towards the top end wall (the cable wall is at -y). Dimensions come
from schematics/v2/mechanical/enclosure.md; change them here and there together.
"""
import sys

IN_W, IN_L = 144.0, 223.0          # inside width (x) and length (y)
BOSS_D, BOSS_WALL = 6.0, 8.0       # boss diameter, end wall to boss centre
LONG_BOSS_X = 63.5                 # from the full-size print
LONG_BOSS_Y = (29.75, 55.0, 78.25)  # per half; outer two from the full-size print, middle approximate
SHORT_BOSS_X = (-35.0, 0.0, 35.0)
MID_POST = dict(depth=10.0, width=14.0, fillet=2.0)
CORNER = dict(x=20.0, y=10.0)      # along the short wall, along the long wall
CABLE_HOLES_X = (-40.0, 40.0)      # in the cable wall, 19 mm diameter
CABLE_HOLE_D = 19.0
GLAND_NUT = dict(w=28.0, depth=12.0)  # rough M20 gland locknut inside the wall

# Matches plate.py
BOARD = dict(x0=-50.0, x1=50.0, y0=16.0, y1=98.0)
HOLES = [(sx * LONG_BOSS_X, sy * y) for sx in (-1, 1) for sy in (-1, 1)
         for y in (LONG_BOSS_Y[0], LONG_BOSS_Y[2])]  # plate screws
BATTERY = dict(x0=-49.0, x1=49.0, y0=-65.0, y1=-22.0, label='battery 98 x 43')
CHARGER = dict(x0=-23.0, x1=23.0, y0=-96.0, y1=-76.0, label='SDLA12TA')


def main(out):
    hx, hy = IN_W / 2, IN_L / 2
    m = 12
    W, H = IN_W + 2 * m, IN_L + 2 * m
    tx = lambda x: x + hx + m            # noqa: E731
    ty = lambda y: hy - y + m            # noqa: E731  (SVG y points down)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*4}" height="{H*4}" '
         f'viewBox="0 0 {W} {H}" font-family="sans-serif">',
         f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<rect x="{tx(-hx)}" y="{ty(hy)}" width="{IN_W}" height="{IN_L}" fill="#f4f1ea" stroke="#555" stroke-width="0.6"/>']

    def rect(d, fill, stroke):
        s.append(f'<rect x="{tx(d["x0"])}" y="{ty(d["y1"])}" width="{d["x1"]-d["x0"]}" '
                 f'height="{d["y1"]-d["y0"]}" fill="{fill}" stroke="{stroke}" stroke-width="0.4"/>')
        if 'label' in d:
            s.append(f'<text x="{tx((d["x0"]+d["x1"])/2)}" y="{ty((d["y0"]+d["y1"])/2)+1.2}" font-size="3.5" '
                     f'text-anchor="middle">{d["label"]}</text>')

    # screw posts (solid to full height)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * hx, sx * (hx - CORNER['x'])))
            y0, y1 = sorted((sy * hy, sy * (hy - CORNER['y'])))
            rect(dict(x0=x0, x1=x1, y0=y0, y1=y1), '#bbb', '#777')
        x0, x1 = sorted((sx * hx, sx * (hx - MID_POST['depth'])))
        rect(dict(x0=x0, x1=x1, y0=-MID_POST['width'] / 2, y1=MID_POST['width'] / 2), '#bbb', '#777')

    rect(dict(BOARD, label=''), '#cfe8cf', '#2a7a2a')
    s.append(f'<text x="{tx(0)}" y="{ty((BOARD["y0"]+BOARD["y1"])/2)}" font-size="4" text-anchor="middle">'
             f'PCB {BOARD["x1"]-BOARD["x0"]:.0f} x {BOARD["y1"]-BOARD["y0"]:.0f}</text>')
    s.append(f'<text x="{tx(0)}" y="{ty(BOARD["y1"])+5}" font-size="3" text-anchor="middle">antenna edge</text>')
    s.append(f'<text x="{tx(0)}" y="{ty(BOARD["y0"])-2}" font-size="3" text-anchor="middle">terminal blocks</text>')
    for x in CABLE_HOLES_X:
        rect(dict(x0=x - GLAND_NUT['w'] / 2, x1=x + GLAND_NUT['w'] / 2, y0=-hy, y1=-hy + GLAND_NUT['depth']),
             '#eee', '#999')
        s.append(f'<line x1="{tx(x - CABLE_HOLE_D / 2)}" y1="{ty(-hy)}" x2="{tx(x + CABLE_HOLE_D / 2)}" '
                 f'y2="{ty(-hy)}" stroke="#c00" stroke-width="1.2"/>')
        s.append(f'<text x="{tx(x)}" y="{ty(-hy + GLAND_NUT["depth"]) - 1}" font-size="3" '
                 f'text-anchor="middle">gland/M12</text>')
    rect(BATTERY, '#d9e4f5', '#33558a')
    rect(CHARGER, '#f5e2c8', '#8a5a1f')

    bosses = [(sx * LONG_BOSS_X, sy * y) for sx in (-1, 1) for sy in (-1, 1) for y in LONG_BOSS_Y]
    bosses += [(x, sy * (hy - BOSS_WALL)) for x in SHORT_BOSS_X for sy in (-1, 1)]
    for x, y in bosses:
        used = any(abs(x - a) < 0.01 and abs(y - b) < 0.01 for a, b in HOLES)
        s.append(f'<circle cx="{tx(x)}" cy="{ty(y)}" r="{BOSS_D/2}" fill="{"#2a7a2a" if used else "white"}" '
                 f'stroke="#333" stroke-width="0.4"/>')
    s.append(f'<text x="{tx(0)}" y="{ty(-hy)+7}" font-size="3.5" text-anchor="middle">cable wall (bottom)</text>')
    s.append(f'<text x="{tx(0)}" y="{ty(hy)-3}" font-size="3.5" text-anchor="middle">'
             f'inside {IN_W:.0f} x {IN_L:.0f} mm; filled bosses = plate screws</text>')
    s.append('</svg>')
    open(out, 'w').write('\n'.join(s))


if __name__ == '__main__':
    main(sys.argv[1])
