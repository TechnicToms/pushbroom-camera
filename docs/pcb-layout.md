# PCB layout, first board set

Panel of two boards in `hardware/line-sensor/line-sensor.kicad_pcb`, JLCPCB 4 layer 1.6 mm (JLC04161H-7628). The focal plane board is on top, the controller below it, joined by three 5 mm tabs with mouse bites (0.5 mm holes, 0.8 mm pitch). The tabs sit over the ribbon header, over the mounting hole H5 and over the 12 V terminal J1001, away from the MLCCs near the snap line. After snapping, the boards connect only through the ribbon cable.

| Board | Size | Mounting |
| --- | --- | --- |
| Focal plane | 182 x 61.75 mm | 4 x M3 in the corners, isolated |
| Controller | 90 x 46 mm | 2 x M3, isolated |

The focal plane board grew from the planned 175 x 40 mm. Along the line, 8 mm at each end hold the M3 holes, the input protection and the ribbon resistors. Across the line the pixel array needs 38 mm (see below) plus a 13 mm band for the muxes, regulators and buffers. Tom accepted a taller board (61.75 mm) so the ribbon header J2 gets its own strip along the north edge, see below. The camera body has to be about 65 mm wide inside instead of the 55 mm estimated in the optics drawing.

## Stackup and grounds

| Layer | Focal plane board | Controller |
| --- | --- | --- |
| L1 top | parts, short signals, GND flood | parts, signals, C_GND flood |
| L2 In1 | solid GND, never cut | solid C_GND, never cut |
| L3 In2 | 5V_PIX plane under the whole pixel array, other rails as pours, GND flood elsewhere | rails as pours, C_GND flood elsewhere |
| L4 bottom | PIX lines from row B to the muxes, slow signals, GND flood | signals, C_GND flood |

- **Grounds.** Each board has one ground (GND, C_GND), joined only by the 9 ground wires of the ribbon. On the controller the ground is a partitioned solid plane, decided with Tom. Analog parts sit at the left, digital in the middle, WiFi and the buck at the right. The ADS8860 sits on the border between the analog and digital zones, and digital lines cross the border only there. The plane is not split, so every digital return current runs directly under its own trace and stays in the digital zone. A slot would force those currents around it, and the loop would radiate.
- **Stitching.** The outer GND floods get stitching vias to L2 during routing, about every 5 mm along the board edges and around the buck and the ESP32. Those are the two strongest emitters.
- **5V_PIX.** It is a plane on In2 under the pixel array with no series resistance, as power-design.md asks. Every JFET drain gets its own via. L2 GND lies between the plane and the top layer, so the sense nodes see ground, not the supply.

## Pixel array

The pixels sit in two sub-rows at 2.54 mm pitch. Row B is offset by 1.27 mm along the line. The diodes lie with their pads in scan direction (see footprints.md). The routed cell of channel 1 is shown in `docs/pcb/pixel-cell-ch1.svg` (L1 red, L2 guards green).

- **Pixel order within a channel.** Pixels 1 to 8 are row A, pixels 9 to 16 are row B. Along the line the order is A1 B9 A2 B10 ... A8 B16, with 3 lines between the rows.
- **Mux inputs.** All 16 mux inputs are equivalent, so the router chose them (pin swapping). Per mux side it routes the lines west to east, each to the next free via of the fan-out row, which gives a crossing-free fan-in. The two-via pixels (positions 2 and 4 of a cell) set the order, so it is not simply sorted by pixel position. **The firmware reads mux address k and gets this pixel:**

  | Mux input | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | S11 | S12 | S13 | S14 | S15 | S16 |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | Pixel | 6 | 5 | 7 | 13 | 14 | 8 | 15 | 16 | 12 | 11 | 4 | 10 | 3 | 9 | 2 | 1 |

  Mux address A3..A0 = k − 1 selects input Sk. The assignment lives in the PIX labels at the mux in `channel.kicad_sch` and is set by `scripts/apply_mux_map.py`.
