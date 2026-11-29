# Schematic plan, line sensor (first board set)

What to draw in KiCad, sheet by sheet, with every connection and value.

Status. The focal plane board is drawn in `hardware/line-sensor/` (root, focal_plane, focal_power, channel x8, buffers). ERC is clean (0 errors, 0 warnings) and every net of the exported netlist was checked against this plan (all 128 pixels, mux inputs, buffers, connector, rails). Readable exports in `docs/schematics/` (one channel shown, the other seven are identical apart from the reference numbers). References follow the channel, channel n uses Dn01 to Dn16, Qn01 to Qn16, Rn01 to Rn16 (loads), Un01 to Un04 (ADG1212), Un05 (MUX36S16) and Cn01 to Cn06. Buffers use U901, U902 and R901 to R908, the LDO resistors are R16 to R21. Parts that sit close together are connected by wires (inside each pixel, around every regulator, the VRST chain, decoupling capacitors). Labels are used only over a distance (the 16 follower outputs to the mux), for sheet pins and at the connector. The overview drawing is `docs/schematic-hierarchy.svg`, the reasoning behind the values is in `CLAUDE.md`, `docs/power-design.md` and the simulations in `sim/`.

## Project and sheets

One KiCad project `hardware/line-sensor/line-sensor.kicad_pro`, because focal plane board and controller sit on one panel and are snapped apart. Create it like `pixel-proto` (own `sym-lib-table` and `fp-lib-table` pointing to `${KIPRJMOD}/../lib/...`).

```
line-sensor.kicad_sch               root, two sheet symbols, nothing else
├── focal_plane.kicad_sch           focal plane board
│   ├── focal_power.kicad_sch       12 V input, LDOs, ADG1212 supply jumper, VRST
│   ├── channel.kicad_sch  (x8)     16 pixels, 4 ADG1212, 1 MUX36S16
│   └── buffers.kicad_sch           8 channel buffers (2 x OPA4323)
└── controller.kicad_sch            controller board, planned in a later step
```

`channel.kicad_sch` is drawn once and placed eight times (CH1 to CH8). KiCad annotates every instance separately, so the 128 pixels get unique references.

The ribbon connector exists twice, once on each board, with separate net names on each side. The cable is the only link, there are no traces across the breakaway tabs.

## Net names

| Net | Meaning |
| --- | --- |
| 12V_IN, 12V_F | lab supply input, after diode, fuse and TVS |
| 5V_PIX | JFET drains and VRST divider only, quiet and stiff, a plane along the line |
| 5V_A | channel buffers, VRST buffer, MUX enable |
| 10V5_SW | MUX36S16 supply, ADG1212 supply by default |
| VDD_SW | ADG1212 supply after the jumper, 10V5_SW or 5V_A |
| VRST | reset level, about 3.5 V, adjustable |
| RST | reset line to all 32 ADG1212 inputs, high closes the switches |
| A0 to A3 | first-level mux address, shared by all 8 MUX36S16 |
| SN1 to SN16 | sense nodes inside a channel sheet (local) |
| PIX1 to PIX16 | follower outputs inside a channel sheet (local) |
| MUX_OUT | output of the channel mux, sheet pin |
| CH1 to CH8 | buffered channel outputs to the ribbon cable |

Use power symbols for the rails (copy `+5V` from the `pushbroom` library and change the value to `5V_PIX`, `5V_A` or `10V5_SW`, the value is the net name). Use hierarchical labels for signals.

## channel.kicad_sch (x8)

Sheet pins: VRST, RST, A0, A1, A2, A3, MUX_OUT. Rails 5V_PIX, 5V_A, VDD_SW, 10V5_SW and GND by power symbols.

Per pixel k = 1 to 16

| Part | Symbol | Value | Connections |
| --- | --- | --- | --- |
| photodiode | TEMD7000X01 | TEMD7000X01 | pin 1 (K) to SNk, pin 2 (A) to GND |
| follower | SST4117 | SST4117 | pin 3 (G) to SNk, pin 1 (D) to 5V_PIX, pin 2 (S) to PIXk |
| load | R | 220k 1 % 0603 | PIXk to GND |
| reset switch | ADG1212, one unit | | S to SNk, D to VRST, IN to RST |

