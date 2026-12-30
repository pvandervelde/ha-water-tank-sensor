#!/usr/bin/env python3
"""Route the v2 board. Use route_board.sh, which runs the steps in order:

    route_board.py critical <in.kicad_pcb> <out.kicad_pcb> <out.dsn>
        Adds the critical nets (locked) and the ground pours, and exports a DSN
        file for Freerouting.
    route_board.py finish <critical.kicad_pcb> <routed.ses> <out.kicad_pcb>
        Imports Freerouting's result, adds ground stitching vias, fills the pours.

Coordinates are board-local mm, as in build_board.py. TRACKS and VIAS hold the
hand-routed copper: the two regulators, the USB pair, the sensor loop and the
battery and panel paths.
"""
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_board import H, SLOT, W, add_keepout, mm, pt  # noqa: E402

F, B = pcbnew.F_Cu, pcbnew.B_Cu
SW3V3, SW24 = 'Net-(U1-SW)', 'Net-(D1-A)'

# (net, layer, width, points)
TRACKS = [
    # --- 3.3 V buck: input loop, switch node, bootstrap, feedback, output ---
    ('/VBAT', F, 0.3, [(17.26, 46.25), (16.3, 46.25), (15.4, 45.35)]),
    ('/VBAT', F, 0.9, [(15.0, 45.1), (14.0, 45.025)]),
    ('GND', F, 0.3, [(17.26, 46.75), (16.4, 46.75), (15.3, 47.85)]),
    ('GND', F, 0.9, [(15.0, 47.9), (14.0, 47.975), (14.0, 49.4)]),
    ('GND', F, 0.9, [(12.9, 49.4), (15.1, 49.4)]),
    ('GND', F, 0.3, [(17.26, 46.75), (17.26, 48.1)]),
    (SW3V3, F, 0.3, [(18.74, 46.75), (19.5, 46.75), (19.7, 46.97)]),
    (SW3V3, F, 0.6, [(19.7, 46.97), (20.4, 47.6)]),
    (SW3V3, F, 1.2, [(20.4, 47.6), (22.1, 47.6), (22.1, 48.5)]),
    (SW3V3, F, 0.5, [(22.1, 47.6), (22.275, 47.4), (22.275, 43.5)]),
    ('Net-(U1-BST)', F, 0.25, [(18.74, 46.25), (19.9, 46.25), (20.725, 45.4), (20.725, 43.5)]),
    ('Net-(U1-SS)', F, 0.25, [(18.74, 45.75), (18.0, 45.75), (18.0, 43.2), (17.225, 42.4), (17.225, 41.0)]),
    ('/FB_3V3', F, 0.25, [(18.74, 45.25), (19.3, 45.25), (19.7, 44.85), (19.7, 38.65), (20.1, 38.25),
                          (22.3, 38.25), (22.825, 38.8), (22.825, 39.5)]),
    ('/FB_3V3', F, 0.25, [(21.175, 38.25), (21.175, 37.0)]),
    ('+3V3', F, 0.4, [(24.9, 48.0), (24.9, 41.7), (24.5, 41.3), (21.575, 41.3), (21.175, 40.9), (21.175, 39.5)]),
    ('+3V3', F, 1.5, [(24.9, 49.5), (31.0, 49.5)]),
    ('GND', F, 0.6, [(28.5, 47.55), (28.5, 46.2)]),
    ('GND', F, 0.6, [(31.0, 47.55), (31.0, 46.2)]),
    # --- 3.3 V to the module and its pull-ups ---
    ('+3V3', F, 1.0, [(31.0, 49.5), (32.4, 49.5), (33.4, 48.5), (33.4, 41.0), (27.5, 35.1), (27.5, 11.0),
                      (28.4, 10.1), (29.5, 10.1)]),
    ('+3V3', F, 0.6, [(29.5, 10.1), (31.9, 10.1)]),
    ('+3V3', F, 0.6, [(32.0, 10.0), (33.6, 9.61), (35.25, 9.61)]),
    ('+3V3', F, 0.6, [(33.4, 45.0), (35.5, 45.0)]),
    ('+3V3', F, 0.4, [(27.5, 13.0), (29.675, 13.0)]),
    ('+3V3', F, 0.4, [(27.5, 20.0), (29.675, 20.0)]),
    ('/EN', F, 0.25, [(31.325, 16.0), (31.325, 13.0), (33.445, 10.88), (35.25, 10.88)]),
    ('/IO8_PU', F, 0.25, [(31.325, 20.0), (33.8, 20.0), (34.03, 19.77), (35.25, 19.77)]),
    ('GND', F, 0.5, [(29.5, 8.4), (32.0, 8.35), (35.25, 8.34)]),
    ('GND', F, 0.5, [(52.75, 8.34), (54.4, 8.34)]),
    # --- 24 V boost: input, switch node, output, enable, feedback ---
    ('/VBAT_SW', F, 1.0, [(54.438, 50.5), (57.0, 50.5), (62.9, 56.4), (64.0, 56.4)]),
    ('/VBAT_SW', F, 1.2, [(63.1, 56.6), (63.1, 61.0)]),
    ('/VBAT_SW', F, 0.6, [(64.0, 56.475), (71.6, 56.475), (72.4, 57.275), (72.4, 59.1), (72.0, 59.5), (71.138, 59.5)]),
    ('/VBAT_SW', F, 0.4, [(69.175, 56.475), (69.175, 54.5)]),
    ('GND', F, 0.8, [(64.0, 53.525), (64.0, 52.2)]),
    (SW24, F, 0.6, [(68.862, 58.55), (66.0, 58.55)]),
    (SW24, F, 1.2, [(65.9, 58.9), (65.9, 64.4), (66.5, 65.0), (68.5, 65.0)]),
    ('GND', F, 0.5, [(68.862, 59.5), (67.4, 59.75), (67.4, 60.9)]),
    ('/VBOOST', F, 1.2, [(72.5, 64.7), (76.5, 64.7)]),
    ('/VBOOST', F, 0.8, [(76.5, 64.6), (78.2, 64.6), (79.0, 63.8)]),
    ('/VBOOST', F, 0.6, [(78.2, 64.6), (79.6, 64.8)]),
    ('/VBOOST', B, 0.6, [(79.6, 64.8), (81.9, 64.8)]),
    ('/VBOOST', F, 0.6, [(81.9, 64.8), (82.5, 65.4), (84.0, 65.4)]),
    ('GND', F, 0.6, [(76.5, 61.825), (78.0, 61.9), (79.0, 62.1)]),
    ('GND', F, 0.6, [(78.0, 61.9), (78.0, 60.9)]),
    ('/EN_24', F, 0.25, [(71.138, 60.45), (72.9, 60.45), (73.2, 60.15), (73.2, 55.2), (72.5, 54.5), (70.825, 54.5)]),
    ('/FB_24', F, 0.25, [(68.862, 60.45), (68.862, 61.5), (69.262, 61.9), (74.6, 61.9), (74.9, 61.6), (74.9, 59.0),
                         (76.325, 57.575), (76.325, 55.65), (74.675, 54.0)]),
    # --- sensor loop ---
    ('/SENS_PWR', F, 0.6, [(84.0, 62.6), (86.5, 62.6), (88.7, 64.8), (90.0, 64.8), (90.2, 65.0), (90.2, 76.3)]),
    ('GND', F, 1.0, [(90.0, 60.8), (90.0, 58.7)]),
    ('/SENS_RET', F, 0.4, [(95.28, 76.3), (95.28, 70.0), (92.1, 66.82), (92.1, 53.6)]),
    ('/SENS_RET', F, 0.4, [(92.0, 53.463), (90.4, 53.463), (89.6, 52.663), (89.6, 47.425), (84.0, 41.825)]),
    ('GND', F, 0.8, [(92.0, 50.537), (92.0, 49.0)]),
    ('/PRESS_SENSE', F, 0.25, [(84.0, 40.175), (81.0, 40.175), (79.9, 39.075), (79.9, 34.0)]),
    # --- ADC supply, and the way out of its 0.5 mm pitch pins ---
    ('/SCL', F, 0.2, [(84.1, 32.0), (84.85, 32.0), (84.95, 31.9), (84.95, 31.0)]),
    ('/SDA', F, 0.2, [(84.1, 32.5), (85.3, 32.5), (85.5, 32.3), (85.5, 31.0)]),
    ('/VBAT_SENSE', F, 0.2, [(84.1, 33.5), (85.7, 33.5), (86.2, 34.0)]),
    ('/V24_SENSE', F, 0.2, [(84.1, 34.0), (84.9, 34.0), (85.3, 34.6)]),
    ('/VBAT_SENSE', B, 0.25, [(86.2, 34.0), (85.6, 33.4), (80.4, 33.4), (78.4, 31.4)]),
    ('/VBAT_SENSE', F, 0.25, [(78.4, 31.4), (77.0, 31.325)]),
    ('/V24_SENSE', B, 0.25, [(85.3, 34.6), (81.1, 38.8), (78.3, 38.8)]),
    ('/V24_SENSE', F, 0.25, [(78.3, 38.8), (77.0, 38.825)]),
    ('+3V3', F, 0.4, [(87.0, 31.775), (88.3, 31.775)]),
    ('+3V3', F, 0.5, [(72.0, 23.325), (73.25, 23.325), (74.5, 23.325)]),
    ('+3V3', F, 0.25, [(84.1, 33.0), (85.6, 33.0), (86.825, 31.775), (87.0, 31.775)]),
    ('GND', F, 0.4, [(87.0, 30.225), (87.0, 29.0)]),
    ('GND', F, 0.25, [(79.9, 32.0), (81.1, 32.0), (81.6, 32.5), (81.1, 33.0), (79.9, 33.0)]),
    # --- USB pair ---
    ('/USB_D+', F, 0.25, [(79.05, 73.755), (79.05, 71.75), (78.35, 71.05), (78.35, 70.138)]),
    ('/USB_D+', F, 0.25, [(79.05, 73.755), (79.05, 74.9), (80.05, 74.9), (80.05, 73.755)]),
    ('/USB_D-', F, 0.25, [(79.55, 73.755), (79.55, 72.9), (79.75, 72.4), (80.25, 71.9), (80.25, 70.138)]),
    ('/USB_D-', F, 0.25, [(78.55, 73.755), (78.55, 72.8), (78.35, 72.45)]),
    ('/USB_D-', B, 0.25, [(78.35, 72.45), (79.75, 72.4)]),
    ('/USB_D+', F, 0.3, [(78.35, 70.138), (78.35, 66.2), (78.65, 65.9), (80.1, 65.9), (80.4, 65.6), (80.4, 51.5),
                         (77.4, 48.5), (69.0, 48.5), (64.6, 44.1), (53.5, 44.1), (36.85, 27.45), (36.85, 25.2),
                         (36.5, 24.85), (35.25, 24.85)]),
    ('/USB_D-', F, 0.3, [(80.25, 70.138), (80.25, 66.9), (80.9, 66.25), (80.9, 51.293), (77.607, 48.0),
                         (69.207, 48.0), (64.807, 43.6), (53.707, 43.6), (37.35, 27.243), (37.35, 23.9),
                         (37.03, 23.58), (35.25, 23.58)]),
    ('/CC1', F, 0.2, [(78.05, 73.755), (78.05, 73.0), (77.4, 72.35), (77.4, 72.1)]),
    ('/CC1', B, 0.25, [(77.4, 72.1), (76.9, 71.6), (75.5, 71.6), (75.0, 72.1)]),
    ('/CC2', F, 0.25, [(81.05, 73.755), (81.05, 71.6), (81.25, 71.4), (84.375, 71.4), (84.8, 71.825)]),
    ('/VBUS', F, 0.4, [(76.85, 73.755), (76.85, 72.9), (76.7, 72.6)]),
    ('/VBUS', F, 0.4, [(81.75, 73.755), (81.75, 72.8), (81.9, 72.4)]),
    ('/VBUS', B, 0.5, [(76.7, 72.6), (76.7, 73.2), (76.9, 73.4), (81.7, 73.4), (81.9, 73.2), (81.9, 67.95),
                       (80.5, 66.55), (79.3, 66.55)]),
    ('/CC1', F, 0.25, [(75.0, 72.1), (74.1, 72.1), (73.8, 71.825)]),
    ('/VBUS', F, 0.4, [(79.3, 67.862), (79.3, 66.55)]),
    # --- reset button ground ---
    ('GND', F, 0.4, [(24.0, 15.875), (25.4, 15.875)]),
    ('GND', F, 0.4, [(18.0, 15.875), (16.6, 15.875)]),
    # --- battery path: J1, fuse, SW3 (J8), reverse protection, VBAT ---
    ('Net-(J1-Pin_1)', F, 1.2, [(40.4, 76.3), (40.4, 70.5), (34.4, 64.5), (34.4, 63.0)]),
    ('/BAT_FUSED', F, 1.2, [(31.6, 63.0), (29.8, 63.0)]),
    ('/BAT_FUSED', F, 1.0, [(29.8, 62.2), (29.8, 63.8)]),
    ('/BAT_FUSED', B, 1.2, [(29.8, 62.2), (29.8, 64.2), (22.2, 71.8), (18.6, 71.8), (17.4, 73.0), (17.4, 76.3)]),
    ('/BAT_ON', F, 1.2, [(22.48, 76.3), (22.48, 72.5), (17.0, 67.02), (17.0, 63.0), (16.5, 62.5), (14.938, 62.5)]),
    ('/Q1_G', F, 0.25, [(13.175, 58.5), (13.062, 61.55)]),
    ('/VBAT', F, 0.6, [(13.062, 63.45), (11.5, 63.45)]),
    ('/VBAT', F, 1.5, [(11.5, 63.45), (11.0, 63.45), (10.0, 62.45), (10.0, 46.5), (11.475, 45.025), (14.0, 45.025)]),
    ('/VBAT', F, 1.5, [(10.0, 56.4), (42.0, 56.4)]),
    ('/VBAT', F, 1.2, [(20.0, 56.4), (20.0, 61.0)]),
    ('/VBAT', F, 0.8, [(23.0, 56.4), (23.0, 61.7)]),
    ('/VBAT', F, 0.8, [(27.0, 56.4), (27.0, 58.5)]),
    ('GND', F, 0.8, [(20.0, 63.975), (20.0, 65.6)]),
    ('GND', F, 0.6, [(23.0, 63.275), (23.0, 64.8)]),
    ('/VBAT', F, 1.2, [(42.0, 56.4), (42.0, 64.5)]),
    ('/VBAT', F, 1.2, [(42.0, 56.4), (57.5, 56.4), (57.5, 71.0), (59.0, 72.5), (62.4, 72.5), (63.36, 73.46), (63.36, 76.3)]),
    ('/VBAT', F, 0.8, [(52.562, 56.4), (52.562, 51.45)]),
    ('Net-(D3-A)', F, 1.0, [(46.0, 64.5), (52.0, 64.5)]),
    # --- panel path, below the terminal blocks ---
    ('/PV_IN', F, 1.2, [(4.6, 76.3), (4.6, 78.24), (5.76, 79.4), (26.4, 79.4), (27.56, 78.24), (27.56, 76.3)]),
    ('/PV_SW', F, 1.2, [(32.64, 76.3), (32.64, 78.24), (33.8, 79.4), (52.04, 79.4), (53.2, 78.24), (53.2, 76.3)]),
    ('/PV_NEG', B, 1.2, [(9.68, 76.3), (9.68, 78.24), (10.84, 79.4), (57.12, 79.4), (58.28, 78.24), (58.28, 76.3)]),
    # --- BME280 ground: no pour there, so a track out to the plane ---
    ('GND', B, 0.4, [(84.16, 5.5), (84.16, 8.4), (83.16, 9.4), (67.5, 9.4)]),
]