- **Row distance.** Row A has its cathodes north, row B is mirrored with its cathodes south. Each die sits 0.18 mm towards its cathode, so row B is placed 3.45 mm from row A, and the dies end up exactly 3.81 mm (3 lines) apart.
- **Cell.** One cell is 4 pixels of one row plus one ADG1212 and is 10.16 mm wide. Row B cells are the point reflection of row A cells, so both rows route the same way. Distances outward from the diode row:

  | Distance | Parts |
  | --- | --- |
  | 3.77 mm | JFETs of positions 1 and 3, gate pad towards the diode |
  | 7.82 mm | JFETs of positions 2 and 4, loads of positions 1 and 3 |
  | 12.48 mm | ADG1212, rotated so VDD points away from the diodes, loads of positions 2 and 4 on either side |
  | 16.4 mm | 100 nF of the ADG1212, behind the VDD via |

  The SOT-23 courtyard is 3.5 mm wide and does not fit the 2.54 mm pitch, hence two JFET bands. The gate lines of the second band run through the 1.6 mm gaps of the first.
- **Switch channels follow the geometry.** The two switch pins next to the diodes (S1, S4) serve the two inner pixels of a cell, the two far pins (S2, S3) the outer pixels, so no sense node crosses another. All four switches of an ADG1212 are identical, so this is a gate swap in the schematic: row A pixels 1 to 4 use units B, A, D, C, row B pixels 9 to 12 use units C, D, A, B (same for 5 to 8 and 13 to 16). Checked net by net, only the 128 sense nodes changed which switch pin they reach.
- **Sense nodes.** One L1 trace from cathode to JFET gate to switch pin, 0.15 mm wide, no via. Every other pad of the cell (drains, sources, loads, switch control, VDD, anodes) gets a short stub to a via, so L1 in the pixel area carries almost only sense nodes.
- **Bootstrapped guards.** The sense node traces are 10.8 to 18.0 mm long. Over the L2 ground plane (0.21 mm below, 71 fF/mm) they would add 0.76 to 1.27 pF to the 4.3 pF sense node, 18 to 30 % less signal and four gain classes. So under each sense node trace the L2 ground is replaced by a 0.75 mm wide patch connected to the pixel's own follower output (PIX). The follower gain is about 0.92, so only about 8 % of the trace capacitance remains. The patch also keeps the ground plane potential away from the sense node. The field extraction of the routed board (`docs/post-layout-analysis.md`) first gave 0.58 to 0.75 pF effective board capacitance per sense node, more than the trace alone suggests, because the photodiode cathode pad and the field past the 0.75 mm guard were only partly guarded. Since 2026-12-04 the patch also covers the whole cathode pad plus 0.3 mm (neighbouring patches stay 0.49 mm apart, the anode pad stays uncovered), which brings it to 0.36 to 0.53 pF and the conversion gain up by 6 %. The two classes from the two trace lengths remain, 4.5 % apart in gain.
- **Planes.** 5V_PIX on In2 under the array with one via per drain, GND via per anode pair between the rows.
- **Mux band.** It lies north only. It holds the MUX36S16 of each channel and, in the gaps between the channels, the three TPS7A49, the VRST buffer and the two OPA4323.
- **No silkscreen references in the channels.** White ink next to the photodiodes scatters light. A black matte solder mask is recommended for the same reason.

## Net classes

| Class | Track | Clearance | Nets |
| --- | --- | --- | --- |
| SENSE | 0.15 mm | 0.2 mm (the LFCSP pins are only 0.25 mm apart) | the 128 sense nodes `Net-(Dxxx-K)` |
| PIX | 0.15 mm | 0.15 mm | follower outputs to the muxes |
| ANALOG | 0.2 mm | 0.15 mm | mux outputs, ribbon channels, ADC input, reference, VRST |
| POWER | 0.4 mm | 0.15 mm | all rails |
| GND | 0.4 mm | 0.15 mm | GND, C_GND |
| Default | 0.2 mm | 0.15 mm | the rest |

Board minimums follow JLCPCB with margin: 0.1 mm track and space, 0.45 mm via with 0.2 mm drill, 0.3 mm copper to edge.

## Routing plan (next step)

