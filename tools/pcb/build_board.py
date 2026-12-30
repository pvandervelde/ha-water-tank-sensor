#!/usr/bin/env python3
"""Build the v2 board (outline, holes, footprints, nets, rules, placement) from
the schematic netlist. Run inside the toolchain container:

    cd schematics/v2
    ../../tools/pcb/kicad-container.sh python3 ../../tools/pcb/build_board.py \
        tank-sensor-v2.kicad_sch tank-sensor-v2.kicad_pcb [--force]

The script writes a fresh, unrouted board each time, so it is only for the
placement stage. It refuses to overwrite a board that already has tracks unless
--force is given.

Coordinates in PLACEMENT are board-local mm: origin at the top-left corner of the
board, +x to the right, +y down. The top edge faces the enclosure's top end wall
(antenna side) and the bottom edge faces the battery and the cable wall. See
schematics/v2/mechanical/enclosure.md.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist  # noqa: E402

# Board: 100 x 82, inside JLCPCB's cheapest size tier (100 x 100). It is screwed to the
# 3D-printed plate (schematics/v2/mechanical/plate.py), not to the enclosure; the plate's
# standoffs must match HOLES.
W, H = 100.0, 82.0
CORNER_R = 2.0
ORIGIN = (50.0, 50.0)  # where board-local (0, 0) sits on the KiCad page
HOLES = [(4.0, 4.0), (96.0, 4.0), (4.0, 62.0), (96.0, 62.0)]
HOLE_FP = 'MountingHole:MountingHole_3.2mm_M3'
# Thermal slot between the BME280 header (J3) and the rest of the board
SLOT = dict(x0=70.0, x1=93.0, y=11.5, w=1.6)
# Extra copper keep-out either side of the module's own antenna keep-out
ANTENNA_KEEPOUT = dict(x0=29.0, x1=59.0, y0=0.0, y1=7.0)
# No ground pour around the BME280 header, so the copper doesn't carry heat to it
BME_NO_POUR = dict(x0=69.0, x1=94.5, y0=0.0, y1=11.5)
SCREW_KEEPOUT_R = 3.3  # no tracks or vias under the M3 screw heads

# ref: (x, y, rotation in degrees)
PLACEMENT = {
    # --- edge connectors (bottom edge, wire entry facing the battery) ---
    'J7': (4.6, 76.3, 0),      # solar panel in
    'J8': (17.4, 76.3, 0),     # panel-mounted SW3
    'J1': (40.4, 76.3, 0),     # battery
    'J6': (53.2, 76.3, 0),     # charger SDLA12TA
    'J5': (79.3, 77.8, 0),     # USB-C, opening at the bottom edge
    'J2': (90.2, 76.3, 0),    # pressure sensor
    # --- battery input, reverse protection ---
    'F1': (33.0, 63.0, 180),
    'Q1': (14.0, 62.5, 0),
    'R1': (14.0, 58.5, 0),
    'C1': (20.0, 62.5, 270),
    'C2': (23.0, 62.5, 270),
    'TP1': (27.0, 58.5, 0),
    # --- 3.3 V buck (U1) ---
    'U1': (18.0, 46.0, 0),
    'C3': (14.0, 46.5, 270),   # VIN
    'C12': (21.5, 43.5, 180),  # BST
    'L1': (23.5, 48.5, 0),
    'C4': (28.5, 48.5, 90),
    'C5': (31.0, 48.5, 90),
    'C11': (18.0, 41.0, 0),    # SS
    'R2': (22.0, 39.5, 0),     # FB top
    'R3': (22.0, 37.0, 0),     # FB bottom
    'TP5': (35.5, 45.0, 0),
    'TP6': (35.5, 50.5, 0),
    # --- USB ---
    'U5': (79.3, 69.0, 90),
    'R20': (73.8, 71.0, 90),
    'R21': (84.8, 71.0, 90),
    'JP2': (54.54, 64.5, 270),
    'D3': (44.0, 64.5, 0),
    # --- module and its support parts ---
    'U4': (44.0, 16.6, 0),     # antenna at the top edge
    'C13': (32.0, 9.3, 90),
    'C14': (29.5, 9.3, 90),
    'R22': (30.5, 13.0, 0),
    'C15': (30.5, 16.0, 180),
    'SW1': (21.0, 14.0, 0),    # RESET
    'R24': (30.5, 20.0, 0),
    'R25': (57.0, 11.5, 0),
    'J4': (57.5, 18.0, 90),    # UART, kept back from the antenna
    'R23': (57.0, 22.5, 0),
    'SW2': (62.0, 28.5, 0),   # BOOT
    # --- high-side switch ---
    'Q2': (53.5, 50.5, 0),
    'R4': (53.5, 46.0, 0),
    'Q3': (46.5, 50.5, 0),
    'R5': (50.0, 54.5, 0),
    'R6': (43.0, 50.5, 90),
    'TP2': (58.5, 46.0, 0),
    # --- 24 V boost (U2) ---
    'C6': (64.0, 55.0, 90),
    'L2': (64.5, 61.0, 0),
    'U2': (70.0, 59.5, 0),
    'R7': (70.0, 54.5, 0),
    'D1': (70.5, 65.0, 180),
    'C7': (76.5, 63.3, 90),
    'C8': (79.0, 63.0, 90),
    'R8': (75.5, 57.0, 0),
    'R9': (75.5, 54.0, 0),
    'TP3': (79.0, 58.0, 0),
    'F2': (84.0, 64.0, 90),
    'D2': (90.0, 62.8, 90),
    # --- ADC and sensing ---
    'U3': (82.0, 33.0, 0),
    'C10': (87.0, 31.0, 90),
    'R12': (73.5, 30.5, 90),
    'R13': (77.0, 30.5, 90),
    'R10': (73.5, 38.0, 90),
    'R11': (77.0, 38.0, 90),
    'C9': (81.0, 41.0, 270),
    'R15': (84.0, 41.0, 270),
    'TP4': (78.5, 44.0, 0),
    'R14': (92.0, 52.0, 90),  # loop shunt
    'R18': (90.5, 24.5, 0),   # LDR
    'R19': (90.5, 35.0, 90),
    'R16': (72.0, 22.5, 90),
    'R17': (74.5, 22.5, 90),
    # --- BME280 header, beyond the slot ---
    'J3': (74.0, 5.5, 90),
}

# Silkscreen labels for the connectors: ref -> (title, per-pin labels)
CONNECTOR_LABELS = {
    'J7': ('J7 SOLAR', ['+', '-']),
    'J8': ('J8 TO SW3 LUG', ['2', '1', '5', '4']),
    'J1': ('J1 BATTERY', ['+', '-']),
    'J6': ('J6 CHARGER', ['PV+', 'PV-', 'B+', 'B-']),
    'J2': ('J2 SENSOR', ['24V', 'SIG']),
    'J4': ('J4 UART', ['G', 'TX', 'RX']),
}
EXTRA_SILK = [
    # (text, x, y, size)
    ('USB PWR: bench only', 51.0, 60.2, 1.0),
    ('BME280', 80.4, 9.6, 1.0),
    ('WATER TANK SENSOR v2', 17.5, 27.0, 1.5),
]


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(ORIGIN[0] + x), mm(ORIGIN[1] + y))


def lib_path(nick, project_dir):
    if nick == 'tank_v2':
        return os.path.join(project_dir, 'tank_v2.pretty')
    return f'/usr/share/kicad/footprints/{nick}.pretty'


def read_netlist(sch):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'board.net')
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', out, sch],
                       check=True, capture_output=True)
        root = netlist.parse_sexpr(open(out, encoding='utf-8').read())
    comps = []
    for c in netlist.find(netlist.first(root, 'components'), 'comp'):
        get = lambda k: (netlist.first(c, k) or [None, ''])[1] if len(netlist.first(c, k) or []) > 1 else ''  # noqa: E731
        fields = {}
        f = netlist.first(c, 'fields')
        for fld in netlist.find(f, 'field') if f else []:
            name = netlist.first(fld, 'name')[1]
            if name not in ('Footprint', 'Datasheet', 'Description'):
                fields[name] = fld[2] if len(fld) > 2 and isinstance(fld[2], str) else ''
        comps.append(dict(ref=get('ref'), value=get('value'), footprint=get('footprint'),
                          desc=get('description'), uuid=get('tstamps'), fields=fields))
    nets = []
    for n in netlist.find(netlist.first(root, 'nets'), 'net'):
        name = netlist.first(n, 'name')[1]
        nodes = [(netlist.first(x, 'ref')[1], netlist.first(x, 'pin')[1]) for x in netlist.find(n, 'node')]
        nets.append((name, nodes))
    return comps, nets


def add_outline(board):
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a)), s.SetEnd(pt(*b))
        s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(mm(0.1))
        board.Add(s)

    def arc(c, start, angle):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetCenter(pt(*c)), s.SetStart(pt(*start))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
        s.SetLayer(pcbnew.Edge_Cuts), s.SetWidth(mm(0.1))
        board.Add(s)

    r = CORNER_R
    seg((r, 0), (W - r, 0)), seg((W, r), (W, H - r))
    seg((W - r, H), (r, H)), seg((0, H - r), (0, r))
    arc((W - r, r), (W - r, 0), 90), arc((W - r, H - r), (W, H - r), 90)
    arc((r, H - r), (r, H), 90), arc((r, r), (0, r), 90)
    # thermal slot: a stadium-shaped cut-out
    h = SLOT['w'] / 2
    seg((SLOT['x0'], SLOT['y'] - h), (SLOT['x1'], SLOT['y'] - h))
    seg((SLOT['x1'], SLOT['y'] + h), (SLOT['x0'], SLOT['y'] + h))
    arc((SLOT['x1'], SLOT['y']), (SLOT['x1'], SLOT['y'] - h), 180)
    arc((SLOT['x0'], SLOT['y']), (SLOT['x0'], SLOT['y'] + h), 180)


def add_keepout(board, k, name, tracks=True, pour=True, pads=True):
    """Rule area over both copper layers; k is a rectangle, or x, y, r for a circle."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu), ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(tracks), z.SetDoNotAllowVias(tracks), z.SetDoNotAllowPads(pads)
    z.SetDoNotAllowZoneFills(pour), z.SetDoNotAllowFootprints(False)
    o = z.Outline()
    o.NewOutline()
    if 'r' in k:
        pts = [(k['x'] + k['r'] * math.cos(a * math.pi / 12), k['y'] + k['r'] * math.sin(a * math.pi / 12))
               for a in range(24)]
    else:
        pts = [(k['x0'], k['y0']), (k['x1'], k['y0']), (k['x1'], k['y1']), (k['x0'], k['y1'])]
    for x, y in pts:
        o.Append(pt(x, y))
    board.Add(z)


