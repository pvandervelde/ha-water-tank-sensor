#!/usr/bin/env bash
# Build the enclosure plate (3MF and STL) and preview images. Run from schematics/v2/mechanical:
#   ../../../tools/pcb/kicad-container.sh ../../../tools/pcb/build_plate.sh
set -euo pipefail
openscad --export-format binstl -o plate.stl plate.scad 2>&1 | grep -Ei "warn|error|simple|volumes" || true
openscad -o plate.3mf plate.scad 2>&1 | grep -Ei "warn|error" || true
mkdir -p mockup
# Thin flat version for checking hole positions (not committed)
openscad -D test=true -o mockup/plate-test.3mf plate.scad 2>&1 | grep -Ei "warn|error" || true
openscad --export-format binstl -D test=true -o mockup/plate-test.stl plate.scad 2>&1 | grep -Ei "warn|error|simple|volumes" || true
xvfb-run -a openscad --render -D show_parts=false --imgsize 1100,1500 --viewall --autocenter \
    --projection o --camera 0,0,0,0,0,0,700 -o mockup/plate-top.png plate.scad 2>/dev/null
xvfb-run -a openscad -D show_parts=true --imgsize 1400,1300 --viewall --autocenter \
    --camera 0,0,0,50,0,25,700 -o mockup/plate-assembly.png plate.scad 2>/dev/null
ls -la plate.3mf plate.stl mockup/plate-test.* mockup/plate-*.png
