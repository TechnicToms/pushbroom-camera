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
| DigiKey (digikey.de) | 31 | about 722 EUR | the only stock of the SST4117 (358 EUR for 160), the MUX36S16 in the 5 x 5 mm package, enough ADG1212 (LCSC had 24 of 36) and the ADS8860. Also the connectors, the 0.1 % 35.2k and the parts LCSC lacks |
| LCSC (lcsc.com) | 34 | about 131 USD | the XAL4020 inductor (gone at DigiKey) and the parts DigiKey had on backorder (OPA320, TPS7A2033, 0.2 A PTC, several resistors), and everything that is clearly cheaper there. The same lines at DigiKey would cost about 187 EUR |
| JLCPCB | 1 | with the boards | paste stencil |

LCSC ships together with a JLCPCB order (one parcel, choose the combined shipping), so the second shop adds almost no shipping. DigiKey ships free above about 60 USD. Both totals are without VAT. Import VAT is due on both parcels, at DigiKey depending on whether the checkout shows duties included.

`python3 scripts/order_split.py` (in `hardware/line-sensor`) writes `order_digikey.csv` and `order_lcsc.csv` from the list, ready for the DigiKey BOM upload and the LCSC BOM tool, and prints the totals. The DigiKey file also carries manufacturer and MPN, so a line without a DigiKey number can be matched by MPN in the BOM manager (choose that column when uploading). The script lists every line without a distributor number. Move a line by changing its buy_from (both numbers are in the list) and run it again. Check the stock in both carts before paying, several lines were close to running out (see the notes).

## How much to order (decided 2026-12-06)

One panel, one focal plane board and one controller, with the spares below. About 722 EUR at DigiKey and 131 USD at LCSC, 87 % of the DigiKey part is the pixel channel parts (SST4117 358 EUR, ADG1212 164 EUR, MUX36S16 101 EUR). Two alternatives were looked at and not taken:

- Parts for 2.5 focal plane boards. About 1670 EUR at DigiKey and 255 USD at LCSC, 2.3 times the single set.
- A staged order with pixel parts for 2 channels first (about 290 EUR at DigiKey), the other 6 channels after channel 1 is measured. Cheaper at first, slightly more in total.

A cheaper JFET (onsemi MMBFJ201, about 0.15 EUR, same SOT-23 pinout D 1, S 2, G 3) would save about 330 EUR per board, but needs the follower bias simulated again (IDSS 0.2 to 1 mA, VGS(off) down to −1.5 V). Worth revisiting for a second board after channel 1 is measured. JLCPCB makes 5 panels anyway, so bare boards for later builds are already there.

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

## Fab outputs

`scripts/fab.sh` (in `hardware/line-sensor`) writes the Gerbers and drill files to `hardware/line-sensor/fab/` and packs `fab/line-sensor-jlcpcb.zip`, the file to upload at JLCPCB. Settings as in JLCPCB's KiCad guide (Protel extensions, no X2 and no netlist attributes, soldermask subtracted from the silkscreen, Excellon in mm with PTH and NPTH separate). The script first checks that the zone fills in the board file are current and stops if a refill would change the copper, so fill the zones (B) and save in KiCad after every board change.

| File | Content |
| --- | --- |
| .gtl, .g1, .g2, .gbl | copper F.Cu, In1.Cu, In2.Cu, B.Cu |
| .gts, .gbs | solder mask |
| .gto, .gbo | silkscreen |
| .gtp, .gbp | paste, the top one is the stencil |
| .gm1 | board outline, 182 x 110.75 mm |
| PTH.drl | 1555 vias 0.2 mm, 116 vias 0.3 mm, 12 thermal vias 0.2 mm in footprints, 4 USB-C shield slots 0.6 mm |
| NPTH.drl | 30 mouse bite holes 0.5 mm, 2 USB-C pegs 0.65 mm, 6 mounting holes 3.2 mm |

The drill maps (PDF) stay outside the zip, for checking by eye. JLCPCB shows its own render of the upload, compare it with `docs/pcb/` before paying.

**Ordered 2026-12-11 at JLCPCB**, tag `line-sensor-v0.1` (the zip in `fab/` is the uploaded file). 5 panels, FR-4 4 layers 1.6 mm, stackup JLC04161H-7628, 1 oz outer and 0.5 oz inner copper, 2 different designs as panel by customer, 182 x 110.75 mm, ENIG 1U", green with white silkscreen, plugged vias, minimum via 0.2/0.35 mm (which brings FR4 TG155 and the 4-wire Kelvin test), flying probe test, mark removed. Frameless top stencil, thickness chosen by JLCPCB.

## Paste stencil

The stencil comes with the PCB order at JLCPCB (top side, frameless is enough for hand printing). All parts sit on the top side except J1 (12 V terminal) and J2 (ribbon header) of the focal plane board. Both have large pads and are soldered with the iron after reflow, so a bottom stencil is not needed.

