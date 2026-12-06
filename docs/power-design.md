# Power design, first board set

Values for the schematic of the focal plane board and the controller board. On the controller all rails carry a C_ prefix in the schematic (C_3V3, C_5VA, C_5V3REF, C_10V5, C_3V3A, C_GND), see `docs/schematic-plan.md`. Both boards run from the same 12 V lab supply, each through its own input. The ribbon cable between them carries signals and several ground wires but no supply, so the pulsed buck and WiFi currents of the controller never flow through the analog ground of the focal plane board, and both boards still work after snapping them apart.

## Why the pixels need a quiet, stiff rail

The SST4117 drain sits on the supply, and its gate-drain capacitance (about 1.5 pF) couples that supply onto the 3.7 pF sense node by 1.5 / 3.7 ≈ 40 %, about 37 % at the output. CDS only removes what stays constant between the two samples 18.8 ms apart. It passes 50 Hz at about 38 % and 100 Hz at about 75 %.

- Noise. A lab supply with about 1 mV rms would give about 320 µV at the output, more than the pixel shot noise (180 µV). The TPS7A49 at 5 V has 21 µV rms (10 Hz to 100 kHz, C_NR = C_FF = 10 nF) and 72 dB PSRR at 120 Hz, which gives about 7 µV at the output.
- Stiffness. Each JFET drain current follows its pixel signal (I_D = V_out / 220k). Under uniform light all 128 pixels together change by about 0.6 mA during an exposure. Any series resistance in the drain rail turns that into a scene-dependent offset on every pixel. A 10 Ω filter resistor would give 6 mV on the rail and 2 mV at the outputs, so the 5V_PIX rail gets no series resistor or ferrite, and it runs as a plane or wide pour along the whole line. A 0.2 mm trace over 175 mm would already add about 0.4 Ω (about 40 µV at the outputs). The 10 µA current-sink load would remove this effect entirely, since the drain current would no longer depend on the signal.
- The op-amps (OPA4323, OPA320) reject supply noise by 94 dB or more and are uncritical, but they get their own rail so their load transients cannot reach the sense nodes.

## Input protection (both boards)

| Element | Focal plane board | Controller board | Purpose |
| --- | --- | --- | --- |
| Reverse polarity | Schottky B140 (40 V, 1 A) | Schottky B140 | about 0.4 V drop, 12 V supply has the headroom |
| Fuse | PTC, 0.2 A hold | PTC, 0.5 A hold | trips if the TVS conducts or on a short |
| TVS | SMAJ15A (15 V standoff, 16.7 V breakdown) | SMAJ15A | clamps an accidentally high supply setting, then the PTC trips |
| Bulk | 47 µF 25 V aluminium polymer | 47 µF 25 V aluminium polymer | damps the lab cable inductance against the ceramic input capacitors |

After the diode the input is about 11.6 V. Every part on the boards then sees at most the TVS clamp for a short time. All IC supplies sit behind regulators, so a wrong setting up to 36 V only reaches the TPS7A49 inputs (35 V operating) and the buck (30 V).

## Rails

| Rail | Board | Regulator | Voltage | Load | Supplies |
| --- | --- | --- | --- | --- | --- |
| 5V_PIX | focal | TPS7A49 | 5.02 V | ≈ 3 mA | 128 JFET drains, VRST divider |
| 5V_A | focal | TPS7A49 | 5.02 V | ≈ 15 mA | 2 x OPA4323, VRST buffer |
| 10V5_SW | focal | TPS7A49 | 10.51 V | ≈ 1 mA, 7 mA during reset | 32 ADG1212, 8 MUX36S16 |
| 3V3_D | controller | TPS62933F buck | 3.33 V | 50 mA typ, 450 mA peak | RP2040, flash, ESP32-C3, ADC DVDD |
| 5V_A | controller | TPS7A49 | 5.02 V | ≈ 4 mA | OPA320 driver, feeds 3V3_A |
| 3V3_A | controller | TPS7A2033 (fixed) | 3.3 V | ≈ 2 mA | ADS8860 AVDD |
| 5V3_REF | controller | TPS7A49 | 5.42 V | ≈ 1 mA | REF6050 input |
| 10V5_SW | controller | TPS7A49 | 10.51 V | < 1 mA | top-level MUX36S16 |

Six TPS7A49 in total, one part number for every adjustable linear rail.

Notes on the choices.

- 10V5_SW instead of raw 12 V. The ADG1212 allows 5 to 16.5 V (25 V absolute) and the MUX36S16 needs 10 to 36 V. A regulated 10.5 V keeps both within range even if the lab supply is set too high, and it is quieter than a filtered raw input. 10.5 V sits 5 % above the MUX36S16 minimum. With the TPS7A49 overall accuracy of ±2.5 % and 1 % resistors the worst case is 10.06 to 10.96 V, still above the 10 V minimum. The ADG1212 specs are given at 12 V, the off capacitance and leakage at 10.5 V should be similar, to be confirmed on the first channel. Both parts keep VIH = 2.0 V, so the RP2040 drives them directly.
- 5V3_REF. The REF6050 input window is 5.3 to 5.5 V (6 V absolute, datasheet SBOS708C). R1 = 35.7k and R2 = 10k, both 0.1 %, give 5.415 V nominal. The TPS7A49 output accuracy at 25 °C is ±1.5 % (SBVS121E 6.5), which keeps the rail at 5.33 to 5.50 V, inside the window. The first divider (35.2k, 5.356 V) was checked against the reference voltage tolerance only and could fall to 5.28 V with the output accuracy, below the REF6050 minimum (pre-order review, 2026-12-06). With a 1 % R2 the rail could leave the window, so R2 must be 0.1 % as well. The 10k is the same part as R1102 and R1103. The divider current is 118 µA, which the regulator does not mind. C_FF stays 10 nF, its zero sits at about 450 Hz, so the feed-forward lowers the reference noise only above that. That does not matter here, the REF6050 rejects its input noise.
- 5V_A on the controller stays at 5.0 V and not 5.3 V, so the OPA320 output cannot exceed the ADS8860 input limit of VREF + 0.1 V.
- Lab supply at about 13 V. At 12 V the B140 and the PTC leave about 11.6 V, and the TPS7A49 specifies its full accuracy from VOUT + 1 V, 11.5 V for the 10.5 V rails. 13 V stays well below the 15 V standoff of the SMAJ15A.
- VRST at about 3.0 to 3.1 V, set with RV1. JFETs at the high end of the SST4117 range (VGS(off) down to −1.8 V) sit with their source near 5 V after a 3.5 V reset and leave saturation. In ngspice the follower gain then falls to 0.37 to 0.63, against 0.91 to 0.96 at 3.1 V (pre-order review, 2026-12-06). A lower VRST also lowers the photodiode reverse bias and its dark current.
- VRST needs no special supply. Its noise is frozen into the sense node when the switches open and appears in both CDS samples.

