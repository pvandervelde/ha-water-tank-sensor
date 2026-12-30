#!/usr/bin/env python3
"""Mounting plate for the v2 water tank sensor enclosure (build123d).

Sits on the 6 mm floor bosses, carries the PCB and the charger, and locates the battery,
which stands on the box floor in the rectangular opening.

Units mm. Origin = centre of the inside of the box, +y = top end wall, -y = cable wall.
z = 0 is the underside of the plate (6 mm above the box floor).
Measurements: enclosure.md. Print flat, this way up, no supports. PETG or ASA, not PLA.

Build with tools/pcb/build_plate.sh. Writes plate.3mf and plate.stl here, and the thin test
plate, STEP files and drawings to mockup/ (git-ignored).
"""
from itertools import product
from pathlib import Path

from build123d import (
    Align, Box, Circle, Color, Compound, Cone, Cylinder, ExportSVG, LineType, Mesher, Pos,
    Rectangle, RectangleRounded, Unit, export_step, export_stl, extrude,
)

# --- Printer ---
# Added to the screw hole diameters and the battery opening; 0 for a printer that needs none.
# Not applied to the outline: it has a 2 mm gap.
FIT = 0.1

# --- Box ---
BOX_W, BOX_L = 144, 223
MARGIN = 2                      # gap to the wall, all round
BOSS_H = 6
BOSS_X, BOSS_Y = 64, (30.75, 79.25)     # bosses used for plate screws
CORNER_POST = (20, 10)
MID_POST = (10, 14)
POST_GAP = 2
GLAND_X = 40                    # cable openings at +/- this
GLAND_NOTCH = (28, 19.5)        # width, depth from the wall: locknuts and an M12 body

# --- Plate ---
T = 3
SCREW_D = 3.7                   # plate to boss: clears M3 and 3.5 mm self-tappers

# --- PCB: must match W, H and HOLES in tools/pcb/build_board.py ---
PCB_W, PCB_H = 100, 82
PCB_TOP_Y = 98                  # box y of the board's top (antenna) edge
PCB_HOLES = ((4, 4), (96, 4), (4, 62), (96, 62))
REST_X = (6.3, 25, 42.9, 60.8, 92.7)    # rests under the terminal blocks' front edge
STANDOFF_H, STANDOFF_D = 6, 8
STANDOFF_HOLE = 2.7             # 2.7: M3 cuts its own thread. 4.0: M3 heat-set insert

# --- Battery ---
BAT = (98, 43, 52)
BAT_GAP = FIT / 2               # each side: the test print showed 98 x 43 is enough
BAT_Y = -43.5                   # centre
COLLAR_H, COLLAR_W = 15, 2.4    # height above the plate, wall thickness
STRAP = (22, 4)                 # slots for a 20 mm hook-and-loop strap over the battery

# --- Charger SDLA12TA ---
CHG = (46, 20)
CHG_Y = -86
CHG_LIFT = 4                    # clearance under the board
CHG_INSET = 2                   # its 2 mm holes are this far from both edges at each corner
CHG_HOLE = 1.7                  # M2 cuts its own thread

TEST_T = 1.2                    # thickness of the test plate

SIGNS = (-1, 1)
UP = (Align.CENTER, Align.CENTER, Align.MIN)


def pcb_xy(x, y):
    """Board coordinates (origin top left, +y down) to box coordinates."""
    return x - PCB_W / 2, PCB_TOP_Y - y


BOSSES = [(sx * BOSS_X, sy * y) for sx, sy, y in product(SIGNS, SIGNS, BOSS_Y)]
STANDOFFS = [pcb_xy(*p) for p in PCB_HOLES]
RESTS = [pcb_xy(x, 80) for x in REST_X]
CHG_POSTS = [(sx * (CHG[0] / 2 - CHG_INSET), CHG_Y + sy * (CHG[1] / 2 - CHG_INSET))
             for sx, sy in product(SIGNS, SIGNS)]
BAT_OPENING = (BAT[0] + 2 * BAT_GAP, BAT[1] + 2 * BAT_GAP)


def outline():
    s = Rectangle(BOX_W - 2 * MARGIN, BOX_L - 2 * MARGIN)
    for sx in SIGNS:
        s -= Pos(sx * BOX_W / 2, 0) * RectangleRounded(
            2 * (MID_POST[0] + POST_GAP), MID_POST[1] + 2 * POST_GAP + 2, 2)
        for sy in SIGNS:
            s -= Pos(sx * BOX_W / 2, sy * BOX_L / 2) * Rectangle(
                2 * (CORNER_POST[0] + POST_GAP), 2 * (CORNER_POST[1] + POST_GAP))
        s -= Pos(sx * GLAND_X, -BOX_L / 2) * Rectangle(GLAND_NOTCH[0], 2 * GLAND_NOTCH[1])
    return s


