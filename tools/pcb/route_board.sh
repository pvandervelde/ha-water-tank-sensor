#!/usr/bin/env bash
# Rebuild and route the v2 board from the schematic. Run from schematics/v2:
#   ../../tools/pcb/kicad-container.sh ../../tools/pcb/route_board.sh [critical]
# With "critical", stop after the hand-routed nets and leave the result in route/.
# Intermediate files go to route/ (git-ignored).
set -euo pipefail
here=$(dirname "$0") b=tank-sensor-v2
mkdir -p route
for f in kicad_sch kicad_pro kicad_dru; do cp $b.$f route/; done
cp fp-lib-table sym-lib-table route/ 2>/dev/null || true
python3 "$here/build_board.py" $b.kicad_sch route/placed.kicad_pcb --force
cp $b.kicad_pro route/critical.kicad_pro; cp $b.kicad_dru route/critical.kicad_dru
python3 "$here/route_board.py" critical route/placed.kicad_pcb route/critical.kicad_pcb route/board.dsn
kicad-cli pcb drc --severity-all --format json -o route/critical-drc.json route/critical.kicad_pcb >/dev/null
python3 "$here/drc_summary.py" route/critical-drc.json
[[ "${1:-}" == critical ]] && exit 0
timeout 100 freerouting -de route/board.dsn -do route/board.ses -mp 20 > route/freerouting.log 2>&1
python3 "$here/route_board.py" finish route/critical.kicad_pcb route/board.ses $b.kicad_pcb
kicad-cli pcb drc --severity-all --schematic-parity --format json -o route/drc.json $b.kicad_pcb >/dev/null
python3 "$here/drc_summary.py" route/drc.json