def setup_rules(board):
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = mm(0.2)
    # Board floor is 0.15 (JLC can do 0.127) so the .kicad_dru rule can let the
    # fine-pitch pads of U1/U3 sit 0.15 apart; every net class still uses 0.2.
    ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_ViasMinAnnularWidth = mm(0.15)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.5)
    ds.m_CopperEdgeClearance = mm(0.5)
    ds.m_SilkClearance = mm(0.1)
    ds.m_MinSilkTextHeight = mm(0.8)
    ds.m_MinSilkTextThickness = mm(0.15)
    ns = ds.m_NetSettings
    ns.ClearNetclasses()
    ns.ClearNetclassPatternAssignments()
    d = ns.GetDefaultNetclass()
    d.SetClearance(mm(0.2)), d.SetTrackWidth(mm(0.25))
    d.SetViaDiameter(mm(0.6)), d.SetViaDrill(mm(0.3))
    classes = {
        'Power': dict(track=0.6, via=0.8, drill=0.4, nets=[
            '/VBAT', '/VBAT_SW', '/BAT_*', '/PV_*', '/VBUS', '+3V3', '/VBOOST',
            'Net-(J1-Pin_1)', 'Net-(D3-A)', 'Net-(D1-A)', 'Net-(U1-SW)', '/SENS_PWR']),
        'Sensor': dict(track=0.4, via=0.6, drill=0.3, nets=['/SENS_RET']),
        'USB': dict(track=0.3, via=0.6, drill=0.3, nets=['/USB_D+', '/USB_D-'], dp=(0.3, 0.2)),
    }
    for i, (name, c) in enumerate(classes.items()):
        nc = pcbnew.NETCLASS(name)
        nc.SetPriority(i)
        nc.SetClearance(mm(0.2)), nc.SetTrackWidth(mm(c['track']))
        nc.SetViaDiameter(mm(c['via'])), nc.SetViaDrill(mm(c['drill']))
        if 'dp' in c:
            nc.SetDiffPairWidth(mm(c['dp'][0])), nc.SetDiffPairGap(mm(c['dp'][1]))
        ns.SetNetclass(name, nc)
        for pat in c['nets']:
            ns.SetNetclassPatternAssignment(pat, name)


