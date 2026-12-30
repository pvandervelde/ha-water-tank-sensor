#!/usr/bin/env bash
# Build the JLCPCB package for the v2 board in fab/v2. Run from schematics/v2:
#   ../../tools/pcb/kicad-container.sh ../../tools/pcb/make_fab.sh
# Needs jlc-footprints.json (jlc_footprints.py, on the host). Stops if DRC finds anything.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) b=tank-sensor-v2 out=../../fab/v2 tmp=$(mktemp -d)
# Hand-solder option: the parts JLC would otherwise fit by hand (J5 is SMD, so it stays)
through_hole=J1,J2,J3,J4,J6,J7,J8,JP2,R18
mkdir -p $out "$tmp/gerbers"

kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o "$tmp/drc.rpt" $b.kicad_pcb >/dev/null \
    || { cat "$tmp/drc.rpt"; exit 1; }

kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts \
    --subtract-soldermask --use-drill-file-origin -o "$tmp/gerbers/" $b.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-zeros-format decimal \
    --excellon-oval-format alternate --excellon-separate-th --drill-origin plot -o "$tmp/gerbers/" $b.kicad_pcb >/dev/null
python3 "$here/check_fab.py" $b.kicad_pcb "$tmp/gerbers"
rm -f $out/gerbers.zip
python3 -m zipfile -c $out/gerbers.zip "$tmp"/gerbers/*

kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,MPN,Description,${DNP}' --group-by '' \
    -o "$tmp/parts.csv" $b.kicad_sch >/dev/null
# SW3 is mounted in the enclosure wall, not on the board
python3 "$here/make_bom.py" "$tmp/parts.csv" jlc $out/bom.csv --exclude SW3
python3 "$here/make_bom.py" "$tmp/parts.csv" jlc $out/bom-smd-only.csv --exclude SW3,$through_hole
python3 "$here/make_cpl.py" $b.kicad_pcb $out/bom.csv jlc-footprints.json $out/cpl.csv --report $out/rotation-check.csv
python3 "$here/make_cpl.py" $b.kicad_pcb $out/bom-smd-only.csv jlc-footprints.json $out/cpl-smd-only.csv

kicad-cli sch export pdf -o $out/schematic.pdf $b.kicad_sch >/dev/null
kicad-cli pcb render --side top --width 2000 --height 1700 --quality high -o $out/board-3d.png $b.kicad_pcb >/dev/null
ls -la $out
