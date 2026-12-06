# Post-layout analysis

Parasitic capacitances of the routed focal plane board and controller, taken from the committed layout (commit 491af43), and the simulations re-run with them. Updated 2026-12-04 after the guard was extended under the whole photodiode cathode pad: sense nodes extracted again for all 128 pixels, PIX lines checked on four nets. The extraction tools are in `analysis/postlayout/`, the per-pixel tables in `docs/post-layout/`.

## Summary

| Quantity | Before layout (simulation assumption) | From the layout |
| --- | --- | --- |
| Board capacitance on the sense node, effective | 1.0 pF | 0.36 to 0.53 pF, mean 0.45 pF (0.58 to 0.75 pF before the full cathode guard) |
| Sense node capacitance in total (C_eff in the pixel sim) | 4.27 pF | 3.64 to 3.81 pF |
| Conversion gain at the follower output | 34.4 nV/e- | 38.5 to 40.3 nV/e-, mean 39.4 nV/e- |
| Output swing at 250 pA in 18.8 ms | 1.01 V | 1.13 to 1.18 V |
| Pixel to pixel gain spread from the layout | none | 4.5 % peak to peak, two classes |
| Crosstalk between neighbouring sense nodes | not modelled | at most 1.1 fF, 0.03 % of the node |
| PIX node capacitance on the board | 0 (only the 2.4 pF mux input) | 4.6 to 9.1 pF, mean 6.6 pF, plus the mux input |
| First mux level settling to 1/2 LSB, falling / rising | 13.0 µs / 3.1 µs | 17.5 µs / 4.6 µs for the largest PIX node |
| Readout time per line (reset plus signal scan, 1.5x margin) | 1.78 ms | 1.99 ms, 4.4 % of the 45 ms line time |
| ADC driver, kickback filter and reference paths | not modelled | parasitics far below the parts, no change |

The layout is better than assumed on the sense node and slightly worse on the PIX lines. Both stay well inside the timing and noise budgets.

The main simulations now use these values, sim/pixel_3t.cir the mean board capacitance (0.45 pF) and sim/readout_first_level.cir the largest PIX node (9.1 pF), so their plots and the numbers in CLAUDE.md are post-layout.

## Method

**Field solver.** A 2D finite-volume electrostatic solver (`analysis/postlayout/fd2d.py`) computes the capacitance per unit length of a cross-section through all four copper layers of the JLC04161H-7628 stackup.

| Layer | Thickness | Material |
| --- | --- | --- |
| L1 copper | 35 µm | covered by 15 µm solder mask, εr 3.8 |
| prepreg 7628 | 0.2104 mm | εr 4.4 |
| In1 copper | 15.2 µm | |
| core | 1.065 mm | εr 4.6 |
| In2 copper | 15.2 µm | |
| prepreg 7628 | 0.2104 mm | εr 4.4 |
| L4 copper | 35 µm | solder mask as on L1 |

The grid is 10 µm across and 5 µm vertically near the copper. For a 0.15 mm trace on L1 over a solid In1 plane, with zero copper thickness and no solder mask, it gives 71.3 fF/mm against 70.9 fF/mm from the Hammerstad-Jensen microstrip formula (0.6 % apart). Halving the grid changes the result by 0.7 %. With the real 35 µm copper the value rises to 74.5 fF/mm, and the solder mask in the gaps brings it to 85.6 fF/mm. The solder mask is the least certain input (its thickness in the gaps and its εr vary by board house), so absolute values carry about ±10 %. Differences between pixels are much more accurate than that, because every pixel sees the same stackup.

**Sampling the layout.** For every trace segment a cross-section is cut every 0.1 mm, perpendicular to the segment, 3 mm wide. Every piece of copper on the four layers that the cut crosses becomes a conductor, labelled by its net. Pads are cut in both directions. The parallel plate part is counted once (C = C_lengthwise + C_crosswise - C_area), so all four pad edges get their fringe field. About 12,000 distinct cross-sections are solved for the sense nodes (25 min) and 48,000 for the PIX nodes (90 min).

**What the 2D cut misses.** Corners and the ends of short pieces are 3D, so are the via barrels. Those parts are small here because the sense nodes are long traces and flat pads. The estimated error of the method on top of the stackup uncertainty is a few per cent.

**Effective capacitance.** The guard patch under each sense trace is driven by the pixel's own follower output, which moves with gain 0.92 (sim/pixel_3t.cir). A capacitance C_guard between the node and its guard therefore acts like 0.08 x C_guard. The effective board capacitance on the sense node is C_total - 0.92 x C_guard.

