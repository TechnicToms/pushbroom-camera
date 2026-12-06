# Footprints

All footprints are copies in `hardware/lib/pushbroom.pretty`, 3D models (STEP only) in `hardware/lib/3d/` through Git LFS, both referenced via `${KIPRJMOD}`. Choices made with Tom on 2026-11-29.

- Passives 0603, placed with tweezers and reflowed with hot air. Larger only where voltage or DC bias needs it.
- Leadless packages (QFN, SON) wherever the part offers one. Leaded only where nothing else exists.
- Everything SMD, so the boards go through one reflow on one side. Exceptions are noted below.
- 2.54 mm IDC box header for the ribbon between the boards.

## Parts and footprints

| Part | Package | Footprint | Checked against |
| --- | --- | --- | --- |
| TEMD7000X01 | 0805-size, 2 x 1.25 mm | `Vishay_TEMD7000X01_0805` (own) | Vishay doc 81951 rev 1.6, recommended pads 1.0 x 1.45 mm, gap 0.6 mm |
| SST4117 | SOT-23 | `SOT-23` | Linear Systems datasheet, D 1, S 2, G 3 |
| ADG1212 | LFCSP-16 3 x 3 mm (CP-16-21), order ADG1212YCPZ | `LFCSP-16-1EP_3x3mm_P0.5mm_EP1.3x1.3mm` | ADI rev D, pitch 0.5, EP 1.15 to 1.45 mm |
| MUX36S16 | WQFN-32 5 x 5 mm (RTV), order MUX36S16IRTVR | `QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm` | TI SLASED9C, RTV0032E, EP 3.45 mm |
| OPA4323 | TSSOP-14 (PW) | `TSSOP-14_4.4x5mm_P0.65mm` | no leadless version without shutdown pins |
| OPA320 | SOT-23-5 (DBV) | `SOT-23-5` | only package of the single version |
| ADS8860 | VSON-10 3 x 3 mm (DRC), order ADS8860IDRCR | `Texas_DRC0010D_VSON-10-1EP_3x3mm_P0.5mm_EP1.05x2.55mm` (own) | TI land pattern 4218880/A, pads 0.6 x 0.24 mm, EP 1.05 x 2.55 mm |
| REF6050 | VSSOP-8 (DGK) | `VSSOP-8_3x3mm_P0.65mm` | only package |
| TPS7A49 | HVSSOP-8 PowerPAD (DGN) | `Texas_DGN0008D_..._Mask1.57x1.89mm` | TI SBVS121E, DGN0008D, exposed pad 1.57 x 1.89 mm |
| TPS62933F | SOT-583-8 (DRL) | `SOT-583-8` | TI SLUSEA4D, DRL0008A, pads 0.67 x 0.3 mm, rows 1.48 mm apart |
| TPS7A2033 | SOT-23-5 (DBV) | `SOT-23-5` | see note below |
| RP2040 | QFN-56 7 x 7 mm | `QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm` | the RP2040 symbol's own default |
| W25Q128JV | WSON-8 6 x 5 mm, order W25Q128JVPIQ | `WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm` | Winbond rev F, D2 3.40, E2 4.30 mm |
| ESP32-C3-WROOM-02 | module with PCB antenna | `ESP32-C3-WROOM-02` | Espressif datasheet, see antenna below |
| B140, SMAJ15A | SMA (DO-214AC) | `D_SMA` | pad 1 cathode |
| USBLC6-2SC6 | SOT-23-6 | `SOT-23-6` | ST, I/O1 on pins 1 and 6, I/O2 on 3 and 4, GND 2, VBUS 5 |
| Resistors, LED | 0603 | `R_0603_1608Metric`, `LED_0603_1608Metric` | |
| 100n, 10n, 1n C0G, 33n, 15p, 1u | 0603 | `C_0603_1608Metric` | 1u in 25 V X7R for the 10.5 V rail |
| 4.7u | 0805 | `C_0805_2012Metric` | |
| 10u, 10u 25V, 22u | 1206 | `C_1206_3216Metric` | DC bias, keeps at least 2.2 µF at 10.5 V |
| 47u at the REF pin | polymer tantalum, B case 3528 | `C_1210_3225Metric_Polarized` (own) | REF6050 wants 10 to 47 µF and 5 to 100 mΩ ESR, a ceramic has too little ESR. The B case terminals land on the 1210 pads, the copy of the 1210 footprint adds a silk bar at pad 1 (+) |
| 47u 25V polymer | 6.3 x 5.8 mm can | `CP_Elec_6.3x5.8` | |
| 2.2 µH | Coilcraft XAL4020 size | `L_Coilcraft_XAL4020-XXX` | 4 x 4 mm, saturation at least 2 A, DCR at most 50 mΩ (power-design.md) |
| PTC 0.2 A, 0.5 A | 1812 | `Fuse_1812_4532Metric` | pick a part rated at least 16 V when ordering |
| PTC 0.1 A (GPIO header) | 0805 | `Fuse_0805_2012Metric` | Littelfuse 0805L010, 15 V |
| 12 MHz crystal | 3225, 4 pads | `Crystal_SMD_3225-4Pin_3.2x2.5mm` | pads 2 and 4 to ground |
| RESET, BOOTSEL | 4.2 x 3.2 mm tact switch | `SW_SPST_PTS810` | |
| 5k trimmer (VRST) | Bourns 3314J | `Potentiometer_Bourns_3314J_Vertical` | |
| JP1 | 3-pad solder jumper | `SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm` | |
| 12 V input | Phoenix PTSM 2-pole push-in, SMD | `TerminalBlock_Phoenix_PTSM-0,5-2-2,5-V-SMD_...` | the extra pad MP is mechanical only |
| Test points | Keystone 5015 SMD loop | `TestPoint_Keystone_5015_Micro_Mini` | takes a probe hook |
| SWD, turntable, spare inputs, GPIO | 2.54 mm SMD pin headers | `PinHeader_1xNN_P2.54mm_Vertical_SMD_Pin1Left` (SWD, spare inputs), `..._1x04_..._Pin1Right` (turntable, matches the Samtec TSM-104 directly), `PinHeader_2x06_..._SMD` | |
| Ribbon J2, J1401 | 2 x 13 IDC box header, SMD | `IDC-Header_2x13_P2.54mm_Vertical_SMD` | |
| SMA test input | edge mount | `SMA_Samtec_SMA-J-P-H-ST-EM1_EdgeMount` | |
| USB-C | GCT USB4105-GF-A, 16 contacts, USB 2.0 | `USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | same pad names as the HRO TYPE-C-31-M-12 it replaced, chosen because KiCad has its 3D model. Shell tabs are through-hole, every 16-contact socket has them |

Notes.

- TPS7A2033 stays in SOT-23-5. Its leadless version is a 1 x 1 mm X2SON with 0.48 mm pitch, which is hard to align by hand under hot air, and it is a single part.
- OPA4323 stays in TSSOP-14. The only leadless quad is the OPA4323S with shutdown pins in a WQFN-16.
- 3D models. The 1812 PTC uses the 1812 resistor body and the TPS7A49 DGN package the MSOP-8 body with exposed pad (same 3 x 3 mm body and 0.65 mm pitch), both only for the 3D view. The Phoenix terminal and the Keystone test point have no model in KiCad 10.

## Pin numbers of the leadless packages

The QFN and SON packages number their pins differently from the TSSOP the symbols were first drawn for. The symbols in `pushbroom.kicad_sym` now carry the leadless numbers, the drawings themselves did not change. Connectivity was compared pin by pin before and after the change and is identical.

| Part | Pins TSSOP to leadless | Exposed pad |
| --- | --- | --- |
| ADG1212 | IN1 1 to 15, D1 2 to 16, S1 3 to 1, VSS 4 to 2, GND 5 to 3, S4 6 to 4, D4 7 to 5, IN4 8 to 6, IN3 9 to 7, D3 10 to 8, S3 11 to 9, NC 12 to 10, VDD 13 to 11, S2 14 to 12, D2 15 to 13, IN2 16 to 14 | pad 17, must go to VSS (datasheet), here GND |
| MUX36S16 | S1 to S8 on 17 to 24, S9 to S16 on 8 down to 1, D 29, VDD 31, VSS 25, GND 9, A0 15, A1 14, A2 11, A3 10, EN 16, NC 12, 13, 26, 27, 28, 30, 32 | pad 33, to VSS, here GND |
| ADS8860 | same numbers as the VSSOP | pad 11, to GND as TI recommends |
| W25Q128JV | same numbers as the SOIC | pad 9, not connected inside, left open, no vias under it (Winbond) |

The exposed pads are extra hidden pins stacked on the VSS or GND pin of each symbol, so they join that net without changing the drawing.

## ESP32-C3 antenna

The WROOM-02 carries its own PCB antenna, the meander at the narrow end of the module, so nothing extra goes on the board (the WROOM-02U would need a U.FL cable and an external antenna instead). The footprint marks the antenna end and its keep-out zone only as text, it is not a rule area. In the layout the module goes to the outer edge of the controller board with the antenna end overhanging the edge or over a cut-out, and a keep-out rule area (no copper on any layer, no parts) goes under and around the antenna as in the Espressif datasheet. Keep the antenna away from the snap-off edge and from the USB and 12 V cables.

## Photodiode orientation on the focal plane

The TEMD7000X01 land pattern is 2.6 mm long across both pads. The sub-rows have 2.54 mm pitch, so the diodes cannot lie along the line. They lie with their pad axis in scan direction. Along the line each diode then takes 1.45 mm of copper, which leaves 1.09 mm between neighbours. In scan direction the courtyard is 3.2 mm, and the second sub-row sits 3.81 mm behind the first, so 0.6 mm remain between the courtyards of the two sub-rows.

The die sits 0.18 mm off the body centre towards the cathode. With all diodes in the same orientation this is a constant shift of all pixels in scan direction, 0.14 of a line (one line is 1.27 mm on the focal plane), and disappears in the pointing calibration. The fab layer of the footprint marks the 0.23 mm² sensitive area, so the layout can be checked for it.

![TEMD7000X01 footprint](footprints/Vishay_TEMD7000X01_0805.svg)

![ADS8860 DRC footprint](footprints/Texas_DRC0010D_VSON-10-1EP_3x3mm_P0.5mm_EP1.05x2.55mm.svg)
