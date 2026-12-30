# Tank sensor board v2: schematic

KiCad 8 project for the second revision of the water tank sensor board. The ESP32-C6-WROOM-1-N8
module (the same module the DevKitC-1 uses) now sits directly on the board. Only the BME280 module
stays on a header.

## Files

| File | What it is |
|---|---|
| `tank-sensor-v2.kicad_sch` | Schematic (A3, single sheet, six blocks A–F), KiCad 10 format |
| `tank-sensor-v2.kicad_pro` | Project file |
| `tank-sensor-v2.kicad_pcb` | Board, 100 × 82 mm, 2 layers. Placed and routed by script: `tools/pcb/route_board.sh` rebuilds it from the schematic |
| `tank-sensor-v2.kicad_dru` | Custom DRC rule: 0.15 mm between the fine-pitch pads of U1 and U3 |
| `mechanical/` | Enclosure measurements, floor plan, 3D-printed mounting plate (`plate.py`, `plate.3mf`, `plate.stl`), and (generated, not committed) mock-up STEP and 1:1 PDF |
| `tank_v2.kicad_sym` + `sym-lib-table` | Project symbol library for the new parts |
| `tank_v2.pretty/` + `fp-lib-table` | Project footprints: SW3 toggle switch (not used on this board) and the ESP32-C6-WROOM-1 module (see its README for sources) |
| `3dmodels/` | 3D models not in the KiCad library, stored as compressed STEP (`.stpZ`) |
| `lcsc-parts.csv` | LCSC/MPN choices, applied to the schematic with `tools/pcb/set_fields.py` |
| `BOM-JLCPCB.csv` | Grouped BOM with LCSC numbers, JLC Basic/Extended status and stock |
| `jlc-footprints.json` | Pad positions of JLC's library footprints, used to convert part rotations for assembly |
| `../../fab/v2/` | Files for ordering from JLCPCB; start with `ORDER-NOTES.md` |
| `reports/` | ERC and DRC reports, board renders (3D and copper, both sides), and the SW3 footprint vs. datasheet comparison |
| `preview.png` | Rendered preview of the sheet |

The tools for checking and building this project are in `tools/pcb/`. They run in a
container, so you only need podman or docker (see `tools/pcb/README.md`).

## Power switching and wiring

- **SW3** is a 2-pole master switch. Pole A breaks the battery and pole B breaks the solar panel,
  so one flick isolates the whole system. It's off for wiring, first start-up and maintenance.
  It's mounted in the enclosure wall (fit its waterproof boot) and wired to the 4-way terminal
  block J8: lug 2 → J8.1, lug 1 → J8.2, lug 5 → J8.3, lug 4 → J8.4. Use at least 0.5 mm²
  wire, because the battery current runs through it.
- **The charger is wired through the board.** Its battery terminals go to J6 (the VBAT side of
  SW3/Q1), not straight to the battery. With SW3 off:
  - the battery is fully disconnected, and even the charger's ~1.8 mA idle stops
  - the charger never sees a panel without a battery, which many charge controllers dislike
- **Q1 (reverse-polarity FET)** also protects the charger now. It conducts in both directions
  once on, so charge current flows through it.
- **PV- passes straight from J7 to J6** and is never tied to GND, in case the SDLA12TA switches
  the panel's negative side.
- **F1 now carries the charge current as well.** 1 A is fine up to ~0.75 A of charge current;
  fit 2 A if the panel turns out to deliver more.
- **Start-up order:** SW3 off → connect battery, panel and sensor → SW3 on.

## Sensor cable and vent tube

The vent tube must end somewhere open to the outside air, through a breathable membrane, and stay
dry. If it ends in a sealed space, the trapped air acts as the reference instead of the
atmosphere, and the level reading drifts:
- **Temperature:** about 35 mm of water per °C (101.3 kPa / 293 K ≈ 0.35 kPa per °C). A day/night
  swing of 15–20 °C becomes 0.5–0.7 m of fake level change.
- **Weather:** normal barometric changes of ±2–3 kPa add another ±0.2–0.3 m.

So a plain sealed connector on the sensor cable won't work, and there's no need for a small PCB
either. Options:

1. **Pluggable (recommended if you want a plug):** end the sensor cable in a small IP65 junction
   box near the tank. Fit it with a screw-in breathable vent (pressure-compensation element) and a
   desiccant sachet. Inside:
   - the vent tube ends in the box, pointing down, never kinked or sealed
   - the two wires go to a terminal block
   - a short 2-core cable with an M12 A-coded plug runs from the box to an M12 panel socket on the
     main enclosure
   - short leads from that socket go to J2
2. **Simplest:** bring the sensor cable into the main enclosure through a cable gland, end the
   vent tube inside, and fit the main enclosure with a breathable vent. That vent is worth having
   anyway, so the BME280 reads true outside pressure and condensation is reduced.