## Sense nodes

Each sense node is the photodiode cathode pad, the JFET gate pad, the ADG1212 switch pin and a 0.15 mm L1 trace between them. The guard patch on In1 is 0.75 mm wide and runs under the trace. Since 2026-12-04 it also covers the whole cathode pad plus 0.3 mm on every side. The tables below are for that layout unless they say otherwise.

| | min | mean | max |
| --- | --- | --- | --- |
| trace length | 10.5 mm | 14.2 mm | 17.2 mm |
| C_total (all copper of the node to everything) | 1.58 pF | 1.91 pF | 2.19 pF |
| C to the own guard | 1.30 pF | 1.59 pF | 1.82 pF |
| C to ground and supplies | 0.27 pF | 0.33 pF | 0.39 pF |
| C to other PIX lines | 7 fF | 17 fF | 28 fF |
| C to signal lines (RST) | 0 | 6 fF | 18 fF |
| C to other sense nodes | 0 | 1 fF | 1 fF |
| **effective board capacitance** | **0.36 pF** | **0.45 pF** | **0.53 pF** |
| effective, guard under the trace only (first routing) | 0.58 pF | 0.67 pF | 0.75 pF |

![sense nodes](../sim/plots/postlayout_sense_nodes.svg)

**Compared with the estimate in pcb-layout.md.** pcb-layout.md expected 0.06 to 0.1 pF to remain with the guard. That estimate counted only the trace and only its parallel plate part over the guard. The pads and the fringe field past the 0.75 mm guard, which are not bootstrapped, made up the 0.58 to 0.75 pF found on the first routing.

**Two classes.** The cell routing gives two trace lengths. Pixel positions 1, 4, 5, 8, 9, 12, 13 and 16 have 17.2 mm traces and 0.51 to 0.53 pF. Positions 2, 3, 6, 7, 10, 11, 14 and 15 have 10.5 or 11.8 mm and 0.36 to 0.39 pF. Inside a class the 8 channels agree to ±0.01 pF, because every channel is routed the same way.

**Where the remaining capacitance sat on the first routing.** For a long pixel (D101) and a short one (D102), guard under the trace only:

| Part of the node | to the guard | to ground | the ground part costs |
| --- | --- | --- | --- |
| trace, 17.2 mm / 10.5 mm | 1.03 / 0.56 pF | 0.22 / 0.15 pF | fringe field that reaches past the 0.75 mm guard to the In1 plane and the L1 ground flood |
| photodiode cathode pad | 0.20 / 0.17 pF | 0.29 / 0.29 pF | the guard covers only part of the pad |
| JFET gate pad | 0.25 / 0.27 pF | 0.07 / 0.04 pF | |
| ADG1212 switch pin | 0.08 / 0.09 pF | 0.04 / 0.04 pF | |

The cathode pad was the largest single part, 0.29 pF to ground in every pixel. The guard now covers the whole pad, and the effective board capacitance fell by 0.22 pF in every pixel (0.215 to 0.228 pF), a little less than the 0.27 pF estimated, because part of the pad field now ends on the guard edge. What is left is mostly the trace fringe, so the two classes remain. Widening the guard under the trace from 0.75 to about 1.0 mm would take part of that fringe and shrink the difference between the classes. It is not necessary, see below.

**Effect on the pixel (sim/postlayout_pixel.cir).** The netlist is the pixel of sim/pixel_3t.cir with the board capacitance swept, 250 pA, CDS samples at 21.1 ms and 39.9 ms.

| Board capacitance | C_eff | dV_out | follower gain | conversion gain |
| --- | --- | --- | --- | --- |
| 1.0 pF (old assumption) | 4.27 pF | 1.008 V | 0.917 | 34.4 nV/e- |
| 0.364 pF (shortest trace) | 3.64 pF | 1.182 V | 0.915 | 40.3 nV/e- |
| 0.450 pF (mean) | 3.73 pF | 1.155 V | 0.916 | 39.4 nV/e- |
| 0.533 pF (longest trace) | 3.81 pF | 1.130 V | 0.916 | 38.5 nV/e- |
| 0.667 pF (mean, first routing) | 3.94 pF | 1.092 V | 0.916 | 37.2 nV/e- |

