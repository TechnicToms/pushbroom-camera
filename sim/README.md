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