ADG1212 assignment, units A to D of four ICs. Pixels 1 to 4 on the first ADG1212, 5 to 8 on the second, 9 to 12 on the third, 13 to 16 on the fourth. All 16 switches are used, none spare. Power unit E of each, VDD to VDD_SW, VSS to GND, GND to GND, NC with a no-connect flag, 100 nF X7R from VDD to GND next to the IC.

MUX36S16, one per sheet

| Pin | Connection |
| --- | --- |
| S1 to S16 | PIX1 to PIX16 |
| D | MUX_OUT |
| A0 to A3 | A0 to A3 |
| EN | 5V_A (always enabled) |
| VDD | 10V5_SW, 100 nF X7R plus 1 µF to GND |
| VSS, GND | GND (single supply) |
| NC (2, 3, 13) | no-connect flags |

The simulation models are already attached to TEMD7000X01 and SST4117 (with the right pin mapping), so a single pixel can still be simulated in this project. Exclude the ADG1212 power units and the MUX36S16 from simulation only if you simulate this sheet, and remember that the flag acts on the whole component.

Layout notes to carry along. Assign the SN nets to a net class SENSE (short, no vias where possible, guard ring around each SN connected to its PIX net). The photodiodes go on the front side facing the lens, all in the same orientation because the die sits 0.18 mm off centre towards the cathode.

## buffers.kicad_sch

Sheet pins: MUX_OUT1 to MUX_OUT8 (inputs), CH1 to CH8 (outputs).

Two OPA4323, units A to D each, as unity-gain followers

| Channel | Amplifier | Connections |
| --- | --- | --- |
| n = 1 to 8 | unit A to D of the first (1 to 4) and second (5 to 8) OPA4323 | + to MUX_OUTn, − to the unit output, output through 75 Ω 1 % 0603 to CHn |

Power unit E of each, V+ to 5V_A, V− to GND, 100 nF X7R plus 1 µF next to the IC.

## focal_power.kicad_sch

Input protection

| Ref | Symbol | Value | Connections |
| --- | --- | --- | --- |
| J1 | Screw_Terminal_01x02 | 5.08 mm | pin 1 12V_IN, pin 2 GND |
| D1 | B140 | B140 | anode 12V_IN, cathode 12V_D |
| F1 | Polyfuse | 0.2 A hold, 1206 | 12V_D to 12V_F |
| D2 | SMAJ15A | SMAJ15A | cathode 12V_F, anode GND |
| C1 | C_Polarized | 47 µF 25 V aluminium polymer | 12V_F to GND |

PWR_FLAG on 12V_F and on GND.

Three TPS7A49, identical except R1. Per regulator, IN and EN to 12V_F, 10 µF X7R 25 V at IN, OUT with 10 µF X7R at the output, R1 from OUT to FB, R2 = 100k 1 % from FB to GND, C_FF 10 nF from OUT to FB, C_NR 10 nF from NR/SS to GND, GND and PAD to GND, DNC and NC with no-connect flags.

| Output | R1 (1 %) | Voltage |
| --- | --- | --- |
| 5V_PIX | 324k | 5.02 V |
| 5V_A | 324k | 5.02 V |
| 10V5_SW | 787k | 10.51 V |

Put a PWR_FLAG on each output. Do not add any series resistor or ferrite in 5V_PIX.

ADG1212 supply jumper

| Ref | Symbol | Connections |
| --- | --- | --- |
| JP1 | SolderJumper_3_Bridged12 | pin 1 10V5_SW, pin 2 VDD_SW, pin 3 5V_A (bridged 1-2 by default, so the ADG1212 run from 10.5 V) |

VRST, adjustable 2.3 to 4.2 V

