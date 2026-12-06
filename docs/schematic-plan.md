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
| n = 1 to 8 | unit A to D of the first (1 to 4) and second (5 to 8) OPA4323 | + to MUX_OUTn, − to the unit output, output through 1 kΩ 1 % 0603 to CHn (isolates the cable, limits the current into an unpowered controller) |

Power unit E of each, V+ to 5V_A, V− to GND, 100 nF X7R plus 1 µF next to the IC.

## focal_power.kicad_sch

Input protection

| Ref | Symbol | Value | Connections |
| --- | --- | --- | --- |
| J1 | Screw_Terminal_01x02 | Phoenix PTSM push-in, SMD | pin 1 12V_IN, pin 2 GND |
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
| R8 to R11 | 1 kΩ | A0_IN to A3_IN into A0 to A3, limits the current into the mux logic inputs when the focal plane board is unpowered |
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

## Footprints

All chosen and assigned, see `docs/footprints.md`. The leadless ICs (ADG1212 LFCSP-16, MUX36S16 WQFN-32, ADS8860 VSON-10) changed the pin numbers in the symbols, not the drawings.

## Controller board

Drawn in `hardware/line-sensor/` as the sheet "Controller board" with the sub-sheets ctrl_power, adc, mcu and wifi. ERC clean, every net checked against this section, the focal plane board is unchanged by it. References start at 1001 (10xx power, 11xx ADC, 12xx MCU, 13xx WiFi, 14xx board level).

All nets of the controller carry a C_ prefix (C_GND, C_3V3, C_3V3A, C_5VA, C_5V3REF, C_10V5, C_12V_F). Focal plane board and controller are in one project, and power symbols are global, so without the prefix the PCB editor would connect the two boards across the breakaway tabs. The two grounds meet only through the ribbon cable.

ctrl_power. Same input protection as the focal plane board with a 0.5 A PTC. TPS62933F buck for C_3V3 (RT to GND for 1.2 MHz, EN open with its internal pull-up, 33 nF soft start, 100 nF bootstrap, 2.2 µH, 31.6k and 10k for 3.33 V, 2 x 10 µF plus 100 nF in, 2 x 22 µF plus 100 nF out, PWR_FLAG on C_3V3). Three TPS7A49 for C_5VA (324k), C_5V3REF (35.7k over 10k, both 0.1 %, 5.415 V) and C_10V5 (787k). TPS7A2033 from C_5VA for C_3V3A. Test points on every rail.

adc. Top-level MUX36S16 with S1 to S8 from the ribbon (CH1_IN to CH8_IN), S9 to C_GND, S10 VREF/2 (two 10k 0.1 % from REF_5V, 100 nF), S11 SMA input and S12 to S16 from a spare header, each through 4.7k (R1104 to R1109, docs/protection.md), A0 to A3 from B0 to B3, EN to C_3V3, VDD C_10V5. OPA320 follower on C_5VA, 150 Ω and 1 nF C0G to AINP, AINN to C_GND. ADS8860 with AVDD C_3V3A, DVDD C_3V3, REF from the REF6050 with 47 µF at the REF pin. REF6050 with EN and SS tied to VIN (C_5V3REF), 1 µF at VIN and FILT, OUT_F and OUT_S joined, GND_F and GND_S joined, route the sense pins separately in the layout.

mcu. RP2040 after the minimal design. 100 nF per supply pin, 1 µF at VREG_VIN and VREG_VOUT, DVDD from VREG_VOUT. 12 MHz crystal with 15 pF loads and 1k on XOUT. W25Q128JV QSPI flash (W25Q128JVPIQ, WSON-8), 10k pull-up and BOOTSEL button (1k) on QSPI_SS, RUN with 10k pull-up and reset button, TESTEN to GND, SWD header. USB-C (GCT USB4105) for data and programming only (27 Ω series, 5.1k CC pull-downs, VBUS to a test point, USBLC6-2SC6 ESD protection U1203 on D+, D- and VBUS at the connector). GPIO header with its 3V3 pin through a 0.1 A PTC (F1201). Status LED on GPIO25.

| GPIO | Function | GPIO | Function |
| --- | --- | --- | --- |
| 0 | UART_TX to ESP32 RXD | 11 | CONVST |
| 1 | UART_RX from ESP32 TXD | 12 | SCLK |
| 2 | RST (to all 128 reset switches) | 13 | DOUT |
| 3 to 6 | A0 to A3, first-level mux | 14 | DIN |
| 7 to 10 | B0 to B3, top-level mux | 15, 16 | ESP_EN, ESP_BOOT |
| 17, 18, 19 | STEP, DIR, MOT_EN (turntable) | 25 | status LED |
| 20 to 24, 26 to 29 | spare header | | |

wifi. ESP32-C3-WROOM-02 instead of the MINI-1, because KiCad has a maintained symbol and footprint for it (same chip, 18 x 20 mm). 2 x 22 µF plus 100 nF at 3V3 for the transmit peaks. EN with 10k pull-up, 1 µF delay and control from ESP_EN. IO2 and IO8 pulled up (straps), IO9 pulled up for normal boot and pulled low by ESP_BOOT for download mode. Unused IOs flagged as not connected.

Board level. Ribbon connector with the same pinout as J2 on the focal plane board (CH1_IN to CH8_IN on the odd pins, RST_C on 17, A0_C to A3_C on 19 to 22, rest C_GND), 33 Ω series resistors in RST and A0 to A3, 1M pull-downs on CH1_IN to CH8_IN (100k before 2026-12-06), turntable header (STEP, DIR, EN, GND) with 1k in each signal line and a 10k pull-up on EN to C_3V3, so the TMC2209 stays disabled until the firmware enables it (docs/protection.md).