The signal is 15 % larger than planned on average (6 % more than with the first routing). Full well in volts is unchanged (the photodiode clamps at the same voltage), so full well in electrons drops by the same 15 %, to about 77 million electrons for 3.3 V at the sense node (3.3 V / 43 nV per electron). The two classes differ by 4.5 % in gain. That is a fixed pattern with a period of 4 pixels, removed by the per-pixel flat field calibration that the plan already has. The smaller fixed capacitance dilutes the junction nonlinearity a little less. sim/pixel_3t.cir with 0.45 pF gives 2.8 % sensitivity change from 50 to 500 pA (1.8 % with the old 1 pF), also removed by the calibration.

**Crosstalk and feedthrough.**

- The largest coupling between two sense nodes is 1.1 fF (D807 and D808). Against about 3.7 pF that is 0.03 % of the neighbour's signal, about 0.9 mV for a full 3 V swing. Optical crosstalk through the lens is far larger.
- The reset line RST couples at most 5 fF into a sense node. When the switches open, RST falls by its logic swing and pulls the node down by 5 fF x 3.3 V / 4 pF, about 4 mV. That adds to the switch charge injection (0.3 pC, about 75 mV) as a per-pixel offset that CDS removes.
- One unconnected pin of an ADG1212 (U601 pin 10, NC) sits 12.6 fF from the D604 sense node. It floats and carries no signal, so it only adds a little capacitance.

## PIX lines

Each PIX node is the JFET source, the 220k load, a short L1 stub in the cell, a via, the line on L4 to the mux input in the mux band, and the guard patch on In1 under the pixel's own sense trace. Row A and row B lines both run on L4 for most of their length.

The table and plots below are from the first routing. After the guard was extended under the cathode pad, four PIX nets were extracted again (CH1 PIX1 and PIX2, CH6 PIX1, CH8 PIX1). They changed by -0.07 to +0.13 pF, inside the accuracy of the method. The largest stays at 9.04 pF, so the 9.1 pF case in sim/readout_first_level.cir and the settling numbers still hold.

| | min | mean | max |
| --- | --- | --- | --- |
| L1 length | 3.5 mm | 7.2 mm | 10.8 mm |
| L4 length, row A | 13.3 mm | 23.3 mm | 48.7 mm |
| L4 length, row B | 30.3 mm | 35.4 mm | 46.6 mm |
| guard patch area | 8.9 mm² | 11.8 mm² | 14.3 mm² |
| C of the node to everything else | 4.56 pF | 6.59 pF | 9.09 pF |
| of that, guard to own sense node | 1.08 pF | 1.37 pF | 1.60 pF |
| of that, to the other PIX lines | 0.22 pF | 0.91 pF | 1.63 pF |
| largest coupling to a single other PIX line | 0.16 pF | 0.57 pF | 1.39 pF |

![PIX lines](../sim/plots/postlayout_pix_lines.svg)

The node capacitance follows the line length. The longest node is CH6 PIX1 with 58.7 mm of line and 9.09 pF. All channels look alike (mean 6.4 to 6.7 pF, maximum 8.7 to 9.1 pF). Roughly half of the total is the L4 line, a fifth is the guard to its own sense node, and the rest is the guard patch to the ground plane around it, the L1 stub and the pads.

The sense node counts here as fixed (0 V), as in the first-level netlist, where it is an ideal source. On the board it floats. The guard to sense capacitance then sits in series with the rest of the sense node (about 4 pF incl. the junction, gate and switch), so it loads the PIX node with about 1.0 pF instead of 1.37 pF. The simulation below is therefore slightly pessimistic.

**Coupling between PIX lines.** Neighbouring L4 lines couple with up to 1.4 pF. Every PIX line is driven by its own follower, so this is no static crosstalk. When the mux connects a pixel, its PIX node jumps by the charge sharing with the 14 pF mux drain and pushes its neighbours by at most C_c / C_node, about 15 %. Their followers pull them back within a fraction of a microsecond (output resistance of the follower, a few kΩ to a few tens of kΩ, times about 7 pF), long before the mux reaches them. It only adds to the load the follower sees, and that is already in the node capacitance above.

**Effect on the first mux level (sim/postlayout_first_level.cir).** The circuit is sim/readout_first_level.cir. Each PIX node gets the extracted capacitance on top of the 2.4 pF mux input, once the mean and once the largest value for all 16 pixels.

