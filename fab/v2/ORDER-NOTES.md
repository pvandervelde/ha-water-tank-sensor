# Ordering and first power-up: tank sensor board v2

Built by `tools/pcb/make_fab.sh` on 2026-12-30. Prices and stock are from that date; check them in
JLCPCB's quote.

## Files

| File | Use |
|---|---|
| `gerbers.zip` | Upload first: copper, mask, silkscreen, paste, outline and drill files |
| `bom.csv` + `cpl.csv` | Assembly with JLCPCB fitting **every** part on the board (recommended) |
| `bom-smd-only.csv` + `cpl-smd-only.csv` | The same without the nine through-hole parts, to solder those yourself |
| `rotation-check.csv` | How each part's rotation was worked out |
| `schematic.pdf`, `board-3d.png` | For reference. The 3D picture leaves out J5, L1, L2, SW1 and SW2 because KiCad has no model for them; they are in the order files |

Use a BOM and CPL from the same pair.

## Board options

| Option | Choose |
|---|---|
| Layers, size | 2 layers, 100 × 82 mm |
| Thickness, copper | 1.6 mm, 1 oz |
| Colour | Green |
| Surface finish | Lead-free HASL, or ENIG for flatter pads (U1 and U3 have 0.5 mm pitch pins) |
| Smallest hole / via | 0.3 mm / 0.6 mm |
| Order number on the board | Remove it, or let JLC choose the place |
| Assembly | Top side. Minimum 2 assembled boards |
| Assembly type | Economic if the quote allows it for these parts, otherwise Standard |

## Who fits what

| Parts | Fitted by |
|---|---|
| 57 surface-mount parts, including the ESP32 module and USB-C socket J5 | JLCPCB, always |
| 9 through-hole parts: terminal blocks J1, J2, J6, J7, J8; BME280 socket J3; headers J4 and JP2; light sensor R18 | JLCPCB with `bom.csv`, or you with `bom-smd-only.csv` (27 joints, all easy) |
| BME280 module | You: plugs into J3. Check the pin order against the schematic first |
| SW3 power switch (LCSC C1788494) | You: buy separately, mount in the enclosure wall, solder four wires to its lugs and screw them into J8 |
| Jumper cap for JP2 | You: any 2.54 mm jumper, only for running from USB on the bench |
| Battery, charger, solar panel, pressure sensor | You: screw terminals, no soldering on the board |

## Check in JLCPCB's preview before paying

- **Rotation:** pin 1 marks and diode bands must match the silkscreen. Eleven parts had their angle
  converted to JLC's: Q1, Q2, Q3, U1, U2, U3, U5, J3, J4, JP2, R18. Look at those first, then
  J5 (position), U4, and diodes D1, D2 and D3.
- **R14** (C2089099, 130 Ω 0.1 %): only 25 in stock. The listed alternative C870407 had 6. Any
  130 Ω 0.1 % 1206 resistor rated 1/4 W works; reserve it early if you don't order soon.

## First power-up

Do these in order and stop at the first wrong reading. Until step 6, leave the pressure sensor,
charger and panel disconnected.

1. **Before power:** look for solder bridges at U1, U3 and J5. Measure resistance from TP1 to TP6
   (GND) and TP5 to TP6: neither should be a short.
2. **Power on:** JP2 off. Fit SW3, or link J8 pin 1 to pin 2. Connect a bench supply to J1 at
   12 V, limited to 300 mA. Expect about 12 V on TP1 and **3.33 V on TP5**.
3. **Flash the firmware** over USB-C. If the board isn't found, hold BOOT and tap RESET.
4. **Sleep current:** measure in series with J1 while the board sleeps. The calculated value is
   about 45 µA. Disconnect USB first.
5. **Sensor supply:** with GPIO18 high, expect about 12 V on TP2 and **24.0 V on TP3**. With GPIO18
   low, both fall to 0 V.
6. **Loop check:** connect a **1.8 kΩ, 1/2 W** resistor in series with a mA meter between J2 pin 1
   (24 V) and pin 2 (SIG). Expect about 12.4 mA, and about 1.6 V on TP4.
   *Don't use 250 Ω here:* with R14 that would draw about 63 mA, above F2's 50 mA rating and
   about twice what R14 can dissipate.
7. **Connect the real parts:** SW3 off, then battery (J1), charger (J6), panel (J7) and sensor
   (J2), then SW3 on. Check polarity at every terminal first.