## Pre-order review (2026-12-06)

Three independent checks before the order: the controller schematic and the focal plane schematic pin by pin against the manufacturers' data sheets, and every row of order.csv against its footprint. No wiring, pin number or polarity error was found, all 8 channels are wired identically. Changed on the board after the review:

| Item | Problem | Change |
| --- | --- | --- |
| J1402 turntable header | the 5-pin Samtec with pin 1 snipped keeps a leftover body block, which hit the H6 screw at one end and a J1201 pad at the other | footprint changed to Pin1Right, order the 4-pin TSM-104-01-T-SV directly |
| C1107 at the REF6050 output | the REF6050 needs 5 to 100 mΩ ESR at 47 µF (SBOS708C Fig. 8-5), the X5R ceramic has a few mΩ and about 28 µF at 5 V, so the reference could oscillate | KEMET T520B476M006ATE070 polymer tantalum (47 µF, 6.3 V, 70 mΩ), its B case (3528) lands on the 1210 pads. Polarized, the footprint got a silk bar at pad 1 (+) |
| C1021, soft start of C_10V5 | the enable pin of the top mux sits on C_3V3 (up after 4.8 ms) while its supply C_10V5 took 14 ms, so EN was above VDD for about 10 ms at every power-up | 10 nF to 1 nF, C_10V5 is up in 1.4 ms |
| R1005, 5V3_REF divider | 5.356 V could fall to 5.28 V with the TPS7A49 output accuracy (±1.5 %), below the REF6050 minimum of 5.3 V | 35.2k to 35.7k 0.1 %, 5.415 V, 5.33 to 5.50 V |
| R1406 to R1413 | with the 1k at the buffer outputs the 100k pull-downs formed a 0.990 divider that the VREF/2 gain check does not see | 1M, divider 0.999 |
| Descriptions | C13, C17, C21, C1012, C1016, C1020 said 0805, C1107 said 1206, F1 and F1001 said 1206, J1 and J1001 said screw terminal | corrected |

Notes for assembly and bring-up that need no board change:

- J1102 (7-pin Samtec, pin 1 snipped) goes in with the leftover body block at the pad 6 end. At the pad 1 end it lands on R1104.
- C1107 is polarized, + is pad 1 (silk bar, towards the REF6050).
- XAL4020: the marked start lead goes to pad 1 (SW, the high dv/dt side, Coilcraft).
- TEMD7000X01: no clear top marking, the cathode faces the sprocket holes in the tape (doc 81951 p. 5).
- Set VRST to about 3.0 to 3.1 V and run the lab supply at about 13 V (docs/power-design.md).
- Run the TMC2209 driver logic (VIO) from 3.3 V. The RP2040 pull-down during boot and the 10k pull-up leave MOT_EN at 2.76 V, enough for 3.3 V logic (VIH 0.7 x VIO) but not for 5 V.
- Firmware details are in docs/firmware-plan.md (ESP reset timing, UART pull-up, ADS8860 interface mode).

**Photodiode dark current, the largest open question.** The TEMD7000X01 data sheet gives 1 nA typical and 3 nA maximum reverse dark current at 10 V and 25 °C (doc 81951, Basic Characteristics and Fig. 1), about 500 times the 2 pA in the pixel simulations. 1 nA on the 3.7 pF sense node fills the 3.3 V well in about 12 ms, shorter than the planned 18.8 ms integration, and it is 4 times the expected 250 pA indoor signal. At about 3 V reverse bias it will be lower, perhaps half, the data sheet gives no value. The board works either way, integration time is a firmware setting from 1 ms upward. Indoors the camera may need integration times of a few ms with the dark current as a large offset that has to be subtracted with dark frames at the same temperature (the data sheet curve rises about 10 times per 27 °C). Measure it on the first channel in probe mode, as the slope of the sense node in the dark.

## Second check (2026-12-07)

Run again before ordering, on the board as committed after the review above.

