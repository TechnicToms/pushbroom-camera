# Ordering the parts for the first panel

The order list is `hardware/line-sensor/order.csv`, one row per orderable part for the whole panel (focal plane board and controller). It was built from the schematic netlist (`kicad-cli sch export netlist --format kicadxml`) on 2026-12-04, so the references and counts are those of the schematic at that time. If the schematic changes, compare the counts again before ordering.

## Columns

| Column | Meaning |
| --- | --- |
| group | ICs, Discretes, Resistors, Capacitors, Other passives, Connectors, Off-board |
| board | focal, controller or both |
| references | schematic references, ranges like U101-U104 |
| qty_panel | parts placed on one panel |
| qty_order | parts to order, with spares (rule below) |
| value | schematic value |
| package, footprint | package and the KiCad footprint it lands on |
| specification | what to look for, for passives dielectric, voltage and tolerance |
| manufacturer, mpn | exact orderable code where one was checked |
| distributor, distributor_pn | LCSC, Mouser, DigiKey, Farnell or RS, only where the number was checked |
| notes | reasons, package traps, open points |

The board part of the list has 62 rows with 664 placed parts, 1077 parts with spares. Three more rows cover items that are not on the board (IDC sockets, ribbon cable, paste stencil).

Generic 0603, 0805 and 1206 resistors and capacitors have a specification but no part number. Any part that meets it will do, so they can come from whatever distributor carries the ICs. All resistors are 1 % thick film unless the row says 0.1 % thin film.

## Spares rule

| Kind | Spares | Example |
| --- | --- | --- |
| ICs and modules | +1 when one is fitted, +2 for 2 to 19, +10 % rounded up for 20 or more | ADG1212 32 to 36, MUX36S16 9 to 11 |
| Photodiodes and JFETs | +25 %, rounded up to a multiple of 10 | 128 to 160 each |
| Small passives and the LED | +10 % plus 5, rounded up to a multiple of 10 | 220k 128 to 150, a single 0603 to 10 |
| Larger passives, diodes, inductor, PTC, crystal, polymer capacitor | +2 | |
| Connectors, switches, trimmer | +1 | |
| Test points | +5 | |

The photodiodes and JFETs get the largest margin. The first channel is the measurement board, so parts there may be swapped, and the SST4117 spread in IDSS may make it worth sorting a few. 0603 parts get lost under tweezers and hot air, and they cost almost nothing.

## Not ordered

The mounting holes H1 to H6 and the mouse bites MB1 to MB3 exist only in the PCB. JP1 is a solder jumper made of copper. The panel has no fiducials. The Keystone 5015 test points (TP1 to TP7, T1001 to T1007, T1201) are listed because their footprint is a real part. Left empty, their pads still work as probe points.

## Cable between the boards

J2 and J1401 are 2 x 13 IDC box headers (26 pins). The cable is plain 26-way grey flat cable at 1.27 mm pitch with an IDC socket at each end, at most 0.4 m long. No special cable with ground wires is needed, the pinout already interleaves them. Every channel CH1 to CH8 sits on an odd pin with a ground pin next to it, RST and the four address lines follow on pins 17 to 22, and pins 23 to 26 are ground again. Order 1 m of cable and four sockets, which allows a second try at crimping. The sockets can be pressed in a vice with two flat jaws.

## Paste stencil

The stencil comes with the PCB order at JLCPCB (top side, frameless is enough for hand printing). All parts sit on the top side except J1 (12 V terminal) and J2 (ribbon header) of the focal plane board. Both have large pads and are soldered with the iron after reflow, so a bottom stencil is not needed.

## Open points

- **R1006 in 0.1 %.** The schematic gave R1006 (R2 of the 5V3_REF divider) as 100k 1 %. The TPS7A49 output tolerance is −0.8 % to +2.3 %. A 1 % R2 next to the 0.1 % R1 changes the ratio R1/R2 by up to 1.1 %, which moves the output by 1.1 % × 352/452 = 0.86 %, about 46 mV. The worst case is then 5.27 to 5.53 V, outside the REF6050 input window of 5.3 to 5.5 V. With both resistors 0.1 % the range is 5.30 to 5.49 V. The CSV orders R1006 as 0.1 %, and the schematic field was changed to match (2026-12-04).
- **Ribbon header J2, J1401 not verified.** The footprint was drawn from the Amphenol T821M114A1S100CEU-B (14-pin) datasheet. The 26-pin code T821M126A1S100CEU-B appears at findchips, but no datasheet or distributor number was found. Check its pad layout against the footprint, or choose another SMD box header with the same land pattern.
- **SMD pin headers J1102, J1201, J1402, J1203.** No part number chosen. The 1 x N footprints are the KiCad style with alternating legs and pin 1 to the left, the 2 x 6 is a plain dual-row SMD header. Compare the pad drawing of whatever header is chosen.
- **LED D1201.** Generic 0603, colour free.
- **Generic passives.** No part numbers by intent, see above.
- **Ribbon cable.** 3M 3365/26 is listed, but it is marked discontinued at DigiKey and no distributor number was checked. Any 26-way 1.27 mm flat cable works.
- **ADG1212 order code.** `docs/footprints.md` says ADG1212YCPZ. The LFCSP is sold as ADG1212YCPZ-REEL7 (cut tape at the distributors), this code is in the CSV.
- **Schematic descriptions that differ from the footprint.** The LDO output capacitors (C13, C17, C21, C1012, C1016, C1020) say 0805 but have a 1206 footprint. C1107 says 1206 but has a 1210 footprint. F1 and F1001 say 1206 but have an 1812 footprint. The CSV follows the footprints. The descriptions are worth fixing in the schematic.
- **Polymer capacitor C1, C1001.** Panasonic 25SVPF47M is 6.3 x 5.9 mm, the footprint is the Nichicon 6.3 x 5.8 mm land pattern. Compare the base plate drawing before ordering.
- **12 V terminal J1, J1001.** The KiCad footprint refers to Phoenix article 1814702 (white housing), which Farnell lists as no longer made. The CSV has 1771091 (PTSM 0,5/ 2-2,5-V SMD R44, same series). Check its drawing against the footprint.
- **Distributors.** LCSC has most ICs, but not the MUX36S16 in the 5 x 5 mm RTV package (only the 4 x 4 mm RSN and the TSSOP, neither fits) and not the SST4117. DigiKey carries the MUX36S16IRTVR, the SST4117 and the SMA jack, so one DigiKey order plus one LCSC order covers everything. LCSC stock of the REF6050 and the TPS62933F was very low when checked. Lead times at TI distributors were 6 to 18 weeks for several parts, check stock before committing to a date.
- **TEMD7000X01** is MSL 3. Bake it before reflow if the bag has been open longer than its floor life.
