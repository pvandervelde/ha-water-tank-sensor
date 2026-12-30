#!/usr/bin/env python3
"""List vias that touch an SMD pad (solder can drain into them) and tracks under the
USB socket. DRC checks neither.  Usage: via_check.py <board.kicad_pcb>"""
import sys

import pcbnew


def main(argv):
    board = pcbnew.LoadBoard(argv[1])
    pads = [(fp.GetReference(), p) for fp in board.GetFootprints() for p in fp.Pads()
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    bad = 0
    for v in vias:
        x, y = (pcbnew.ToMM(c) - 50 for c in (v.GetPosition().x, v.GetPosition().y))
        for ref, p in pads:
            if p.GetEffectiveShape(pcbnew.F_Cu).Collide(v.GetPosition(), v.GetWidth(pcbnew.F_Cu) // 2):
                bad += 1
                print(f'via at ({x:.2f}, {y:.2f}) [{v.GetNetname()}] touches {ref}.{p.GetNumber()}')
        if 75.7 < x < 82.9 and y > 75.3 and v.GetNetname() != 'GND':
            bad += 1
            print(f'via at ({x:.2f}, {y:.2f}) [{v.GetNetname()}] is under the USB socket')
    print(f'{len(vias)} vias checked, {bad} problems')


if __name__ == '__main__':
    main(sys.argv)
