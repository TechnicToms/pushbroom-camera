# Protection

What protects the two boards against wrong supplies, ESD, wiring faults and the two boards being powered separately. Reviewed on 2026-12-06, the changes of that day are marked as new.

## Overview

| Where | Threat | Protection | Limit |
| --- | --- | --- | --- |
| 12 V input, both boards | reverse polarity, too high a setting, short | B140 Schottky, PTC (0.2 A focal, 0.5 A controller), SMAJ15A TVS | see `power-design.md` |
| Rails on power-up | switch and mux inputs above their supply | all TPS7A49 share the same soft-start ramp, so 10V5_SW is always above 5V_A and VRST | inherent |
| Ribbon, focal plane board on, controller off | channel buffers feed the controller mux clamp diodes | **new** 1k at each buffer output (R901 to R908, were 75 Ω) | 3.4 mA per line |
| Ribbon, controller on, focal plane board off | RP2040 drives the mux address inputs | **new** 1k in each address line (R8 to R11, were 100 Ω), RST already had 1k | 2.6 mA per line |
| SMA and spare inputs | bench signals above 5 V or below 0 V, ESD | **new** 4.7k in series (R1104 to R1109, R1104 was 100 Ω) | ±20 V continuous, ±47 V briefly |
| USB-C | ESD on D+ and D- | **new** USBLC6-2SC6 at the connector | |
| Turntable header | miswired driver cable, motor supply on a logic pin | **new** 1k in STEP, DIR and MOT_EN | 20 mA from 24 V |
| Turntable enable | motor turns on while the RP2040 boots | **new** 10k pull-up on MOT_EN (TMC2209 EN is active low) | |
| GPIO header | short of the 3V3 pin | **new** 0.1 A PTC F1201 | 0.3 A trip |
| SWD header | | none needed for bench use | |
| Pixel sense nodes | ESD while handling | none on purpose, every protection part adds leakage | handle with a wrist strap |

## Ribbon cable with only one board powered

Each board has its own 12 V input, so during debugging one board will sometimes run while the other is off and the ribbon is still plugged in. An unpowered IC with a signal on its pins powers itself through its input clamp diodes. That is outside the absolute maximum ratings unless the current is limited.

**Focal plane board on, controller off.** The OPA4323 outputs (up to 4.0 V after reset) reach the MUX36S16 inputs of the controller. Its supply is 0 V, so the inputs conduct into C_10V5 through the clamp diodes. With 75 Ω only the short-circuit limit of the OPA4323 set the current, several tens of mA per pin. The MUX36S16 allows 30 mA. With 1k each line carries at most (4.0 − 0.6) V / 1 kΩ = 3.4 mA.

**Controller on, focal plane board off.** The RP2040 drives A0 to A3 with 3.3 V through 33 Ω on the controller and the series resistor on the focal plane board into the logic inputs of eight MUX36S16. With 100 Ω that was (3.3 − 0.6) V / 133 Ω = 20 mA per line. With 1k it is 2.6 mA. RST already had 1k into the 32 ADG1212 (2.6 mA).

**What 1k costs.** Nothing measurable.

- The buffer output drives about 30 pF of cable and traces plus the top mux. 1 kΩ × 46 pF is 46 ns, 16 bit settling takes 11 time constants, 0.5 µs. `sim/readout_adc.cir` gives the same error with 1k as with 75 Ω (−4.4 µV falling, −40 µV rising at a 3 µs slot, the constant part is the op-amp model offset). The first level settling in `sim/readout_first_level.cir` is 17.46 µs falling and 4.57 µs rising with either value. The 1k also isolates the OPA4323 output from the cable capacitance better than 75 Ω did.
- Thermal noise of 1 kΩ is 4 nV/√Hz, against 40 µV rms of the ADC.
- The address lines see about 35 ns edges (1 kΩ into the eight mux inputs and 180 mm of trace). The address changes 16 times per scan with 62 µs per step.

## Test inputs (SMA and spare header)

The top level MUX36S16 runs from 10.5 V, the OPA320 behind it from 5 V. Any signal between about 5.6 V and 10.5 V on a selected test input passes the mux and ends up in the input clamp of the OPA320. Above about 11 V the mux clamps to C_10V5 itself, below about −0.6 V to ground.

Each external input (SMA through R1104, the five spare pins through R1105 to R1109) has 4.7k in series. The ratings are 10 mA into an OPA320 input clamp (SBOS513F, 6.1, input signals beyond the rails have to be current limited to 10 mA) and 30 mA into a MUX36S16 input.

| Input | Current | Where it goes |
| --- | --- | --- |
| +10 V, selected | (10 − 5.6) V / 4.9 kΩ = 0.9 mA | OPA320 clamp into C_5VA |
| +20 V | (20 − 11.1) V / 4.7 kΩ = 1.9 mA | mux clamp into C_10V5, plus up to 1 mA as above |
| −20 V | (20 − 0.6) V / 4.7 kΩ = 4.1 mA | mux clamp from C_GND |
| ±47 V | 10 mA | limit of the OPA320 clamp |