Either way, seal the cable jacket in its gland so water can't wick along the cable into the tube.

## What changed from v1

- **MCU:** DevKitC-1 replaced by an ESP32-C6-WROOM-1-N8 module on the board, so firmware, flash
  size and GPIOs are unchanged. This removes the DevKit's LEDs, LDO and USB-serial chip, which draw
  current around the clock.
- **Programming:** a USB-C socket is wired straight to the C6's built-in USB Serial/JTAG (GPIO12/13),
  with USBLC6 ESD protection, so `espflash` works over USB. The board also has BOOT and RESET buttons
  and a 3-pin UART header (J4) as a fallback.
- **Strapping and reset:** EN uses Espressif's 10k/1µF RC. GPIO8 and GPIO15 are pulled up (download
  boot needs GPIO8 high; GPIO15 has no internal pull).
- **3.3 V:** a TPS62933 buck (3.8–30 V input, 3 A, 12 µA idle) replaces the TSR 1-2450.
- **USB power:** USB can power the board through JP2 + D3, for bench use without a battery. Leave
  JP2 off in the field: D3's reverse leakage would drain the battery.
- **Sensor switch:** relay K1 + BS170 replaced by a P-MOSFET high-side switch (Q2), driven by Q3 from GPIO18.
- **24 V boost:** the XL6009 module is replaced by an MT3608 on the board (24.0 V). Q2 sits in front
  of it, because a disabled boost converter still passes its input to the output.
- **Removed:** the 24 V LED.
- **Analog:** ADS1115 and the shunt are on the board. The battery divider is on the switched rail,
  so it draws nothing between readings.
- **Protection:** a battery fuse (F1), reverse-polarity FET (Q1), a PTC and TVS on the sensor cable
  (F2, D2), and an ADC input resistor (R15).

## Key values (calculated)

- 3.3 V rail: 0.8 V × (1 + 31.6k/10k) = 3.33 V at 500 kHz (RT open). EN is left open: it has an
  internal pull-up and is rated to 5.5 V maximum, so it must not be tied to VIN.
- Sensor supply: 0.6 V × (1 + 390k/10k) = 24.0 V; the sensor sees 21.3 V or more at 20 mA.
- A1 loop: 0.52 V at 4 mA, 1.56 V when the 2.5 m tank is full, clipping at 3.67 m.
- A2: 24 V → 1.86 V. A3: 14.8 V battery → 1.97 V. Both are within the ±2.048 V range.
- Energy estimate: about 0.86 Wh/day. The board itself uses only about 0.013 Wh/day while asleep.
  The SDLA12TA charger's quoted 1.8 mA idle (about 0.54 Wh/day) is now the biggest single load.

## Validation status (2026-12-10)

- **ERC:** 0 errors, 0 warnings in KiCad 10.0.8 (`reports/erc.json`). The sheet was moved
  onto the 1.27 mm grid and upgraded to the KiCad 10 format; a netlist diff confirmed
  that connectivity didn't change (72 parts, 34 connected nets).
- **Footprints:** all assigned footprints exist, and every symbol's pin numbers match its
  footprint's pads (`tools/pcb/pincheck.py`). The USB-C shield pin was renumbered `SH` to
  match the HRO footprint.
- **SW3:** panel-mounted in the enclosure wall, so it's marked "not on board" and J8 takes its
  wires. Its footprint (drawn from the Yuen Fung MT-0-202 drawing) stays in `tank_v2.pretty`
  in case a later board mounts it directly. Check which lever position is ON with a meter
  before wiring it.
- **LCSC numbers:** every part has one. Watch the stock of R14 (130 Ω 0.1 %, only a few
  dozen left) and SW3.
- **Still to tidy in the editor:** some reference/value texts overlap labels
  (select all → Autoplace Fields).

## Board layout

DRC, including schematic parity, is clean: 0 errors, 0 warnings, 0 unconnected (`reports/drc.rpt`).
The bottom layer is almost entirely ground. The rules the layout follows:

- Put the module's antenna end at the board edge, with no copper (any layer) under the antenna keep-out.
- Keep the USB D+/D- pair short and routed together, with U5 close to J5.
- Keep U1's VIN cap, the bootstrap cap and L1 tight to U1, and the same for U2's loop.
- Mount the BME280 at the board edge, away from U1/U2, ideally with a slot cut in the board.

## Firmware changes this board relies on

1. Add a timeout to `wait_for_pressure_sensor_voltage_to_stabilize`.
2. Read A1 first and switch GPIO18 off if it reads above 2.9 V (more than 22 mA). A shorted sensor
   cable puts about 4 W into R14 until F2 trips.
3. Below about 11.8 V battery, sleep for an hour instead of a minute.
4. Use `Duration::from_millis` for the sub-second delays.
5. USB disappears while the chip is in deep sleep. To flash a sleeping board, hold BOOT and tap RESET.