| Ref | Symbol | Value | Connections |
| --- | --- | --- | --- |
| R3 | R | 2.2k 1 % | 5V_PIX to the top of RV1 |
| RV1 | R_Potentiometer_Trim | 5k | ends between R3 and R4, wiper to VRST_SET |
| R4 | R | 6.2k 1 % | bottom of RV1 to GND |
| C2 | C | 1 µF X7R | VRST_SET to GND (filters the divider) |
| U4 | OPA320 | | + to VRST_SET, − to its output, V+ 5V_A, V− GND, 100 nF at V+ |
| R5 | R | 22 Ω | U4 output to VRST (isolates the capacitive load) |
| C3 | C | 4.7 µF X7R | VRST to GND |

The divider gives 5.02 V × 6.2k/13.4k = 2.32 V to 5.02 V × 11.2k/13.4k = 4.20 V, about 0.37 mA. At each reset the 128 sense nodes take about 2.2 nC, which pulls VRST down by about 0.5 mV, the same for reset and signal samples, so CDS removes it.

Test points (TestPoint symbol) on 12V_F, 5V_PIX, 5V_A, 10V5_SW, VRST and two on GND.

## focal_plane.kicad_sch (the board level)

Contains the three sub-sheets above (channel placed eight times) and the ribbon connector.

| Ref | Symbol | Value | Purpose |
| --- | --- | --- | --- |
| J2 | Conn_02x13_Odd_Even | 2.54 mm IDC | ribbon to the controller, also usable with jumper wires from bench instruments |

| J2 pin | Net | J2 pin | Net |
| --- | --- | --- | --- |
| 1 | CH1 | 2 | GND |
| 3 | CH2 | 4 | GND |
| 5 | CH3 | 6 | GND |
| 7 | CH4 | 8 | GND |
| 9 | CH5 | 10 | GND |
| 11 | CH6 | 12 | GND |
| 13 | CH7 | 14 | GND |
| 15 | CH8 | 16 | GND |
| 17 | RST_IN | 18 | GND |
| 19 | A0_IN | 20 | A1_IN |
| 21 | A2_IN | 22 | A3_IN |
| 23 | GND | 24 | GND |
| 25 | GND | 26 | GND |

In a flat ribbon the wires run in pin order, so every analog channel lies between ground wires. No supply goes through the cable.

Digital inputs from the connector

| Ref | Value | Connections |
| --- | --- | --- |
| R6 | 1k | RST_IN to RST (limits current into the switch logic inputs) |
| R7 | 100k | RST to GND (switches open when the cable is unplugged) |
| R8 to R11 | 100 Ω | A0_IN to A3_IN into A0 to A3 |
| R12 to R15 | 100k | A0 to A3 to GND (defined address when unplugged) |

## Parts count, focal plane board

| Part | Count |
| --- | --- |
| TEMD7000X01 | 128 |
| SST4117 | 128 |
| 220k 1 % | 128 |
| ADG1212 | 32 |
| MUX36S16 | 8 |
| OPA4323 | 2 |
| OPA320 | 1 |
| TPS7A49 | 3 |
| 100 nF decoupling | about 45 |

## Footprints still to make

Part of the layout step, listed here so nothing is forgotten. TEMD7000X01 (own, Vishay land pattern 1.0 x 1.45 mm pads, pad 1 cathode), SOT-23 for the SST4117, TSSOP-16 (ADG1212), TSSOP-28 (MUX36S16), TSSOP-14 (OPA4323), SOT-23-5 (OPA320), HVSSOP-8 PowerPAD (TPS7A49), 0603 passives, SMA diodes, 1206 polyfuse, 2 x 13 IDC header, 5.08 mm screw terminal. Copy from the KiCad libraries into `pushbroom.pretty` and check each against its datasheet.

## Controller board

Planned in the next step, with the same level of detail. Sheets ctrl_power (input protection, TPS62933F, three TPS7A49, TPS7A2033), adc (16:1 top mux, OPA320 driver, 150 Ω and 1 nF, ADS8860, REF6050), mcu (RP2040, QSPI flash, 12 MHz crystal, USB-C, SWD header), wifi (ESP32-C3-MINI-1) and the second 2 x 13 connector. Symbols still to make, ADS8860, REF6050, TPS7A2033 and ESP32-C3-MINI-1. RP2040, TPS62933, W25Q128JVS, USB-C and crystal come from the KiCad libraries.