- ERC 0 violations. DRC 0 unconnected items, schematic parity 0. What remains are 8 starved thermals (ground pads of the channel muxes, still connected by tracks) and 4 silk warnings (ESP32 module outline over the board edge, J1 and J1001 outlines over their hold-down pads).
- order.csv against the netlist, all 675 orderable parts have exactly one row with the right value and footprint, quantities match. JP1 is copper only.
- Mounting holes H1 to H4 match BOARD_HOLES in body_std.scad, H5 and H6 match the controller inserts of the back wall, the photodiode rows sit at ±1.725 mm about the optical axis.
- JLCPCB limits, smallest track 0.15 mm, clearance 0.1 mm, vias 0.2/0.45 mm, mouse bite holes 0.5 mm NPTH, silk text at least 0.8 mm high. About 2500 footprint outline lines are 0.12 mm wide, below the recommended 0.15 mm, they print thin.
- Every exposed pad has divided paste apertures. The 0.2 mm vias in the pads of the ribbon headers take about 0.05 mm³ of solder each against about 0.3 mm³ of metal from the paste, so filled vias are not needed.
- Footprints against the manufacturers' drawings, independent of the review above. TEMD7000X01, SST4117 (SOT-23), ADG1212 (CP-16-21), MUX36S16 (RTV0032E), ADS8860 (DRC), T520B on the 1210 pads, USBLC6-2SC6, TPS62933F (SOT-583), TPS7A49 (DGN), TPS7A2033, 0805L010YR, XAL4020, W25Q128JV (WSON-8), RP2040 and the crystal all fit, pad 1 and the exposed pads land on the right nets. The T520B sits fully on its pads but with a short toe fillet (about 0.3 mm).

At the JLCPCB order page choose 4 layers, 1.6 mm, stackup JLC04161H-7628 (the one the capacitance extraction assumed), ENIG, panel size 182 x 110.75 mm (outline of the Gerbers) with 2 different designs, and check what the 0.2 mm vias add to the price.

## Open points

- **Lines without a price.** Filled in on 2026-12-07 (USBLC6-2SC6 LCSC C7519, R1005 DigiKey YAG1642CT-ND, 1M LCSC C105578, 4.7k LCSC C99782, C1107 DigiKey 399-4024-1-ND, J1402 DigiKey SAM8983-ND). The 0.1 A PTC F1201 moved to LCSC (C207020, 0.19 USD against 0.94 EUR at DigiKey). Every line of both carts now has a distributor number and a price.
- **5V3_REF divider, R1005 and R1006 both 0.1 %.** Now 35.7k over 10k (5.415 V), see the review above. Both must be 0.1 %, a 1 % R2 alone moves the output by up to 0.86 % (46 mV).
- **Ribbon header J2, J1401.** 3M D2526-6V0C-AR-WE (DigiKey MSH26ECT-ND). Checked against the 3M drawing, each 0.62 mm lead foot lands fully on the 1.02 mm pad of the footprint, no change needed.
- **SMD pin headers J1102, J1201, J1402, J1203.** Samtec TSM from DigiKey. The single-row TSM ...-SV has the leg of pin 1 on the right. J1402 now has the Pin1Right footprint and takes the 4-pin part directly. J1201 (1 x 3, odd) fits the Pin1Left footprint turned around. J1102 (1 x 6) takes the 7-pin with pin 1 snipped, mounted with the leftover block at the pad 6 end. J1203 (2 x 6) fits as it is. The DigiKey numbers of the 3-pin, 7-pin and 2 x 6 came from a search, check them in the cart.
- **LED D1201.** Lite-On LTST-C191KGKT (green) in the list, any 0603 LED works.
- **Ribbon cable.** 3M 3365/26 is discontinued. The list takes 1 m of Ckmtw 26-way 1.27 mm cable from LCSC, its colour and gauge come from the LCSC category listing. Any 26-way 1.27 mm flat cable works.
- **ADG1212 order code.** `docs/footprints.md` says ADG1212YCPZ. The LFCSP is sold as ADG1212YCPZ-REEL7 (cut tape at the distributors), this code is in the CSV.
- **Schematic descriptions** corrected on 2026-12-06 (LDO output capacitors, C1107, F1, F1001, J1, J1001).
- **Polymer capacitor C1, C1001.** Checked, the Panasonic C6 land (a = 2.1, b = 9.1, c = 1.6 mm) matches the footprint.
- **12 V terminal J1, J1001.** The CSV has Phoenix 1771091 (PTSM 0,5/ 2-2,5-V SMD, same series as the 1814702 of the footprint). Signal and hold-down pads checked against the series drawing, they fit.
- **Stock.** Several lines had little stock or were on backorder at one shop on 2026-12-04 (REF6050 7 at LCSC, 22 uF 30 at LCSC, 2 x 6 header 27 at DigiKey, OPA320 and TPS7A2033 out at DigiKey). The notes name the fallback at the other shop. Lead times at TI were 6 to 26 weeks, so order soon once the boards are final. Checked again on 2026-12-07, every critical line is in stock above the order quantity (SST4117 5079, ADG1212 695, MUX36S16 2328, ADS8860 2536 at DigiKey, OPA320 9416, TPS7A2033 164885, XAL4020-222 11260 at LCSC). The REF6050 at LCSC is down to 8, check it right before paying, the DigiKey REF6050IDGKT is the fallback. DigiKey shows 52 weeks factory lead time for the ADG1212, so the 695 in stock are what there is for now.
- **TEMD7000X01** is MSL 3. Bake it before reflow if the bag has been open longer than its floor life.
