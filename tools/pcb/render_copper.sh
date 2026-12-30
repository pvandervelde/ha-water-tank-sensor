#!/usr/bin/env bash
# Render both sides of a routed board for review: copper + silkscreen SVGs and 3D PNGs.
# Run from the board's directory, inside the toolchain container:
#   ../../tools/pcb/kicad-container.sh ../../tools/pcb/render_copper.sh tank-sensor-v2.kicad_pcb out/
set -euo pipefail
pcb=$1 out=${2:-renders}
mkdir -p "$out"
svg() { kicad-cli pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet "$@" "$pcb" >/dev/null; }
svg --layers F.Cu,F.Mask,F.Silkscreen,Edge.Cuts -o "$out/copper-top.svg" &
svg --layers B.Cu,B.Silkscreen,Edge.Cuts --mirror -o "$out/copper-bottom.svg" &
for side in top bottom; do
    kicad-cli pcb render --side $side --width 1800 --height 1500 --quality basic \
        -o "$out/$side-3d.png" "$pcb" >/dev/null &
done
wait
