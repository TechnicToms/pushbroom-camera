# Simulations

SPICE netlists for the pixel and readout chain, run with ngspice.

## Install

- Linux (Debian or Ubuntu) `sudo apt install ngspice`
- Mac `brew install ngspice`

Check with `ngspice --version`. The netlists are tested with ngspice 45, older versions may lack `alterparam`.

## Run the 3T pixel

Always run from the repo root, the netlist writes to `sim/out/` relative to it.

Batch mode prints the summary table and exits.

```
ngspice -b sim/pixel_3t.cir
```

The lines starting with `sn1 =`, `out1 =` and so on are the raw measurements. The table at the end is what matters.

| Column | Meaning |
| --- | --- |
| iph | photocurrent for this run |
| dV_sn | sense node drop between the CDS samples (21.1 ms and 39.9 ms) |
| dV_out | same at the follower output, this is what the ADC sees |
| follower gain | dV_out / dV_sn |
| C_eff | effective sense node capacitance, iph x 18.8 ms / dV_sn |
| VGS after reset | JFET gate to source voltage, must stay below about -0.15 V |

Interactive mode runs the same sweep and then leaves you at the `ngspice` prompt.

```
ngspice sim/pixel_3t.cir
```

Useful commands at the prompt

```
plot v(sn) v(out) v(rc)/5          waveforms of the last run (1 nA)
alterparam iph = 250p              change a parameter
reset                              reload the circuit with it
tran 5u 41m                        run again
plot v(sn) v(out)
quit
```

If `plot` does not open a window on the Mac, install gnuplot (`brew install gnuplot`) and use `gnuplot pl v(sn) v(out)` instead. The waveforms of every sweep point are also in `sim/out/pixel_3t_iph_*` as plain text columns (time, v(sn), v(out), v(rc)) for plotting in Python.

## Reset switch comparison

```
ngspice -b sim/reset_compare.cir
```

Runs the same pixel with four reset switch variants (ideal, TMUX1112, ADG611, ADG1212). Each switch is reduced to its charge injection, its off capacitance on the sense node and its off leakage. The numbers and their sources are listed at the top of the netlist, the circuit is drawn in `reset_compare.svg`. The table shows the reset level, the output swing at 250 pA, the effective sense node capacitance and the dark signal per 20 ms frame.

## Readout chain

```
ngspice -b sim/readout_first_level.cir
ngspice -b sim/readout_adc.cir
```

Part A (`readout_first_level.cir`) steps a MUX36S16 through 16 pixels whose follower outputs alternate between 4.0 V and 0.5 V and records the OPA4323 channel buffer output. Part B (`readout_adc.cir`) switches the top-level MUX36S16 between 0.45 V and 4.0 V into the OPA320 driver, the 150 Ω and 1 nF kickback filter and the ADS8860 sampling capacitor, and measures the held sample for slot lengths from 1.5 to 8 µs. The op-amps are behavioural models in `models/readout.lib` (gain-bandwidth, slew rate, input capacitance, second pole, rails), not vendor models. Results with the largest PIX node capacitance of the routed layout, first level 4.6 µs rising and 17.5 µs falling to 1/2 LSB, ADC slot 3 µs, 1.99 ms readout per line with 1.5x margin (3.1 µs, 13.0 µs and 1.78 ms before layout).

## Result plots

Every simulation has a drawing of its circuit next to the netlist (`pixel_3t.svg`, `reset_compare.svg`, `readout_chain.svg` for both readout netlists) and plots of its results in `plots/`, so the results can be read without running anything.

| Plot | Shows |
| --- | --- |
| `plots/pixel_3t_waveforms.svg` | sense node and output over two frames for 0 to 1 nA, reset pulses, CDS sample instants |
| `plots/pixel_3t_transfer.svg` | output swing versus photocurrent, saturation at 1 nA, sensitivity versus photocurrent |
| `plots/reset_compare.svg` | sense node discharge, output swing and leakage for the four reset switch variants |
| `plots/readout_first_level.svg` | channel buffer output during one scan of 16 pixels, settling to 1/2 LSB for rising and falling steps |
| `plots/readout_adc.svg` | top mux, driver filter node and ADC sampling capacitor over three slots, sample error versus slot length |
| `plots/readout_timing.svg` | timing of one address step and the resulting readout time per line |

The plots are made by `plot_sim.py` from the waveform files in `out/`. After changing a netlist, regenerate them.

```
python3 sim/plot_sim.py --run          runs all netlists, then plots
python3 sim/plot_sim.py --run pixel_3t only one simulation
uv run sim/plot_sim.py --run           same with uv, it installs matplotlib and numpy itself
```

## Simulating in KiCad

The same pixel is drawn in `hardware/pixel-proto/pixel-proto.kicad_sch` and simulated with KiCad's built-in ngspice. The simulator setup (transient 5u / 41m, traces of `/sn`, `/out` and the reset pulse) is stored in `pixel-proto.wbk`. Open the schematic, then Inspect, Simulator, and press Run. At 250 pA the output should drop by about 1.10 V between 21.1 ms and 39.9 ms. The schematic keeps the 1 pF board estimate from before layout, `pixel_3t.cir` now uses the 0.45 pF of the routed board and gives 1.26 V.

Sources (VDD5, VDD12, VRST1, VRC1, I1, I2) and CBRD only exist for the simulation and are excluded from the board.