- **Pixel array.** All 8 channels are routed (128 sense nodes, 128 guards, fan-out vias, overview in `docs/pcb/focal-plane-l1-l2.svg`). The ribbon header J2 on the bottom moved into the mux band, where no pixel vias come through. The L4 side (PIX lines to the mux, VRST, RST, VDD_SW) is still open. Surface leakage from the drain pads is estimated at well below 1 pA for a clean, masked board (more than 1e13 ohm/sq surface resistivity), so clean the board of flux after soldering.
- **PIX lines.** As routed, both rows run mostly on L4 to the mux, row A only with a 3.5 to 10.8 mm stub on L1. L2 GND lies between them and the sense nodes. Line lengths and their capacitance are in `docs/post-layout-analysis.md`.
- **Address and reset lines.** A0 to A3 and RST run as a bus along the north edge on L4, away from the sense nodes, with GND between them and the analog lines.
- **Controller.** Done, see the controller section below.

## Known DRC items after placement

- **SMA pads at the bottom edge.** They are closer than 0.3 mm to the edge, as an edge-mount connector must be.
- **Silkscreen.** Cleaned up by `silk.py`, see the controller section. Four warnings remain, all in footprint artwork. The ESP32 antenna outline reaches over the board edge by design, and the two terminal footprints J1 and J1001 draw silk over their own mounting pads.
- **J2 and H5.** The command-line DRC reports a courtyard overlap between J2 (bottom side, focal plane board) and H5 (controller), 50 mm apart. To be checked in the KiCad GUI.

## North strip and mux band

- **North strip (14.4 mm).** The ribbon header J2 sits on the bottom in the middle. No through via may come up under its two 5 mm pad rows. The power and buffer blocks sit on the top left and right of it: C1, U1 5V_PIX, U3 10V5_SW, VRST, U901 on the left, U902, U2 5V_A, JP1 and the ribbon resistors on the right. The 12 V terminal J1 sits upright on the bottom of the left end strip, beside the input protection.
- **Mux band (8.2 mm).** It holds the 8 muxes and their capacitors. The address bus A0..A3 runs as four In2 lines (0.5 mm pitch) between the switch capacitors and the muxes. Every mux reaches it with a via straight below each address pin, and the bus has tap vias at its east end for the ribbon resistors. The VDD_SW strip on In2 is 1 mm wide under the switch capacitors.

## Routing status

**The focal plane board is completely routed (2026-11-30).** 0 open connections, DRC clean (only the SMA edge entries of the controller and a few starved thermals on mux GND pins that have their own stub), schematic parity 0. 4752 track segments, all at 0, 45, 90 or 135 degrees with 45 degree bends, 1500 vias, no signal via inside an SMD pad. The 96 remaining right angles are V-junctions of two stubs into one via (IN pins of the switches, GND pins onto the exposed pad), not bends of a trace. Overview `docs/pcb/focal-plane-l1-l4.svg`.

Everything is generated by the scripts in `hardware/line-sensor/scripts/`; `rebuild.sh` regenerates the whole panel from the schematic in about 11 minutes (4 for the focal plane board):

| Step | Script | What |
| --- | --- | --- |
| 1 | `layout.py` | placement (both boards) |
| 2 | `board.py` | outline, mouse bites, holes, planes (islands removed), antenna keep-out |
| 3 | `route_pix.py` | pixel cells: sense nodes on L1, bootstrapped guards on L2 under the trace and the whole cathode pad, fan-out vias |
| 4 | `route_bus.py` | VRST / RST buses on In2 (one polyline each including the U), VDD_SW pour on In2 (2 mm strips, 2 mm west link) |
| 5 | `route_mux.py` | address bus on In2 with taps, mux fan-out rows, VDD to the 100 nF, EN stub, GND to the exposed pad |
| 6 | `route_local.py` | TPS7A49 EN to IN strap on B.Cu (keeps NR/SS free to leave between the two vias), all six regulators of both boards |
| 7 | `gridroute.py` | the 128 PIX lines on L4 (single layer, router-chosen mux inputs) |
| 8 | `gnd_fanout.py GND`, `stitch.py focal` | GND stubs and vias, edge stitching of the focal plane board |
| 9 | `route_rest.py` | every other net of the focal plane board, two layers, preferred directions north of the pixel array (L1 horizontal, L4 vertical), widths per class (12V_F 0.4 mm with a 0.2 mm fallback, 5V_A / 10V5_SW / VDD_SW 0.2 mm) |
| 10 | `ctrl_planes.py` | controller In2 pours, C_12V_F north band and C_3V3 under the digital and WiFi zones |
| 11 | `ctrl_power.py` | controller fixed copper (buck loop, USB-C, VBUS, RP2040 fanout, escape vias, exit stubs) |
| 12 | `gnd_fanout.py C_GND` | C_GND stubs and vias, thermal vias in the exposed pads |
| 13 | `route_ctrl.py` | every controller net, two layers, negotiated congestion |
| 14 | `stitch.py controller` | edge stitching of the controller |
| 15 | `cleanup_vias.py` | removes the vias and short unused exit stubs that KiCad's DRC reports as dangling |
| 16 | `silk.py` | reference designators, 0.8 mm text, each in the nearest free spot by its part |
| 17 | `easter.py` | a few small silkscreen drawings, mostly on the back (see Silkscreen) |
| 18 | `netclasses.py` | net classes in the project file |