def add_text(board, text, x, y, size=1.0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.15))
    board.Add(t)
    return t


def add_connector_labels(board, fps):
    for ref, (title, pins) in CONNECTOR_LABELS.items():
        fp = fps[ref]
        fp.Reference().SetVisible(False)
        cy = pcbnew.ToMM(fp.GetCourtyard(pcbnew.F_CrtYd).BBox().GetTop()) - ORIGIN[1]
        xs = []
        for n, label in enumerate(pins, 1):
            pad = [p for p in fp.Pads() if p.GetNumber() == str(n)][0]
            x = pcbnew.ToMM(pad.GetPosition().x) - ORIGIN[0]
            xs.append(x)
            add_text(board, label, x, cy - 0.9)
        add_text(board, title, sum(xs) / len(xs), cy - 2.5)


def rect_mm(bb):
    return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
            pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))


def overlaps(a, b, gap=0.15):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def place_references(board, fps):
    """Put each visible reference next to its part, on the first side (above,
    below, left, right) where it hits no courtyard, pad or other text."""
    blocked = []
    for fp in board.GetFootprints():
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        blocked.append(rect_mm(c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False)))
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS or d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            blocked.append(rect_mm(d.GetBoundingBox()))
    slot = (ORIGIN[0] + SLOT['x0'] - 1, ORIGIN[1] + SLOT['y'] - 1, ORIGIN[0] + SLOT['x1'] + 1, ORIGIN[1] + SLOT['y'] + 1)
    blocked.append(slot)
    inside = (ORIGIN[0] + 0.6, ORIGIN[1] + 0.6, ORIGIN[0] + W - 0.6, ORIGIN[1] + H - 0.6)
    unplaced = []
    for ref, fp in sorted(fps.items()):
        t = fp.Reference()
        if not t.IsVisible():
            continue
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        t.SetTextThickness(mm(0.15))
        t.SetTextAngleDegrees(0)
        t.SetKeepUpright(True)
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        own = rect_mm(c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False))
        cx, cy = (own[0] + own[2]) / 2, (own[1] + own[3]) / 2
        t.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        tb = rect_mm(t.GetBoundingBox())
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        cands = [(cx, own[1] - th / 2 - 0.1), (cx, own[3] + th / 2 + 0.1),
                 (own[0] - tw / 2 - 0.1, cy), (own[2] + tw / 2 + 0.1, cy)]
        for x, y in cands:
            r = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2)
            if r[0] < inside[0] or r[1] < inside[1] or r[2] > inside[2] or r[3] > inside[3]:
                continue
            if any(overlaps(r, b) for b in blocked if b != own):
                continue
            t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            blocked.append(r)
            break
        else:
            unplaced.append(ref)
            t.SetPosition(pcbnew.VECTOR2I(mm(cx), mm(own[1] - th / 2 - 0.1)))
    if unplaced:
        print('reference text needs a manual position:', ', '.join(unplaced))


