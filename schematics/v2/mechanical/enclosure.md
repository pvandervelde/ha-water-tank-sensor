# Enclosure

White IP65-style plastic box with a gasketed lid, 230 × 150 × 85 mm outside. Measured by hand
on 2026-12-27; check these against the 3D-printed mock-up before ordering boards.

Coordinates: mm, origin at the centre of the inside of the box, +x to the right, +y towards
the top end wall. The **cable wall** (the narrow side with the cable openings) is at −y.
The box is symmetric about both centre lines.

| Item | Value |
|---|---|
| Inside length × width | 223 × 144 |
| Wall thickness | about 3 |
| Floor bosses | Ø6, 6 high, Ø3 hole, centre about 8 from the inner wall |
| Bosses on each long wall | x = ±63.5; y = ±29.75, about ±55, ±78.25 (±29.75 and ±78.25 corrected from the full-size print) |
| Bosses on each end wall | y = ±103.5; x = −35, 0, +35 |
| Middle lid-screw posts | at y = 0 on both long walls: 10 deep, 14 wide, R2 fillet to the wall |
| Corner lid-screw posts | 20 along the end wall × 10 along the long wall |
| Inside depth | base 64 + lid 14 = 78 from the floor to the inside of the lid |
| Cable openings | two, Ø19, in the cable wall at x = ±40 |
| Battery | 98 × 43 × 52 (L × W × H), spade terminals on top |
| Charger (SDLA12TA) | 46 × 20; Ø2 hole in each corner, 2 from both edges (42 × 16 pattern) |

## Layout

A 3D-printed plate (`plate.py`; print `plate.3mf` or `plate.stl`) sits on the bosses and holds
everything (`plate-assembly.svg` shows it assembled):

- **Plate:** 140 × 219 × 3 mm (2 mm gap to the walls), notched around the lid-screw posts and
  the cable glands. Eight screws into the long-wall bosses at y = ±29.75 and ±78.25, through
  Ø3.7 holes. The other bosses only support it.
- **PCB:** 100 × 82 mm in the top half (y = 16 to 98), on four 6 mm standoffs with M3 screws.
  Hole pattern 92 × 58 mm. The antenna is at the top edge, the terminal blocks at the bottom
  edge, with five rests under them to take the push of a screwdriver.
- **Battery:** stands on the box floor in the middle opening (98 × 43 mm), held by a 15 mm
  collar. Slots take a 20 mm hook-and-loop strap over the top. Use it: the opening stops the
  battery sliding, but when the box hangs on a wall only a strap stops it tipping out.
- **Charger:** on four 4 mm screw posts by the cable wall. The two zip-tie slots beside it are
  for its cables.
- **SW3:** in a wall of the box, wired to J8 on the PCB.

`enclosure-plan.svg` (from `tools/pcb/enclosure_plan.py`) shows the same layout.

**Screws:**
- **Plate to bosses:** no longer than 8 mm. 3 mm of plate plus a 6 mm boss leaves 9 mm before
  the screw reaches the box floor and its seal. The boss holes measure 3 mm, so an M3 screw will
  probably not grip; a 3.5 mm self-tapping screw should.
- **PCB to plate:** M3 × 8, cutting its own thread in the 2.7 mm holes. For M3 heat-set inserts
  set `STANDOFF_HOLE = 4.0`.
- **Charger to plate:** M2 × 6, cutting its own thread in the 1.7 mm holes.

**Heights above the box floor:** plate 6–9 mm, PCB top 16.6 mm, terminal blocks about 31 mm,
battery 52 mm plus terminals and wires (about 65 mm). The lid is at 78 mm.

**Printing:** as oriented, no supports, in PETG or ASA (PLA softens in a sun-heated box). It
needs a bed of at least 219 mm in one direction. Screw holes and the battery opening are modelled
0.1 mm larger than the sizes above (`FIT` in `plate.py`) to suit the printer used here, a Bambu Lab X1C.

**Test print:** `build_plate.sh` also writes `mockup/plate-test.3mf` and `.stl`, a 1.2 mm flat plate with the
same outline, openings and holes, for checking positions before printing the real one.

A 19 mm opening suits an M20 or PG13.5 cable gland directly. An M12 panel socket usually has a
PG9 or M16 thread, so it needs a reducer or a socket with a larger thread.
