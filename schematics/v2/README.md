# Tank sensor board v2: schematic

KiCad 8 project for the second revision of the water tank sensor board. The ESP32-C6-WROOM-1-N8
module (the same module the DevKitC-1 uses) now sits directly on the board. Only the BME280 module
stays on a header.

## Files

| File | What it is |
|---|---|
| `tank-sensor-v2.kicad_sch` | Schematic (A3, single sheet, six blocks A–F) |
| `tank-sensor-v2.kicad_pro` | Minimal project file; KiCad fills in defaults on first open |
| `tank_v2.kicad_sym` + `sym-lib-table` | Project symbol library for the new parts |
| `BOM-JLCPCB.csv` | Grouped BOM with LCSC numbers where they were checked |
| `preview.png` | Rendered preview of the sheet |

## Power switching and wiring

- **SW3** is a 2-pole master switch. Pole A breaks the battery and pole B breaks the solar panel,
  so one flick isolates the whole system. It's off for wiring, first start-up and maintenance.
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

## Not yet checked

- **ERC has not been run in KiCad.** Connectivity was checked by rebuilding the netlist from the file
  (72 parts, 34 nets, 0 mismatches), but please run ERC on your side.
- **SW3 footprint** (`TBD:MT-0-202_DPDT_PC_pin`) still has to be drawn from the Yuen Fung
  MT-0-202 datasheet (JLC C1788494). The same style of switch also comes in panel-mount form, if
  you'd rather mount it in the enclosure wall with a sealing boot.
- **Footprint names to confirm:**
  - `PCM_Espressif:ESP32-C6-WROOM-1` (Espressif library)
  - `Package_TO_SOT_SMD:SOT-583-8` (U1)
  - `Inductor_SMD:L_Taiyo-Yuden_NR-40xx` (L1, L2)
  - `Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A` (SW1, SW2)
  - `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` (J5)
- **LCSC numbers:** checked Dec 2026 for the module, U1–U3, U5, J5, Q1–Q3, D1–D3, F1 and F2.
  Pick the passives, inductors, buttons and terminal blocks in the JLC BOM tool.

## Layout notes for the PCB stage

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