### Things that went wrong once

- Model paths. The Simulation Model dialog stores an absolute path that breaks on the other machine. Set the `Sim.Library` field directly (symbol properties or Tools, Edit Symbol Fields) to `${KIPRJMOD}/../../sim/models/pixel.lib`. Plain `../../sim/models/pixel.lib` works too.
- Photodiode pins. `Device:D_Photo` has pin 1 = K (cathode) and pin 2 = A (anode), so `Sim.Pins` must be `1=K 2=A`. Swapped, the diode is forward biased at reset.
- Multi-unit symbols. Exclude from simulation acts on the whole component in the KiCad simulator, it takes the flag of the first unit it finds. Ticking it on the ADG1212 power unit silently removed the switch as well, so the sense node never reset. Leave the flag off and control what is simulated through `Sim.Pins`, pins that are not mapped stay out of the netlist. The library symbol maps unit A (`1=IN 2=D 3=S`). To simulate another switch unit, change its `Sim.Pins`, for unit B `16=IN 15=D 14=S`.
- Duplicate names. Two sources with the same reference (both were `VDD`) stop ngspice with an error. Run Tools, Annotate Schematic after copying symbols.
- ERC "power pin not driven". Simulation sources are passive, so put a `PWR_FLAG` on every supply net, including GND.

### Checking the schematic from the command line

These run without opening KiCad and show the netlist the simulation uses.

```
kicad-cli sch erc hardware/pixel-proto/pixel-proto.kicad_sch
kicad-cli sch export netlist --format spice -o /tmp/pixel.cir hardware/pixel-proto/pixel-proto.kicad_sch
```

The export lists every simulated element with its nodes. The switch must appear as `XU1 <VRST net> /sn <reset net> ADG1212_CH` and the photodiode with the anode first, `DPD1 GND /sn DTEMD`. If a line is missing, the element is excluded from simulation.

## Changing the circuit

Circuit values sit in the `.param` block at the top of `pixel_3t.cir`. Edit, save, run again.

Device models are in `models/pixel.lib`, shared with the KiCad schematic (model path `${KIPRJMOD}/../../sim/models/pixel.lib`). For the JFET `VTO` is the pinch-off voltage and IDSS = BETA x VTO². Besides the typical `JSST4117` there are the corners `JSST4117_LO` (IDSS 30 µA) and `JSST4117_HI` (90 µA). The photodiode capacitance is `CJO` in the `DTEMD` model.

## Things to try

Before each run, predict the result by hand with dV = I t / C, then compare.

1. Run the netlist unchanged and reproduce the table (250 pA gives about 1.48 V at the sense node).
2. Worst case JFET. Set `rload = 100k` and change the model of `J1` to `JSST4117_LO` (IDSS 30 µA). VGS after reset turns positive, so the gate junction is no longer reverse biased. Then try 220k again.
3. Reset switch. Set `qinj = 25p` and `coff = 5p`, roughly a 2N7002 used as the reset switch, and look at the reset level with `plot v(sn)` and at the swing. Compare with the ADG1212 values (0.3p and 1.2p).
4. Linearity fix. Add a fixed 2.2 pF capacitor from `sn` to ground and see how C_eff varies across the sweep, and what it costs in swing.
5. Leakage. Set `ileak = 100p` (ADG1212 maximum at 25 °C) and see how much of the indoor signal it eats. Leakage roughly doubles every 8 to 10 °C.

## Post-layout runs

`pixel_3t.cir` and `readout_first_level.cir` use the capacitances extracted from the routed board (`docs/post-layout-analysis.md`). Two more netlists sweep them against the values assumed before layout.

```
ngspice -b sim/postlayout_pixel.cir          # pixel with the board capacitance of the layout, conversion gain table
ngspice -b sim/postlayout_first_level.cir    # first mux level with the PIX node capacitance of the layout
uv run analysis/postlayout/plots.py          # sim/plots/postlayout_*.svg
```

The circuits are the same as in `pixel_3t.cir` and `readout_first_level.cir` (drawings `pixel_3t.svg`, `readout_chain.svg`).


## DIY lens ray trace

`lens_trace.py` traces the self-built lens, one 2 inch plano-convex lens of 175 mm with the flat side to the scene and the stop 25 mm in front, onto the flat focal plane board (`docs/optics.md`). It is plain Python with numpy and scipy, no optics package.

```
uv run sim/lens_trace.py      # numbers on the terminal, sim/lens_layout.svg and sim/plots/lens_spots.svg
```

It prints the best flat focus for f/8, f/11 and f/16, the field angle of the line end, distortion and IFOV, the rms spot diameter along the line, the focus travel of the tube, and how much of each beam to the line end gets through the openings of tube, plate and front wall at the ends of the focus range. The lens and mechanics numbers at the top must match `mechanical/diy_lens_std.scad`, `plate2_diy.scad`, `lens_tube.scad` and `front_wall.scad`. FP_Z in `mechanical/body_std.scad` comes from the focal plane it prints.

Things to try

1. Change `STOP_D` between 20 and 30 mm. Further out the line ends get sharper and the beams to them are cut earlier at close focus.
2. Put in the radius and thickness of another stock lens, for example a 200 mm one (R 103.4 mm), and see how far the board moves.
3. Set `TR_RANGE` to longer travel and watch the transmission at f/8 drop at closest focus.
