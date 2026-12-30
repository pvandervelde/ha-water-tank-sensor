# PCB tools

Scripts for checking and building the KiCad projects in `schematics/`. Everything runs
in a container, so the only thing you need on your machine is **podman** or **docker**.

## The toolchain container

`kicad-container.sh` runs any command in an image built from
`.devcontainer/hardware/Dockerfile`:

- the official `kicad/kicad:10.0.8-full` image: `kicad-cli`, the `pcbnew` Python module,
  and the KiCad symbol, footprint and 3D libraries
- build123d 0.15.0 for the 3D-printed enclosure plate, in its own Python environment
  (`/opt/build123d/bin/python`)
- Freerouting 2.6.0 on OpenJDK 25, as the `freerouting` command (headless, analytics off)

```sh
tools/pcb/kicad-container.sh kicad-cli version
tools/pcb/kicad-container.sh                      # interactive shell
```

The repository is mounted at `/work`, and commands run in the directory you call the
script from. The first run builds the image, which takes a few minutes and about 6 GB of
disk. The image is rebuilt automatically when the Dockerfile changes. Podman is used if
both engines are installed; set `CONTAINER_ENGINE=docker` to override.

In VS Code you can instead use **Dev Containers: Reopen in Container** and pick
*Hardware (KiCad + Freerouting)*. The devcontainer config is set up for rootless podman;
remove the `runArgs` line when using Docker.

The KiCad GUI isn't in the container. Use a local KiCad 10 install (for example the
`org.kicad.KiCad` flatpak) to view and edit the files.

## Scripts

| Script | What it does |
|---|---|
| `netlist.py` | `show` lists the components and nets of a netlist; `diff` compares the connectivity of two netlists and ignores net names and ordering. Use it to prove that an edit didn't change connectivity. |
| `pincheck.py` | Checks that every footprint in a schematic exists and that the symbol pin numbers match the footprint pad numbers. `--pins U1,U2` prints the full pin/pad table. |
| `make_sw3_footprint.py` | Generates the SW3 toggle-switch footprint from the datasheet dimensions. Run `kicad-cli fp upgrade tank_v2.pretty` afterwards so the file is in the same format as the committed one. |
| `snap_schematic.py` | Moves a generated, one-item-per-line schematic onto KiCad's 1.27 mm grid (already done for v2; kept so the step can be repeated). |
| `set_fields.py` | Sets symbol fields such as `LCSC` and `MPN` from a CSV (`schematics/v2/lcsc-parts.csv`). Refuses to overwrite an existing value unless you pass `--force`. |
| `jlc_lookup.py` | Searches the JLCPCB parts library and shows Basic/Extended status and live stock. Runs on the host; needs network access. |
| `enclosure_plan.py` | Draws the enclosure floor plan (bosses, screw posts, PCB, battery, charger) as an SVG, from the measurements in `schematics/v2/mechanical/enclosure.md`. |
| `build_board.py` | Builds the unrouted board from the schematic netlist: outline, mounting holes, BME280 slot, antenna keep-out, net classes and design rules, footprints with their placement (the `PLACEMENT` table), connector labels and reference text. Refuses to overwrite a board that already has tracks unless you pass `--force`. |
| `route_board.sh` | Rebuilds the finished board from the schematic: `build_board.py`, then the hand-routed nets in `route_board.py`, then Freerouting for the rest, ground pours, stitching vias and DRC. Takes about 15 seconds. **It overwrites `tank-sensor-v2.kicad_pcb`**, so edits made in the KiCad editor are lost; put changes in the scripts instead. |
| `via_check.py` | Lists vias that touch an SMD pad or sit under the USB socket, which DRC doesn't check. |
| `render_copper.sh` | Renders both sides of a routed board: copper and silkscreen SVGs, and 3D PNGs. |
| `make_fab.sh` | Builds the JLCPCB package in `fab/v2/`: Gerbers, drills, BOM and placement files, schematic PDF and 3D render. Stops if DRC finds anything. |
| `check_fab.py` | Checks the exported layers and drill counts against the board (run by `make_fab.sh`). |
| `make_cpl.py` | Writes the placement file, converting rotations and centres by matching KiCad's pads to JLC's (run by `make_fab.sh`). |
| `jlc_footprints.py` | Saves the pad positions of JLC's library footprints to `schematics/v2/jlc-footprints.json`. Runs on the host; needed only when a part changes. |
| `check_board.sh` | For the placement stage only (refuses to run once the board has tracks). Runs `build_board.py`, DRC and `render_board.sh` in one go. |
| `build_plate.sh` | Builds the enclosure plate (`schematics/v2/mechanical/plate.py`, build123d): 3MF and STL, a thin test plate, STEP files and drawings. Run it through the container. |
| `render_board.sh` | Renders a board to a 2D placement SVG and a 3D top view PNG. |
| `drc_summary.py` | Summarises a `kicad-cli pcb drc --format json` report by type. |
| `make_bom.py` | Builds the annotated BOM (with live stock) or the JLC upload BOM from a kicad-cli BOM export. |

## Common commands

Run these from `schematics/v2`, through the container:

```sh
K=../../tools/pcb/kicad-container.sh

# ERC
$K kicad-cli sch erc --severity-all --format json -o reports/erc.json tank-sensor-v2.kicad_sch

# Netlist, then check that an edit didn't change connectivity
$K kicad-cli sch export netlist -o /tmp/after.net tank-sensor-v2.kicad_sch
$K python3 ../../tools/pcb/netlist.py diff before.net after.net

# Footprint and pin check
$K python3 ../../tools/pcb/pincheck.py tank-sensor-v2.kicad_sch \
    /usr/share/kicad/footprints tank_v2=tank_v2.pretty

# Annotated BOM with live JLC stock (the lookup runs on the host)
$K kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,MPN,Description,${DNP}' \
    --group-by '' -o parts.csv tank-sensor-v2.kicad_sch
python3 ../../tools/pcb/make_bom.py parts.csv notes BOM-JLCPCB.csv

# Board: rebuild and route (overwrites the board), check, render, mock-up files
$K ../../tools/pcb/route_board.sh
$K python3 ../../tools/pcb/via_check.py tank-sensor-v2.kicad_pcb
$K ../../tools/pcb/render_copper.sh tank-sensor-v2.kicad_pcb renders

# JLCPCB package, into fab/v2
$K ../../tools/pcb/make_fab.sh
$K kicad-cli pcb drc --severity-all --schematic-parity --format json -o /tmp/drc.json tank-sensor-v2.kicad_pcb
$K python3 ../../tools/pcb/drc_summary.py /tmp/drc.json
$K ../../tools/pcb/render_board.sh tank-sensor-v2.kicad_pcb renders
$K kicad-cli pcb export step --subst-models --force -o mechanical/mockup/tank-sensor-v2.step tank-sensor-v2.kicad_pcb
$K kicad-cli pcb export pdf --mode-single --layers Edge.Cuts,F.Fab,F.Courtyard,F.Silkscreen,User.Drawings \
    --black-and-white -o mechanical/mockup/outline-1to1.pdf tank-sensor-v2.kicad_pcb
```

**Custom DRC rules** are in `schematics/v2/tank-sensor-v2.kicad_dru`. Every value needs a unit
(`0.15mm`, not `0.15`): kicad-cli silently ignores a rules file it can't parse, so check that
a change shows up in the DRC report.