The clamp currents flow into C_5VA and C_10V5, whose TPS7A49 regulators can only source. C_5VA carries a few mA of load (OPA320, the TPS7A2033 for the ADC AVDD, the feedback divider), so 1 mA does not lift it. C_10V5 has almost no load (mux quiescent current and the feedback divider, well below 0.1 mA), so an input above about 11 V held for long pulls C_10V5 up towards the input voltage, until the LDO pass transistor conducts backwards into C_12V_F at about 12 V. Nothing exceeds a rating, but the mux readings are wrong during that time. Keep test signals within 0 to 5 V for measurements and within ±20 V in general.

**Why no clamp diodes.** A BAV199DW (low-leakage diode pair, 5 nA max) to C_5VA and C_GND on each input was drawn first. Three of them, with C_5VA and a ground via each, did not fit next to the mux on the 90 x 46 mm controller (30 router seeds over three placements left 3 to 7 nets open, without them the board routes completely). The 4.7k alone keeps every IC inside its ratings, the diodes would only have taken the current away from the IC clamp structures.

Costs of 4.7k.

- Settling. 4.7 kΩ × about 22 pF (mux drain, OPA320 input) is 0.1 µs, 16 bit in 1.2 µs, inside the 3 µs ADC slot.
- Thermal noise 8.8 nV/√Hz, small against the 40 µV rms of the ADC.
- Mux input leakage (1 to 10 pA typical) times 4.7 kΩ is below 0.1 µV.

The channel inputs CH1 to CH8 need nothing of this, they come from the OPA4323 on 5 V and through 1k.

## USB

The USBLC6-2SC6 (U1203) sits on D+ and D- between the connector and the 27 Ω series resistors, with VBUS on its VBUS pin and its ground on C_GND. Both pins of each line (1 and 6 for D-, 3 and 4 for D+) are on the same net in the schematic, so the connection does not depend on the internal link of the part. Its few pF do not matter at 12 Mbit/s full speed. VBUS only feeds the test point, the controller is powered from its 12 V input.

## Turntable header

STEP, DIR and MOT_EN go to an external driver board that also carries the motor supply (12 to 24 V). A slipped wire puts that supply on an RP2040 pin. 1k in each line limits that to (24 − 3.8) V / 1 kΩ = 20 mA, instead of whatever the supply delivers. A driver input is a few pF plus about 50 pF of cable, 1 kΩ × 50 pF is 50 ns, far below the step pulse length the PIO generates.

The TMC2209 enable input is active low. The RP2040 pins start as inputs with pull-down after reset and stay so in BOOTSEL, so the driver was enabled whenever the controller was not running firmware. R1417 (10k to C_3V3, on the connector side of the series resistor) keeps it disabled until the firmware drives MOT_EN low. Driven low, the input sees 3.3 V × 1k / 11k = 0.3 V.

If the driver board runs its logic (VIO) from 5 V, check its input threshold against 3.3 V. That is independent of the protection.

## GPIO header

Pin 10 of J1203 carries C_3V3. A jumper wire slipping onto ground would pull the buck into current limit and reset the RP2040 and the ESP32. F1201 (Littelfuse 0805L010, 0.1 A hold, 0.3 A trip) opens first and the board keeps running.

## Top mux enable during power-up

The enable pin of the top level MUX36S16 (U1101) is tied to C_3V3, its supply to C_10V5, and the MUX36S16 allows its digital pins only up to VDD + 0.3 V. C_3V3 comes from the buck in 4.8 ms. C_10V5 first had the same 10 nF soft-start capacitor as the other TPS7A49 (14 ms), so for about 10 ms at every power-up EN sat at 3.3 V on an unpowered mux and fed C_10V5 through its input diode (about 8 mA, below the 30 mA current limit but outside the voltage rating). C1021 is now 1 nF, C_10V5 comes up in 1.4 ms, before C_3V3. With a slowly rising lab supply both rails follow the input, and C_10V5 stays above C_3V3 because its LDO only drops a few hundred mV.

## ADC input during power-up

The ADS8860 allows AINP up to REF + 0.3 V and gives no current rating (data sheet SBAS569B, 7.1). The OPA320 runs from C_5VA, the reference from its own rail. While the REF6050 charges its 47 µF after power-up, the driver output can be above REF + 0.3 V if the selected mux input carries a signal. The current is limited by the 150 Ω kickback resistor to below (4.0 − 0.3) V / 150 Ω ≈ 25 mA, flows into the reference capacitor and falls as the reference comes up within a few ms.

This only happens when the focal plane board is already running (the controller pulls the channel inputs to 0 V through its 1M resistors when the focal plane board is off), and the address lines start at 0, which selects CH8. No hardware change, but the bench rule is to switch on the controller before or together with the focal plane board, for example both from one lab supply.

## Handling

The 128 sense nodes are bare gates and photodiode cathodes with no protection, on purpose (`CLAUDE.md`, leakage). Populate and probe the focal plane board with a wrist strap and on a grounded mat, and store it in an antistatic bag.
