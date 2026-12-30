#!/usr/bin/env bash
# Build the enclosure plate (3MF and STL), a thin test plate, STEP files and drawings:
#   tools/pcb/kicad-container.sh tools/pcb/build_plate.sh
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../schematics/v2/mechanical"
/opt/build123d/bin/python plate.py
ls -la plate.3mf plate.stl plate-assembly.svg mockup/plate*
