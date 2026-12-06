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
| manufacturer, mpn | exact orderable code, for the generic passives the part chosen for the order |
| buy_from | DigiKey, LCSC or JLCPCB, the shop this line is bought at |
| buy_qty | quantity for the cart, qty_order raised to the LCSC minimum where needed |
| unit_price, currency | price per piece at buy_qty, EUR at digikey.de, USD at LCSC, without VAT (2026-12-04) |
| digikey_pn, lcsc_pn | distributor numbers at both shops where listed, so a line can move when stock changes |
| notes | reasons, package traps, stock at the time of checking |

The board part of the list has 61 rows with 664 placed parts, 1067 parts with spares. Three more rows cover items that are not on the board (IDC sockets, ribbon cable, paste stencil).

Generic 0603, 0805 and 1206 resistors and capacitors have a specification and a chosen part (Yageo RC0603FR for the 1 % resistors, Yageo, Samsung, Murata and Taiyo Yuden MLCCs) that both shops listed. Any part that meets the specification will do if one runs out. All resistors are 1 % thick film unless the row says 0.1 % thin film.

## Where to order

Two shops cover everything, checked on 2026-12-04 (Mouser could not be checked, its pages did not load).

| Shop | Lines | Total | Why |
| --- | --- | --- | --- |
| DigiKey (digikey.de) | 32 | about 722 EUR | the only stock of the SST4117 (358 EUR for 160), the MUX36S16 in the 5 x 5 mm package, enough ADG1212 (LCSC had 24 of 36) and the ADS8860. Also the connectors, the 0.1 % 35.2k and the parts LCSC lacks |
| LCSC (lcsc.com) | 31 | about 129 USD | the XAL4020 inductor (gone at DigiKey) and the parts DigiKey had on backorder (OPA320, TPS7A2033, 0.2 A PTC, several resistors), and everything that is clearly cheaper there. The same lines at DigiKey would cost about 187 EUR |
| JLCPCB | 1 | with the boards | paste stencil |

LCSC ships together with a JLCPCB order (one parcel, choose the combined shipping), so the second shop adds almost no shipping. DigiKey ships free above about 60 USD. Both totals are without VAT. Import VAT is due on both parcels, at DigiKey depending on whether the checkout shows duties included.

`python3 scripts/order_split.py` (in `hardware/line-sensor`) writes `order_digikey.csv` and `order_lcsc.csv` from the list, ready for the DigiKey BOM upload and the LCSC BOM tool, and prints the totals. Move a line by changing its buy_from (both numbers are in the list) and run it again. Check the stock in both carts before paying, several lines were close to running out (see the notes).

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

- **Protection parts added 2026-12-06** (`docs/protection.md`). New lines for the USBLC6-2SC6, the 0805L010 PTC and the 4.7k resistors have no price yet and are left out of the totals of `order_split.py`. Check stock and price in the carts. The 75 Ω and 100 Ω lines are gone, those resistors are now 1k (R8 to R11, R901 to R908) and 4.7k (R1104). The turntable header got three 1k and a 10k.
- **5V3_REF divider, R1005 and R1006 both 0.1 %.** A 1 % R2 next to the 0.1 % R1 changes the ratio by up to 1.1 %, which moves the output by 1.1 % × 3.52/4.52 = 0.86 %, about 46 mV, and the worst case 5.27 to 5.53 V leaves the REF6050 input window of 5.3 to 5.5 V. With both 0.1 % the range is 5.30 to 5.49 V. The divider was 352k over 100k first. No 352k 0.1 % 0603 was stocked at DigiKey or LCSC (2026-12-04), so it is now 35.2k over 10k, the same ratio, and R1006 shares the 10k 0.1 % line with R1102 and R1103 (schematic and board changed 2026-12-04).
- **Ribbon header J2, J1401.** The footprint was drawn from the Amphenol T821 series, whose 26-pin SMD part is not stocked anywhere. The list takes the 3M D2526-6V0C-AR-WE (DigiKey). Its pads are 5.08 x 1.27 mm with the rows 6.86 mm apart, the footprint has 5.0 x 1.02 mm at 7.6 mm, so each lead still lands about 4.7 mm on its pad. Compare with the 3M drawing, or adapt the footprint before the PCB order.
- **SMD pin headers J1102, J1201, J1402, J1203.** Samtec TSM from DigiKey. The single-row TSM ...-SV has the leg of pin 1 on the right, the footprints are Pin1Left. The 1 x 3 fits turned around (odd count). For the 1 x 4 and 1 x 6 the list orders the 5-pin and 7-pin and the extra pin 1 gets snipped off, which leaves the leg pattern of the footprint. The 2 x 6 is dual row and fits as is. The DigiKey numbers of the 5-pin and 7-pin came from a search, check them in the cart.
- **LED D1201.** Lite-On LTST-C191KGKT (green) in the list, any 0603 LED works.
- **Ribbon cable.** 3M 3365/26 is discontinued. The list takes 1 m of Ckmtw 26-way 1.27 mm cable from LCSC, its colour and gauge come from the LCSC category listing. Any 26-way 1.27 mm flat cable works.
- **ADG1212 order code.** `docs/footprints.md` says ADG1212YCPZ. The LFCSP is sold as ADG1212YCPZ-REEL7 (cut tape at the distributors), this code is in the CSV.
- **Schematic descriptions that differ from the footprint.** The LDO output capacitors (C13, C17, C21, C1012, C1016, C1020) say 0805 but have a 1206 footprint. C1107 says 1206 but has a 1210 footprint. F1 and F1001 say 1206 but have an 1812 footprint. The CSV follows the footprints. The descriptions are worth fixing in the schematic.
- **Polymer capacitor C1, C1001.** Panasonic 25SVPF47M is 6.3 x 5.9 mm, the footprint is the Nichicon 6.3 x 5.8 mm land pattern. Compare the base plate drawing before ordering.
- **12 V terminal J1, J1001.** The KiCad footprint refers to Phoenix article 1814702 (white housing), which Farnell lists as no longer made. The CSV has 1771091 (PTSM 0,5/ 2-2,5-V SMD R44, same series), DigiKey stocks it. Check its drawing against the footprint.
- **Stock.** Several lines had little stock or were on backorder at one shop on 2026-12-04 (REF6050 7 at LCSC, 22 uF 30 at LCSC, 2 x 6 header 27 at DigiKey, OPA320 and TPS7A2033 out at DigiKey). The notes name the fallback at the other shop. Lead times at TI were 6 to 26 weeks, so order soon once the boards are final.
- **TEMD7000X01** is MSL 3. Bake it before reflow if the bag has been open longer than its floor life.