Placement changes made for routing: the mux 100 nF sits above the left fan, the 1 uF above the right fan; the strip blocks are 1.2 mm apart; JP1 sits in the left end strip directly at the VDD_SW plane link.

How the PIX lines became routable, for the record:

1. Two staggered fan-out via columns per mux side form a wall (1.03 mm via to via). Replaced by one via row per side.
2. With a fixed pixel-to-input assignment the arrival order at the mux was wrong for the two-via pixels. Solved by letting the router pick the inputs.
3. The router first ran with 0.2 mm clearance. With the real 0.15 mm of the net classes every corridor is 0.1 mm wider, and all 128 lines route in the first pass.

## Controller board

**The controller is completely routed (2026-12-03, reference block reworked 2026-12-04, protection parts added 2026-12-06).** The full panel rebuild is DRC clean, with 0 unconnected items and schematic parity 0. What DRC still reports is silkscreen and 7 starved thermals on the focal plane board (see above). All 103 controller nets are routed, every track runs at 0, 45 or 90 degrees, and the only sharper joints sit on a pad or via centre.

**Placement (`ctrl_place.py`).** The board shrank from 100 x 62 mm to 90 x 46 mm (33 % less area). Zones from west to east are the ribbon header J1401 with its pulldowns, then the analog chain, then the RP2040 with flash, crystal, USB-C and headers, then the buck and the ESP32-C3. The antenna overhangs the east edge with its keep-out. The three TPS7A49 sit along the north edge, their test points below them. Details that came out of routing:

- **Flash U1202** is turned so SS, SD1 and SD2 face the RP2040 (pins 1 to 3 south). SD0, SCLK and SD3 run around its east end to pins 5 to 7. With the old orientation the two groups had to cross. The flash 100 nF C1213 and the SS resistors R1205 and R1206 moved to its north west corner.
- **Series resistors face their source.** R1401 to R1405 (RST, A0 to A3) have the RP2040 pad east and the ribbon pad west. They were mounted the other way round, which made every line cross its own ribbon line. R1104, R1301, R1303 and R1304 are turned for the same reason.
- **Reference and ADC.** The REF6050 is turned so its south row (OUT_S, OUT_F, GND_F, GND_S) ends 0.7 mm above the 47 µF C1107. Before, its GND pins sat between OUT and the capacitor, and the output went 8.3 mm around them (found by the post-layout analysis). C1107 sits directly above REFIN of the ADS8860. VIN and FILT are on the north row, C1108 east and C1109 west of it. The AVDD capacitor C1105 moved from beside the 3.3 V analog LDO to just west of the ADC, 1.7 mm of track from pin 2 instead of 5.8 mm. R1401 to R1405 sit at 1.55 mm pitch to make room above the reference.
- **Decoupling.** The 3V3 decaps of pins 48 and 49 (C1204, C1205) and the DVDD decap C1211 sit a few mm east of the north pins, so the QSPI lines can pass. Their pins reach the planes through vias under the chip (see below), so the decaps connect through the plane or a short track. C1212 (DVDD, pin 23) is fed over In2.