def profile():
    """The flat plate with every opening and hole."""
    s = outline()
    s -= Pos(0, BAT_Y) * Rectangle(*BAT_OPENING)
    s -= Pos(*pcb_xy(44, 6)) * Rectangle(32, 12)        # window below the ESP32 antenna
    for sy in SIGNS:
        strap_y = BAT[1] / 2 + BAT_GAP + COLLAR_W + 1 + STRAP[1] / 2
        s -= Pos(0, BAT_Y + sy * strap_y) * Rectangle(*STRAP)
        for x in (-15, 15):                             # zip ties for the charger's cables
            s -= Pos(x, CHG_Y + sy * (CHG[1] / 2 + 2.5)) * Rectangle(3.5, 2)
    for sx, x in product(SIGNS, (56, 63)):              # zip ties for cables beside the battery
        s -= Pos(sx * x, BAT_Y) * Rectangle(2, 4)
    for points, d in ((BOSSES, SCREW_D), (STANDOFFS, STANDOFF_HOLE), (CHG_POSTS, CHG_HOLE)):
        for p in points:
            s -= Pos(*p) * Circle((d + FIT) / 2)
    return s


def plate():
    part = extrude(profile(), T)
    for p in STANDOFFS:
        part += Pos(*p, T) * (Cylinder(STANDOFF_D / 2, STANDOFF_H, align=UP)
                              - Cylinder((STANDOFF_HOLE + FIT) / 2, STANDOFF_H, align=UP))
    for p in RESTS:
        part += Pos(*p, T) * Cylinder(2, STANDOFF_H, align=UP)
    # Tapered to stay clear of the charger's solder joints
    for p in CHG_POSTS:
        part += Pos(*p, T) * (Cone(3, 2, CHG_LIFT, align=UP)
                              - Cylinder((CHG_HOLE + FIT) / 2, CHG_LIFT, align=UP))
    collar = (Rectangle(BAT_OPENING[0] + 2 * COLLAR_W, BAT_OPENING[1] + 2 * COLLAR_W)
              - Rectangle(*BAT_OPENING))
    part += Pos(0, BAT_Y, T) * extrude(collar, COLLAR_H)
    return part


def ghosts():
    """Board, battery and charger, for the drawings and the assembly STEP only."""
    board = Pos(0, PCB_TOP_Y - PCB_H / 2, T + STANDOFF_H) * Box(PCB_W, PCB_H, 1.6, align=UP)
    battery = Pos(0, BAT_Y, -BOSS_H) * Box(*BAT, align=UP)
    charger = Pos(0, CHG_Y, T + CHG_LIFT) * Box(*CHG, 1.6, align=UP)
    for s, label, colour in ((board, 'pcb', 'green'), (battery, 'battery', 'steelblue'),
                             (charger, 'charger', 'orange')):
        s.label, s.color = label, Color(colour)
    return [board, battery, charger]


def write_mesh(part, stem):
    mesher = Mesher(unit=Unit.MM)
    mesher.add_shape(part, linear_deflection=0.01, angular_deflection=0.15)
    mesher.write(f'{stem}.3mf')
    export_stl(part, f'{stem}.stl', tolerance=0.01, angular_tolerance=0.15)


def drawing(shape, path, eye, up):
    visible, _ = shape.drawing_view(eye, up=up)
    svg = ExportSVG(unit=Unit.MM, scale=1, margin=5, line_weight=0.3)
    svg.add_layer('visible', line_type=LineType.CONTINUOUS)
    svg.add_shape(visible, layer='visible')
    svg.write(str(path))
    # White background, so the black lines also show in a dark-themed viewer
    path.write_text(path.read_text().replace('<svg ', '<svg style="background:white" ', 1))


def main():
    here = Path(__file__).resolve().parent
    mockup = here / 'mockup'
    mockup.mkdir(exist_ok=True)

    part = plate()
    part.label, part.color = 'plate', Color('lightgrey')
    test = extrude(profile(), TEST_T)
    for name, p in (('plate', part), ('test plate', test)):
        if not p.is_valid or len(p.solids()) != 1:
            raise SystemExit(f'{name}: expected one valid solid, got {len(p.solids())}')
        size = p.bounding_box().size
        print(f'{name}: {size.X:.2f} x {size.Y:.2f} x {size.Z:.2f} mm, {p.volume / 1000:.2f} cm3')

    write_mesh(part, here / 'plate')
    write_mesh(test, mockup / 'plate-test')
    export_step(part, str(mockup / 'plate.step'))
    assembly = Compound(label='assembly', children=[part, *ghosts()])
    export_step(assembly, str(mockup / 'plate-assembly.step'))
    drawing(part, mockup / 'plate-top.svg', (0, 0, 1000), (0, 1, 0))
    drawing(assembly, here / 'plate-assembly.svg', (350, -700, 700), (0, 0, 1))


if __name__ == '__main__':
    main()