def main(argv):
    sch, out = argv[1], argv[2]
    force = '--force' in argv
    project_dir = os.path.dirname(os.path.abspath(sch))
    if os.path.exists(out) and not force:
        old = pcbnew.LoadBoard(out)
        if len(old.GetTracks()):
            sys.exit(f'{out} already has {len(old.GetTracks())} tracks/vias; pass --force to rebuild it')

    comps, nets = read_netlist(sch)
    board = pcbnew.NewBoard(out)
    board.SetCopperLayerCount(2)
    setup_rules(board)
    add_outline(board)
    add_keepout(board, ANTENNA_KEEPOUT, 'antenna clearance')
    add_keepout(board, BME_NO_POUR, 'BME280 thermal', tracks=False, pads=False)
    for i, (x, y) in enumerate(HOLES, 1):
        add_keepout(board, dict(x=x, y=y, r=SCREW_KEEPOUT_R), f'screw head H{i}', pour=False, pads=False)

    missing = [c['ref'] for c in comps if c['ref'] not in PLACEMENT]
    if missing:
        sys.exit('no placement for: ' + ', '.join(missing))

    fps = {}
    for c in comps:
        nick, name = c['footprint'].split(':', 1)
        fp = pcbnew.FootprintLoad(lib_path(nick, project_dir), name)
        if fp is None:
            sys.exit(f'{c["ref"]}: footprint {c["footprint"]} not found')
        fp.SetFPID(pcbnew.LIB_ID(nick, name))
        fp.SetReference(c['ref'])
        fp.SetValue(c['value'])
        fp.SetPath(pcbnew.KIID_PATH('/' + c['uuid']))
        fp.SetSheetname('/')
        fp.SetSheetfile(os.path.basename(sch))
        for k, v in c['fields'].items():
            fp.SetField(k, v)
            fp.GetField(k).SetVisible(False)
        fp.SetField('Description', c['desc'])
        fp.GetField('Description').SetVisible(False)
        x, y, rot = PLACEMENT[c['ref']]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        fps[c['ref']] = fp

    for i, (x, y) in enumerate(HOLES, 1):
        nick, name = HOLE_FP.split(':')
        fp = pcbnew.FootprintLoad(lib_path(nick, project_dir), name)
        fp.SetReference(f'H{i}')
        fp.Reference().SetVisible(False)
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(pt(x, y))
        board.Add(fp)

    for name, nodes in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        for ref, pin in nodes:
            pads = [p for p in fps[ref].Pads() if p.GetNumber() == pin]
            if not pads:
                sys.exit(f'{ref}: no pad {pin} for net {name}')
            for p in pads:
                p.SetNet(ni)

    # 100 mm scale bar below the board (User.Drawings, not fabricated) for
    # checking that a 1:1 print of the outline really is 1:1
    bar = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    bar.SetStart(pt(0, H + 10)), bar.SetEnd(pt(100, H + 10))
    bar.SetLayer(pcbnew.Dwgs_User), bar.SetWidth(mm(0.3))
    board.Add(bar)
    add_text(board, '100 mm: check the print scale', 50, H + 13, 2.0, pcbnew.Dwgs_User)

    add_connector_labels(board, fps)
    for text, x, y, size in EXTRA_SILK:
        add_text(board, text, x, y, size)
    place_references(board, fps)

    board.GetDesignSettings().SetAuxOrigin(pt(0, 0))
    board.GetDesignSettings().SetGridOrigin(pt(0, 0))
    pcbnew.SaveBoard(out, board)
    print(f'{out}: {len(fps)} footprints, {len(HOLES)} holes, {len(nets)} nets, board {W:g} x {H:g} mm')


if __name__ == '__main__':
    sys.exit(main(sys.argv))