| PIX node | falling step 4.0 to 0.5 V | rising step 0.5 to 4.0 V |
| --- | --- | --- |
| mux input only (original) | 13.0 µs | 3.1 µs |
| plus 6.6 pF (layout mean) | 16.3 µs | 4.2 µs |
| plus 9.1 pF (largest node) | 17.5 µs | 4.6 µs |

![first level](../sim/plots/postlayout_first_level.svg)

Falling stays the slow direction. The JFET nearly turns off and the 220k load discharges the mux drain (14 pF) together with the selected PIX node. More capacitance on the node stretches that.

With the timing of sim/plot_sim.py (1.5x margin on the 17.5 µs and on the 3 µs ADC slots) one address step takes 62 µs instead of 56 µs. A scan of 128 pixels takes 1.00 ms, reset plus signal scan 1.99 ms per line. That is 4.4 % of the 45 ms line time, so the 220k load can still stay and the constant current load remains optional.

## Controller ADC path

Track lengths from pad to pad along the copper (`analysis/postlayout/adc_paths.py`). The 0.2 mm tracks have about 94 fF/mm to the plane (solver), about 0.43 nH/mm and 2.5 mΩ/mm.

| Path | Length | Parasitics | Compared with |
| --- | --- | --- | --- |
| mux D (U1101 pin 29) to OPA320 input | 1.2 mm | 0.2 pF incl. pads | 14 pF mux drain, 4 pF op-amp input in sim/readout_adc.cir |
| OPA320 output to R1101 | 4.3 mm, 2 vias | 0.5 pF | driven by the op-amp, in series with 150 Ω |
| R1101 to AINP | 3.0 mm | 0.3 pF | 1 nF C0G kickback capacitor |
| C1103 (1 nF) to AINP | 1.4 mm | 0.6 nH | the 59 pF sampling capacitor charges from C1103 |
| REF6050 output to C1107 (47 µF) | 8.3 mm, now 0.7 mm between the pads | 3.6 nH, 20 mΩ before | output capacitor of the reference |
| C1107 to ADS8860 REFIN | 2.8 mm, now 1.1 mm between the pads | 1.2 nH, 7 mΩ before | reference charge per conversion |
| C1105 (3V3A decoupling) to AVDD | 5.8 mm, now 1.9 mm | 2.5 nH before | |

The signal path parasitics are two to three orders below the parts they sit next to, so sim/readout_adc.cir stays as it is and the 3 µs ADC slot keeps its margin.

Two things were worth a look, neither a known problem. Both are fixed since (2026-12-04, see docs/pcb-layout.md, Reference and ADC):

- **REF6050 output capacitor.** C1107 sits 8.3 mm of track from the REF6050 output. The reference datasheet asks for the output capacitor close to the OUT pins. 3.6 nH and 20 mΩ are small next to the 47 µF, so it should not matter, but a shorter and wider connection is cheap.
- **ADC supply decoupling.** The AVDD decoupling capacitor is 5.8 mm of track from the pin. The ADS8860 draws its current in short bursts, a closer capacitor keeps that loop small.

C1107 itself is 2.8 mm from REFIN and C1103 1.4 mm from AINP, both close enough.

## Channel lines and ribbon

The channel buffer outputs run 8 to 36 mm on the focal plane board (CH5 is the longest, 36 mm) and 12 to 15 mm on the controller to the top mux. At about 0.1 pF/mm that is at most 5.5 pF per channel including pads. sim/readout_first_level.cir lumps cable and traces into 30 pF. That leaves about 24 pF for the ribbon cable, enough for roughly 0.4 m of 1.27 mm flat cable with ground wires between the signals (50 to 60 pF/m). With a longer cable, raise ccab in the netlist and check the settling again. The 1 kΩ series resistor isolates the OPA4323 output from the cable capacitance (75 Ω before 2026-12-06, see docs/protection.md).

## Approximations

- 2D cross-sections. 3D effects at corners, pad ends and via barrels are estimated, not solved. Expected error a few per cent.
- The solder mask (15 µm, εr 3.8) raises all values by about 15 %. Its real thickness in the gaps is not known, so absolute values carry about ±10 %. Ratios between pixels do not depend on it.
- Package capacitances (JFET gate, switch off capacitance, photodiode junction) stay as in the device models. The extraction covers only copper.
- The follower gain of 0.92 for the bootstrapped guard is the simulated value. A lower real gain would raise the effective capacitance by C_guard x (0.92 - gain), for example 0.07 pF at a gain of 0.87.
- The ADC path values use per-length numbers of isolated tracks over a plane, not a full extraction.