- **Protection parts (2026-12-06, `docs/protection.md`).** The 4.7k series resistors of the spare inputs (R1105 to R1109) sit west of the ADC driver where the test point T1005 was, T1005 moved to the gap south of the RP2040 beside the crystal. The USB ESD part U1203 sits below the USB series resistors, turned so D- (pins 6 and 1) and D+ (pins 4 and 3) pass straight through it; VBUS (pin 5, between them) is fixed copper, straight down from the B.Cu VBUS bar and up through its own via, otherwise every route to it crosses D+. D- and D+ from the connector side of the series resistors to U1203 are fixed copper too (pre-order review), D- through the gap between R1202 and R1203, D+ between R1203 and R1207, then two parallel 45 degree runs past the VBUS via. With the router alone D+ failed in 11 of 12 seeds. The status LED and the PTC F1201 of the GPIO header moved to the strip above the GPIO header, the turntable resistors R1414 to R1417 to the place of T1006 east of the GPIO header, T1006 to the free corner beside the ribbon header. BAV199DW clamp diodes on the test inputs were tried and dropped, 30 router seeds over three placements left 3 to 7 nets open with them.

**Mux channel order.** The schematic labels at the top level mux were reversed so the ribbon channels fan in without crossings. **The firmware reads mux input Sk and gets this ribbon channel:**

  | Mux input | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | Channel | CH8 | CH7 | CH6 | CH5 | CH4 | CH3 | CH2 | CH1 |

  S9 to S16 (spares, external input, VREF/2) are unchanged. No RP2040 GPIO assignment changed.

**Planes (`ctrl_planes.py`).** In1 is solid C_GND. In2 carries C_12V_F along the north band (power entry, buck input, LDO inputs) and C_3V3 under the digital and WiFi zones. The analog zone keeps C_GND on In2, so no digital supply lies under the mux, the ADC driver or the reference.

**Fixed copper (`ctrl_power.py`)**, laid before the router so it cannot take a detour.

- **Buck.** C1004 (100 nF) sits directly at VIN and GND with the two 10 uF in parallel, and each input capacitor pad has its own via. SW runs straight down to the inductor on L1, and the BST capacitor sits beside the pins. The output runs to the 22 uF pair and on to the ESP32 bulk capacitors.
- **RP2040 fanout under the body**, as on the Pico. The 1.4 mm ring between the pads and the exposed pad takes 0.45 mm vias, tented under the package.
  - DVDD pins 23, 45 and 50 each get a via there, joined by a 0.3 mm track on In2. The 3V3 pour gets a narrow slot for it.
  - Every 3V3 pin drops straight into the In2 pour.
  - UART TX/RX, ESP_EN, RUN and GPIO25 drop to B.Cu and cross under the chip. That frees the pin exits that were the worst congestion.
  - The exposed pad has two thermal vias.
- **Escape vias near the pins.** RST and A0 to A3 get a staggered via row, so the five lines leave on parallel B.Cu diagonals towards their resistors. SWCLK and SWDIO get two staggered vias below their pins, and DIR, MOT_EN and SP20 a 45 degree via staircase. The other east side pins and the mux test inputs get short straight exit stubs, so no other net's via sits in front of them.
- **USB-C.** D+ (A6, B6) is joined on B.Cu under the pads, D- (A7, B7) on L1 just below them. The VBUS pads are joined on B.Cu below the resistor row and run to the test point T1201.
- **Reference.** OUT_F (0.4 mm) and OUT_S (0.25 mm) run separately straight into C1107 pad 1, so the reference senses its output at the capacitor. GND_F goes 45 degrees into pad 2, GND_S joins it, and pad 2 has two vias into In1. REFIN drops straight from pad 1 to pin 1. The router treats OUT_S as foreign copper, so the VREF/2 divider and every other REF_5V connection join the force side. FILT, AVDD (C1105 to pin 2) and DVDD (pin 10 to C1106) are fixed as well, DVDD because the router otherwise boxed the pin in with DIN.
- **Short fixed runs.** Mux VDD runs to C1101 and C1102, QSPI_SS runs along the west side of the flash to R1206 and R1205, and the flash VCC, C1213 and R1206 share one via into the 3V3 pour.

**Router (`route_ctrl.py`).** It works on a 0.1 mm grid with 8 directions on L1 and L4, 45 degree bends only, and no via in an SMD pad.