# (net, x, y, diameter, drill)
S, P = (0.6, 0.3), (0.8, 0.4)
VIAS = [('GND', x, y, *S) for x, y in [
    (12.9, 49.4), (14.0, 49.4), (15.1, 49.4), (17.26, 48.2),                     # U1, C3
    (28.5, 46.1), (31.0, 46.1), (20.0, 65.6), (23.0, 64.8),                      # C4, C5, C1, C2
    (30.6, 8.4), (33.6, 8.35), (54.4, 8.34), (25.4, 15.875), (16.6, 15.875),                                    # C13, C14, U4, SW1
    (41.87, 13.435), (43.12, 13.435), (41.87, 14.685), (43.12, 14.685),          # U4 thermal pad
    (67.4, 59.75), (67.4, 60.9), (78.0, 60.9), (64.0, 52.2),                     # U2, C7, C8, C6
    (90.0, 58.7), (92.0, 49.0), (87.0, 29.0), (81.6, 32.5), (79.3, 69.05),       # D2, R14, C10, U3, U5
]] + [
    ('/VBOOST', 79.6, 64.8, *P), ('/VBOOST', 81.9, 64.8, *P),
    ('/BAT_FUSED', 29.8, 62.2, *P), ('/BAT_FUSED', 29.8, 63.8, *P),
    ('/USB_D-', 78.35, 72.45, *S), ('/USB_D-', 79.75, 72.4, *S), ('/VBUS', 79.3, 66.55, *S), ('/VBUS', 76.7, 72.6, *S), ('/VBUS', 81.9, 72.4, *S),
    ('/CC1', 77.4, 72.1, *S), ('/CC1', 75.0, 72.1, *S), ('/VBAT_SENSE', 86.2, 34.0, *S), ('/V24_SENSE', 85.3, 34.6, *S),
    ('/VBAT_SENSE', 78.4, 31.4, *S), ('/V24_SENSE', 78.3, 38.8, *S), ('+3V3', 88.3, 31.775, *P), ('+3V3', 73.25, 23.325, *P),
]