## TPS7A49 values

V_OUT = V_FB × (1 + R1 / R2), V_FB = 1.185 V, R2 at most 237 kΩ. R2 = 100 kΩ gives 11.8 µA divider current, the 10 kΩ of 5V3_REF 118 µA.

| Output | R1 | R2 | Nominal |
| --- | --- | --- | --- |
| 5V_PIX, 5V_A | 324 kΩ | 100 kΩ | 5.024 V |
| 5V3_REF | 35.7 kΩ 0.1 % | 10 kΩ 0.1 % | 5.415 V |
| 10V5_SW | 787 kΩ | 100 kΩ | 10.51 V |

Per regulator. C_IN 10 µF and C_OUT 10 µF ceramic (X7R, ESR below 200 mΩ, rated so the DC bias derating still leaves at least 2.2 µF). C_NR/SS = 10 nF (lowest noise, soft-start t_SS = 1.4 ms/nF × 10 nF = 14 ms), except C1021 of C_10V5 on the controller with 1 nF (1.4 ms). The enable pin of the top mux U1101 sits on C_3V3, which the buck brings up in 4.8 ms. With 14 ms on C_10V5 the enable would be above the mux supply for about 10 ms at every power-up (the MUX36S16 allows VDD + 0.3 V). The mux supply noise does not matter for the signal. C_FF = 10 nF from OUT to FB. PowerPAD to the ground plane. Worst-case dissipation is 5V_A on the focal board, (11.6 − 5.0) V × 15 mA ≈ 0.1 W, about 6 °C rise with 63 °C/W.

## TPS62933F buck, 12 V to 3.3 V

| Item | Value | Note |
| --- | --- | --- |
| Switching frequency | 1.2 MHz | RT pin tied to GND |
| Feedback | R_FBT 31.6 kΩ, R_FBB 10 kΩ | V_OUT = 0.8 V × (1 + 31.6/10) = 3.33 V |
| Inductor | 2.2 µH, shielded, I_sat ≥ 2 A, DCR ≤ 50 mΩ, about 4 x 4 mm | datasheet table for 3.3 V at 1.2 MHz |
| Ripple current | ΔI_L = (12 − 3.3) / (2.2 µH × 1.2 MHz) × 3.3/12 ≈ 0.91 A | forced continuous mode, so the current goes negative at light load, which is fine |
| Peak inductor current | ≈ 0.9 A at 0.45 A load | well below I_sat |
| Output capacitor | 2 x 22 µF 10 V X7R 1206 plus 100 nF | about 30 µF effective at 3.3 V (datasheet typical 30 µF, minimum 10 µF) |
| Output ripple | ΔI_L / (8 f C) ≈ 3 mV | |
| Input capacitor | 2 x 10 µF 25 V X7R 1206 plus 100 nF next to VIN and GND | plus the 47 µF bulk at the board input |
| Bootstrap | 100 nF from BST to SW | |
| Soft start | C_SS 33 nF, t_SS = 33 nF × 0.8 V / 5.5 µA ≈ 4.8 ms | |
| Enable | floating (internal pull-up), pad for an optional UVLO divider | |

Layout per datasheet. Keep the input capacitor loop (VIN, GND, capacitors) as small as possible, keep the SW node short, route the feedback from the output capacitor away from the inductor, and place the buck at the far end of the controller board, away from the analog input connector.

## TPS7A2033 for the ADC

Fixed 3.3 V, SOT-23-5, input from controller 5V_A (1.6 to 6 V allowed), 7 µV rms, 95 dB PSRR at 1 kHz. 1 µF at the input and 1 µF at the output as close as possible, plus the 1 µF the ADS8860 needs at AVDD.

## Power budget

| Board | 12 V input current | Mostly from |
| --- | --- | --- |
| Focal plane | ≈ 20 mA, 27 mA during reset | buffers, JFETs, switches |
| Controller | ≈ 25 mA typical, ≈ 160 mA during WiFi transmit | buck for RP2040 and ESP32-C3 |

A 12 V lab supply with 0.5 A current limit covers both boards with margin.

## Sources

- TPS7A49 datasheet SBVS121E, https://www.ti.com/lit/gpn/tps7a49
- TPS6293x datasheet SLUSEA4D, https://www.ti.com/lit/gpn/tps62933
- TPS7A20 datasheet SBVS338H, https://www.ti.com/lit/gpn/tps7a20
- REF60xx datasheet SBOS708, https://www.ti.com/product/REF6050
