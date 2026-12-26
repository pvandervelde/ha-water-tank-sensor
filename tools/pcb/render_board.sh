#!/usr/bin/env bash
# Render a board to PNGs for review: a 2D placement view and a 3D top view.
# Run from the board's directory, inside the toolchain container:
#   ../../tools/pcb/kicad-container.sh ../../tools/pcb/render_board.sh tank-sensor-v2.kicad_pcb out/
set -euo pipefail
pcb=$1 out=${2:-renders}
mkdir -p "$out"
kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet \
    --layers Edge.Cuts,F.Cu,B.Cu,F.Silkscreen,F.Courtyard,F.Fab,User.Drawings \
    -o "$out/placement.svg" "$pcb" >/dev/null
kicad-cli pcb render --side top --width 2400 --height 1500 --quality basic \
    -o "$out/top-3d.png" "$pcb" >/dev/null
echo "$out/placement.svg $out/top-3d.png"
