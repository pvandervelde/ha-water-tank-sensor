#!/usr/bin/env bash
# Rebuild the unrouted v2 board, run DRC and render it. Run from schematics/v2:
#   ../../tools/pcb/kicad-container.sh ../../tools/pcb/check_board.sh [render-dir]
set -euo pipefail
here=$(dirname "$0") b=tank-sensor-v2 out=${1:-mechanical/mockup}
python3 "$here/build_board.py" $b.kicad_sch $b.kicad_pcb
kicad-cli pcb drc --severity-all --schematic-parity --format json -o /tmp/drc.json $b.kicad_pcb >/dev/null
python3 "$here/drc_summary.py" /tmp/drc.json
"$here/render_board.sh" $b.kicad_pcb "$out"