def add_track(board, net, layer, width, a, b, locked=True):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(*a)), t.SetEnd(pt(*b))
    t.SetWidth(mm(width)), t.SetLayer(layer)
    t.SetNet(net), t.SetLocked(locked)
    board.Add(t)


def add_via(board, net, x, y, dia, drill, locked=True):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(mm(dia)), v.SetDrill(mm(drill))
    v.SetNet(net), v.SetLocked(locked)
    board.Add(v)


def add_pours(board):
    gnd = board.FindNet('GND')
    for layer, name in ((F, 'GND top'), (B, 'GND bottom')):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer), z.SetNet(gnd), z.SetZoneName(name)
        z.SetLocalClearance(mm(0.25)), z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3)), z.SetThermalReliefSpokeWidth(mm(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline()
        o.NewOutline()
        for x, y in ((0.5, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5)):
            o.Append(pt(x, y))
        board.Add(z)


def solid_pads(board):
    """Connect U4's thermal pad and the USB socket's ground pads straight to the pour: the
    first for heat, the second because there is no room for two thermal spokes."""
    for ref, numbers in (('U4', {'29'}), ('J5', {'A1', 'A12', 'B1', 'B12'})):
        for p in board.FindFootprintByReference(ref).Pads():
            if p.GetNumber() in numbers:
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)


def tidy(board):
    """Undo two Freerouting roundings: tracks necked to just under 0.2 mm at U3, and
    0.6 mm vias given the power class's 0.4 mm drill."""
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            if t.GetWidth(F) == mm(0.6):
                t.SetDrill(mm(0.3))
        elif t.GetWidth() < mm(0.2):
            t.SetWidth(mm(0.2))
    # Exit stubs that lie entirely on top of a hand-routed track
    tracks = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
    locked = [t for t in tracks if t.IsLocked()]
    for t in [t for t in tracks if not t.IsLocked()]:
        if any(k.GetNetCode() == t.GetNetCode() and k.GetLayer() == t.GetLayer()
               and k.HitTest(t.GetStart()) and k.HitTest(t.GetEnd()) for k in locked):
            board.Delete(t)
    # Freerouting can drill a ground via almost on top of another one. Both only join the
    # two pours, so drop the spare.
    gnd = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND']
    kept = [v for v in gnd if v.IsLocked()]
    for v in [v for v in gnd if not v.IsLocked()]:
        if any((v.GetPosition() - k.GetPosition()).EuclideanNorm() < mm(0.9) for k in kept):
            board.Delete(v)
        else:
            kept.append(v)


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def critical(src, dst, dsn):
    board = pcbnew.LoadBoard(src)
    for net, layer, width, pts in TRACKS:
        n = board.FindNet(net)
        if n is None:
            sys.exit(f'no net {net}')
        for a, b in zip(pts, pts[1:]):
            add_track(board, n, layer, width, a, b)
    for net, *v in VIAS:
        add_via(board, board.FindNet(net), *v)
    add_pours(board)
    solid_pads(board)
    board.BuildConnectivity()
    fill(board)
    pcbnew.SaveBoard(dst, board)
    # KiCad exports every rule area as a full keep-out, so drop the one that only bars pours
    for z in [z for z in board.Zones() if z.GetIsRuleArea() and not z.GetDoNotAllowTracks()]:
        board.Delete(z)
    # Freerouting only keeps the 0.2 mm track clearance from the board edge and the slot.
    # Bars reaching 0.35 mm in make that the required 0.5 mm; they are only in the DSN file.
    g, h = 0.35, SLOT['w'] / 2 + 0.35
    for bar in (dict(x0=0, x1=W, y0=0, y1=g), dict(x0=0, x1=W, y0=H - g, y1=H),
                dict(x0=0, x1=g, y0=0, y1=H), dict(x0=W - g, x1=W, y0=0, y1=H),
                dict(x0=SLOT['x0'] - h, x1=SLOT['x1'] + h, y0=SLOT['y'] - h, y1=SLOT['y'] + h)):
        add_keepout(board, bar, 'edge', pads=False)
    # Nothing under the USB socket's metal shell except the short D+ link in TRACKS
    add_keepout(board, dict(x0=75.7, x1=82.9, y0=75.3, y1=H), 'USB shell', pads=False)
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        sys.exit('DSN export failed')
    print(f'{dst}: {len(board.GetTracks())} locked tracks and vias')


def stitch(board, pitch=5.0, dia=0.6, drill=0.3):
    """Add ground vias round the board edge and over a grid, wherever both pours
    are present and nothing else is close."""
    gnd = board.FindNet('GND')
    pours = {z.GetLayer(): z for z in board.Zones() if not z.GetIsRuleArea()}
    holes = [(t.GetPosition(), t.GetDrillValue()) for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    holes += [(p.GetPosition(), max(p.GetDrillSize())) for p in pads if max(p.GetDrillSize())]
    screws = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    r = mm(dia / 2 + 0.05)
    ring = [(round(r * math.cos(a * math.pi / 8)), round(r * math.sin(a * math.pi / 8))) for a in range(16)]

    def ok(p):
        # the whole via must sit inside solid pour on both layers, off every pad
        for layer, z in pours.items():
            fill_ = z.GetFilledPolysList(layer)
            if not all(fill_.Contains(pcbnew.VECTOR2I(p.x + dx, p.y + dy)) for dx, dy in ring + [(0, 0)]):
                return False
        if any(z.Outline().Collide(p, r) for z in screws):
            return False
        if any(q.GetEffectiveShape(F).Collide(p, r + mm(0.1)) for q in pads):
            return False
        return all(math.hypot(p.x - h.x, p.y - h.y) > mm(drill / 2 + 0.5) + d / 2 for h, d in holes)

    e, n = 1.4, 0
    xs = [e + i * (W - 2 * e) / 20 for i in range(21)]
    ys = [e + i * (H - 2 * e) / 16 for i in range(17)]
    edge = [(x, y) for x in xs for y in (e, H - e)] + [(x, y) for x in (e, W - e) for y in ys]
    grid = [(x * pitch, y * pitch) for x in range(1, int(W / pitch)) for y in range(1, int(H / pitch) + 1)]
    for x, y in edge + grid:
        p = pt(x, y)
        if ok(p):
            add_via(board, gnd, x, y, dia, drill, locked=False)
            holes.append((p, mm(drill)))
            n += 1
    return n


def finish(src, ses, dst):
    board = pcbnew.LoadBoard(src)
    if not pcbnew.ImportSpecctraSES(board, ses):
        sys.exit('SES import failed')
    tidy(board)
    board.BuildConnectivity()
    fill(board)
    n = stitch(board)
    board.BuildConnectivity()
    fill(board)
    pcbnew.SaveBoard(dst, board)
    left = board.GetConnectivity().GetUnconnectedCount(False)
    print(f'{dst}: {len(board.GetTracks())} tracks and vias, {n} stitching vias, {left} unconnected')


if __name__ == '__main__':
    step, args = sys.argv[1], sys.argv[2:]
    {'critical': critical, 'finish': finish}[step](*args)
