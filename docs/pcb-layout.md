# PCB layout, first board set

Panel of two boards in `hardware/line-sensor/line-sensor.kicad_pcb`, JLCPCB 4 layer 1.6 mm (JLC04161H-7628). The focal plane board is on top, the controller below it, joined by three 5 mm tabs with mouse bites (0.5 mm holes, 0.8 mm pitch). After snapping, the boards connect only through the ribbon cable.

| Board | Size | Mounting |
| --- | --- | --- |
| Focal plane | 182 x 47.25 mm | 4 x M3 in the corners, isolated |
| Controller | 100 x 62 mm | 2 x M3, isolated |

The focal plane board grew from the planned 175 x 40 mm. Along the line, 8 mm at each end hold the M3 holes, the input protection and the ribbon resistors. Across the line the pixel array needs 34 mm (see below) plus a 13 mm band for the muxes, regulators and buffers. Both still fit the body (200 mm along the line at the back, 55 mm across).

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

The pixels sit in two sub-rows at 2.54 mm pitch. Row B is offset by 1.27 mm along the line. The diodes lie with their pads in scan direction (see footprints.md).

- **Pixel order within a channel.** Pixels 1 to 8 (mux inputs S1 to S8) are row A, pixels 9 to 16 are row B. Along the line the order is A1 B9 A2 B10 ... A8 B16. With this order each ADG1212 serves 4 neighbouring pixels of one row, and no sense node has to cross between the rows. **The firmware has to read the line in this order**, together with the 3-line offset between the rows.
- **Row distance.** Row A has its cathodes north, row B is mirrored with its cathodes south. Each die sits 0.18 mm towards its cathode, so row B is placed 3.45 mm from row A. That makes the dies 3.81 mm apart, exactly 3 lines.
- **Bands, outwards from each diode row.**

  | Band | Distance from the row | Parts |
  | --- | --- | --- |
  | JFET band 1 | 3.77 mm | JFETs of the even columns, gate pad towards the diode |
  | JFET band 2 | 7.82 mm | JFETs of the odd columns, 220k loads of the even columns |
  | switch band | 12.12 mm | ADG1212, the other two 220k loads, 100 nF |

  The SOT-23 courtyard is 3.5 mm wide and does not fit the 2.54 mm pitch, hence two JFET bands. The gate lines of band 2 run through the 1.6 mm gaps between the band 1 JFETs.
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

- **Sense nodes on L1 only, no vias.** Each sense node gets a guard ring on L1 driven by its own PIX net, so surface leakage from 5V_PIX or 10V5_SW ends on the guard and not on the sense node.
- **PIX lines.** Row A goes on L1 to the mux. Row B goes to L4 under the diode rows, with L2 GND in between.
- **Address and reset lines.** A0 to A3 and RST run as a bus along the north edge on L4, away from the sense nodes, with GND between them and the analog lines.
- **Controller.** The SPI from the ADS8860 to the RP2040 stays short and on top over unbroken C_GND. CONVST gets a series resistor at the RP2040. The 33 Ω resistors on the ribbon drive lines sit at the RP2040 as source terminations. USB D+/D- run as a 90 Ω pair.
- **Buck.** Hot loop (VIN capacitor, VIN, GND) as small as possible, SW node short and only on L1. The feedback is taken at the output capacitor.

## Known DRC items after placement

- **SMA pads at the bottom edge.** They are closer than 0.3 mm to the edge, as an edge-mount connector must be.
- **Silkscreen.** It overlaps in the dense areas and gets cleaned up during routing.
- **J2 and H5.** The command-line DRC reports a courtyard overlap between J2 (bottom side, focal plane board) and H5 (controller), 50 mm apart. To be checked in the KiCad GUI.