- F.Cu is blocked under leadless IC bodies, the ESP32, the USB receptacle and the crystal.
- The 12 V input and buck nets are routed first. Everything else is routed with negotiated congestion (PathFinder), so nets share cells at first and pay a rising price until every net has its own corridor.
- A net that still collides gets a second attempt against the finished routes.
- Digital nets pay a small extra cost (0.3 per grid cell) inside the analog zone and analog nets inside the digital zone, so lines only cross the border where they must.
- After convergence every net is ripped up and rerouted once more against all the others, longest first, and kept if it gets shorter (two rounds).
- Right angles where a route meets fixed copper are cut to 45 degrees.
- The nets are taken in a fixed shuffled order (seed 29, `RC_SEED`, with PYTHONHASHSEED fixed to 0 in rebuild.sh so runs repeat exactly). Small placement changes can leave one net unrouted with a given order, then trying a few seeds finds a complete one. After the pre-order review (2026-12-06, J1402 footprint, fixed USB data lines, the east VBUS branch moved 0.6 mm out so R1207 keeps room for its GND via) 4 of 32 seeds routed all 103 nets, the others left one to five open (mostly the top mux address lines B2 and B3, which run west from the RP2040 past the reference). Seed 29 gives the shortest copper of the four (1482 mm, 195 vias on the controller).
- A full run takes about 10 minutes.

How good the result is. An overnight search compared 16 router variants (zone penalty, via and bend cost, net order, polish rounds). Every variant that routed all 95 nets ended within 0.5 % of the others, and the chosen settings beat the first routing only slightly:

| Measure | First routing | Polished | With the reference rework |
| --- | --- | --- | --- |
| Track length (signals) | 1398 mm | 1394 mm | 1397 mm |
| Signal vias | 188 | 186 | 185 |
| Digital copper in the analog zone, analog copper in the digital zone | 196 mm | 182 mm | 184 mm |

The routing is close to what this placement allows. Almost every net is within 10 % of the shortest possible octilinear tree between its pads. The outliers are C_VBUS (1.66, the fixed bridge around the resistor row), SPARE1 (1.38, four vias past the mux test inputs) and the slow-start nets of the TPS7A49 (1.3, short anyway).

**For Tom's review.**

- Decap distances of C1204, C1205, C1211, C1212 and C1213, which now reach their pins through a plane or a short track.
- A few long B.Cu runs across the analog zone (rail feeds, B0 to B3). They are electrically fine but could be tidied by hand.
- The vias under the RP2040 need tented vias (the default at JLCPCB).

**Silkscreen (`silk.py`).** Every visible reference is 0.8 mm high with a 0.15 mm line, the board minimum. Each sits in a spot around its part that is not on a pad, not over a part body or other silkscreen, at least 0.3 mm inside the board edge and outside the pixel array. Horizontal text comes first, vertical where nothing else fits. Where a part's surroundings are full, its reference may sit on the part's own body, visible while placing the parts by hand. The references block each other, so the script tries several hundred processing orders, then pulls each hidden reference to the front of the order, and keeps the order that hides the fewest (ICs and connectors count three times). 190 references are placed. 14 small passives found no free spot after the protection parts were added and are hidden. They stay on the fab layer: C1003, C1004, C1008, C1009, C1010, C1018, C1022, C1023, C1103, C1214, C1303, R1201, R1206, R1302. Mounting holes, mouse bites and the pixel channels have no references.

**Easter eggs (`easter.py`).** The back is free of parts, so it carries a few small drawings, all in one group named "easter eggs" that the script replaces on every run. A push broom sweeps a row of pixel squares ("128 px, one line at a time"), a 3T pixel schematic with dV = I t / C, a pixel-art crescent, the Moon with its main craters and Tranquility Base (0.674 N 23.473 E), and on the controller two empty boxes, smoke test passed and first light, for a marker pen. "Designed by Tom Sander" (1.2 mm) sits on the back of each board, so it stays on both after they are snapped apart. On the front a small crescent with two stars sits in the north strip. Each one goes to the nearest free spot by its anchor, away from pads, holes, vias, references, the mouse bites, the mounting holes and the antenna. Renders in `docs/pcb/easter_eggs_back.png` and `easter_eggs_front.png`. The part outlines of the diodes, JFETs and loads are still printed. Removing them would need silk-free footprint variants in the channel sheet, otherwise KiCad flags every changed footprint as differing from the library.

Open:

1. Tom's review of both boards in KiCad.
2. Decide whether the pixel parts get silk-free footprints.
