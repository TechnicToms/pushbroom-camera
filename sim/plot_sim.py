# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib", "numpy"]
# ///
"""Result plots for the ngspice simulations in sim/.

Run from the repo root, either with the system Python or with uv.

    python3 sim/plot_sim.py          plot from existing data in sim/out/
    python3 sim/plot_sim.py --run    run the netlists with ngspice first
    uv run sim/plot_sim.py --run     same, uv provides matplotlib and numpy

Plots are written as SVG to sim/plots/ and are committed, so results can be
read without running anything. Data in sim/out/ is git-ignored.
"""

import argparse
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sim" / "out"
PLOTS = ROOT / "sim" / "plots"

# Colors from the validated reference palette (dataviz skill), light mode.
INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
RESET_SHADE = "#f2f2f2"
# ordinal blue ramp for ordered magnitudes (photocurrent), light to dark
ORDINAL = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]
# categorical slots in fixed order
CATEGORICAL = ["#257de0", "#f47230", "#00b894", "#f2a600"]

# CDS sample instants used by all pixel netlists (second frame)
T_RESET_SAMPLE = 21.1e-3
T_SIGNAL_SAMPLE = 39.9e-3

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "lines.linewidth": 1.6,
    "svg.fonttype": "none",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def load(name):
    """Read an ngspice wrdata file (single time scale, vector names in header)."""
    path = OUT / name
    with open(path) as f:
        header = f.readline().split()
    data = np.loadtxt(path, skiprows=1)
    return {h: data[:, i] for i, h in enumerate(header)}


def at(d, vec, t):
    return float(np.interp(t, d["time"], d[vec]))


def shade_resets(ax, tmax_ms):
    for t0 in np.arange(0, tmax_ms, 20):
        ax.axvspan(t0, t0 + 1, color=RESET_SHADE, zorder=0, lw=0)


def label_column(ax, ends, x, min_gap):
    """Direct labels right of the plot area, pushed apart so they never overlap."""
    last = -1e9
    for y, text in sorted(ends):
        y_lab = max(y, last + min_gap)
        ax.annotate(text, xy=(x - 1.4, y), xytext=(x, y_lab), fontsize=9, va="center", color=INK,
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.6))
        last = y_lab


def title(fig, text, sub):
    fig.text(0.01, 0.985, text, fontsize=13, fontweight="bold", color=INK, va="top")
    fig.text(0.01, 0.94, sub, fontsize=9.5, color=INK2, va="top")


def save(fig, name):
    PLOTS.mkdir(parents=True, exist_ok=True)
    path = PLOTS / name
    fig.savefig(path, format="svg", metadata={"Date": None})
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")


# --------------------------------------------------------------------------
def plot_pixel_3t():
    cases = [("0", 0), ("50p", 50), ("250p", 250), ("500p", 500), ("1n", 1000)]
    labels = {0: "dark (leakage only)", 50: "50 pA", 250: "250 pA", 500: "500 pA", 1000: "1 nA"}
    data = {pa: load(f"pixel_3t_iph_{tag}") for tag, pa in cases}

    # waveforms
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    fig.subplots_adjust(left=0.08, right=0.84, top=0.86, bottom=0.08, hspace=0.12)
    title(fig, "3T pixel, sense node and output over two frames",
          "sim/pixel_3t.cir. TEMD7000X01, ADG1212 reset to 3.5 V for 1 ms every 20 ms, "
          "SST4117 follower with 220k load. Shaded bands are the reset pulses.")
    for ax, vec, ylab in [(ax1, "v(sn)", "sense node sn (V)"), (ax2, "v(out)", "follower output out (V)")]:
        shade_resets(ax, 41)
        ends = []
        for (tag, pa), col in zip(cases, ORDINAL):
            d = data[pa]
            ax.plot(d["time"] * 1e3, d[vec], color=col)
            ends.append((at(d, vec, T_SIGNAL_SAMPLE), labels[pa]))
        label_column(ax, ends, x=41.6, min_gap=0.22)
        ax.set_ylabel(ylab)
        ax.set_xlim(0, 41)
    ax1.text(0.5, 3.9, "reset", fontsize=8.5, color=INK2, ha="left")
    ax1.axhline(-0.5, color=AXIS, lw=0.8, ls=":")
    ax1.text(8, -0.42, "photodiode forward clamp, about -0.5 V (full well)", fontsize=8.5, color=INK2)

    # CDS sample marks and the 250 pA swing
    for t, lab, dx, ha in [(T_RESET_SAMPLE, "CDS reset sample\n21.1 ms", 0.3, "left"),
                           (T_SIGNAL_SAMPLE, "CDS signal sample\n39.9 ms", -0.3, "right")]:
        ax2.axvline(t * 1e3, color=INK2, lw=0.8, ls="--")
        ax2.text(t * 1e3 + dx, 0.62, lab, fontsize=8.5, color=INK2, ha=ha)
    d = data[250]
    o1, o2 = at(d, "v(out)", T_RESET_SAMPLE), at(d, "v(out)", T_SIGNAL_SAMPLE)
    x = 30
    ax2.annotate("", xy=(x, o2), xytext=(x, o1),
                 arrowprops=dict(arrowstyle="<->", color=INK, lw=1))
    ax2.text(x + 0.4, (o1 + o2) / 2, f"250 pA:\nΔV_out = {o1 - o2:.2f} V", fontsize=9, va="center")
    ax2.set_xlabel("time (ms)")
    save(fig, "pixel_3t_waveforms.svg")

    # transfer and sensitivity
    pas = np.array([pa for _, pa in cases])
    swing = np.array([at(data[pa], "v(out)", T_RESET_SAMPLE) - at(data[pa], "v(out)", T_SIGNAL_SAMPLE)
                      for pa in pas])
    dark = swing[0]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.4))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.13, wspace=0.28)
    title(fig, "3T pixel, response to photocurrent",
          "Output swing between the two CDS samples (18.8 ms apart). The dark point is the "
          "leakage of switch, photodiode and JFET gate (22 pA together).")
    ax1.plot(pas, swing, color=ORDINAL[2], marker="o", ms=6)
    slope = (swing[1] - dark) / 50
    xs = np.linspace(0, 1000, 50)
    ax1.plot(xs, dark + slope * xs, color=INK2, lw=1, ls="--")
    ax1.text(330, 3.3, "dashed: straight line\nthrough the 50 pA point", fontsize=8.5, color=INK2)
    ax1.annotate("1 nA saturates,\nthe sense node clamps", xy=(1000, swing[-1]), xytext=(640, 4.15),
                 fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax1.set_xlabel("photocurrent (pA)")
    ax1.set_ylabel("output swing ΔV_out (V)")
    ax1.set_xlim(-20, 1050)
    ax1.set_ylim(0, 4.6)
    ax1.set_title("Transfer", fontsize=10, color=INK, loc="left")

    sens = (swing[1:4] - dark) / pas[1:4] * 1e3  # mV per pA
    ax2.plot(pas[1:4], sens, color=ORDINAL[2], marker="o", ms=6)
    for x_, y_ in zip(pas[1:4], sens):
        ax2.annotate(f"{y_:.2f}", xy=(x_, y_), xytext=(0, 8), textcoords="offset points",
                     ha="center", fontsize=8.5)
    drop = (1 - sens[-1] / sens[0]) * 100
    ax2.text(0.04, 0.06, f"{drop:.1f} % less sensitive at 500 pA than at 50 pA.\n"
             "Junction capacitance grows and follower gain\ndrops as the node discharges. "
             "Per-pixel calibration\ncorrects it.",
             transform=ax2.transAxes, fontsize=8.5, color=INK2)
    ax2.set_xlabel("photocurrent (pA)")
    ax2.set_ylabel("sensitivity (mV per pA)")
    ax2.set_xlim(0, 550)
    ax2.set_ylim(sens.min() * 0.85, sens.max() * 1.08)
    ax2.set_title("Sensitivity, dark signal subtracted", fontsize=10, color=INK, loc="left")
    save(fig, "pixel_3t_transfer.svg")


# --------------------------------------------------------------------------
def plot_reset_compare():
    names = ["ideal", "TMUX1112", "ADG611", "ADG1212"]
    sig = {n: load(f"reset_compare_{n}") for n in names}
    drk = {n: load(f"reset_compare_{n}_dark") for n in names}
    swing = {n: at(sig[n], "v(out)", T_RESET_SAMPLE) - at(sig[n], "v(out)", T_SIGNAL_SAMPLE) for n in names}
    dark = {n: at(drk[n], "v(out)", T_RESET_SAMPLE) - at(drk[n], "v(out)", T_SIGNAL_SAMPLE) for n in names}

    fig = plt.figure(figsize=(12, 5.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.6, 1, 1], left=0.06, right=0.97, top=0.8, bottom=0.12, wspace=0.8)
    title(fig, "Reset switch comparison at 250 pA",
          "sim/reset_compare.cir. Each switch reduced to charge injection, off capacitance on the sense node "
          "and off leakage (typ, 25 °C). ADG1212 was chosen.")

    ax = fig.add_subplot(gs[0])
    for n, col in zip(names, CATEGORICAL):
        d = sig[n]
        m = d["time"] >= 19e-3
        ax.plot(d["time"][m] * 1e3, d["v(sn)"][m], color=col)
    shade_resets(ax, 41)
    label_column(ax, [(at(sig[n], "v(sn)", T_SIGNAL_SAMPLE), n) for n in names], x=41.6, min_gap=0.1)
    ax.set_xlim(19, 41)
    ax.set_xlabel("time (ms)")
    ax.set_ylabel("sense node sn (V)")
    ax.set_title("Sense node during one frame", fontsize=10, color=INK, loc="left")
    ax.text(23, 2.0, "more off capacitance,\nsmaller slope", fontsize=8.5, color=INK2)

    def bars(ax, values, fmt, xlabel, ttl):
        ax.set_axisbelow(True)
        ys = np.arange(len(names))[::-1]
        vals = [values[n] for n in names]
        ax.barh(ys, vals, color=CATEGORICAL, height=0.62, edgecolor="white", linewidth=2)
        for y, v in zip(ys, vals):
            ax.text(v, y, " " + fmt.format(v), va="center", fontsize=9, color=INK)
        ax.set_yticks(ys, names)
        ax.set_xlim(0, max(vals) * 1.3)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel(xlabel)
        ax.set_title(ttl, fontsize=10, color=INK, loc="left")

    bars(fig.add_subplot(gs[1]), swing, "{:.2f} V", "output swing at 250 pA (V)", "Signal per exposure")
    bars(fig.add_subplot(gs[2]), {n: dark[n] / swing[n] * 100 for n in names}, "{:.1f} %",
         "dark signal / 250 pA signal (%)", "Leakage relative to signal")
    save(fig, "reset_compare.svg")


# --------------------------------------------------------------------------
HALF_LSB = 5.0 / 65536 / 2   # 1/2 LSB at VREF = 5 V, 38 uV
TSTEP = 200e-6               # first-level mux dwell in readout_first_level.cir
TBBM = 50e-9


def first_level_steps():
    d = load("readout_first_level")
    t, b = d["time"], d["v(b1)"]
    steps = []
    for k in range(1, 16):
        t0, t1 = k * TSTEP + TBBM, (k + 1) * TSTEP - 1e-6
        m = (t >= t0) & (t <= t1)
        tt, vv = t[m] - t0, b[m]
        vf, v0 = vv[-1], float(np.interp(t0 - 1e-6, t, b))
        bad = np.where(np.abs(vv - vf) > HALF_LSB)[0]
        steps.append(dict(k=k, v0=v0, vf=vf, tt=tt, err=np.abs(vv - vf),
                          tsettle=tt[bad[-1]] if len(bad) else 0.0))
    return d, steps


def plot_readout_first_level():
    d, steps = first_level_steps()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw=dict(width_ratios=[1.2, 1]))
    fig.subplots_adjust(left=0.06, right=0.97, top=0.8, bottom=0.12, wspace=0.25)
    title(fig, "Readout chain, first mux level settling",
          "sim/readout_first_level.cir. 16 pixels (SST4117, 220k) into a MUX36S16 stepping every 200 µs, "
          "OPA4323 channel buffer. Steps alternate 4.0 V and 0.5 V, the worst case.")
    ax1.plot(d["time"] * 1e3, d["v(b1)"], color=CATEGORICAL[0])
    for st in steps[:2]:
        ax1.annotate(f"{st['v0']:.1f} → {st['vf']:.1f} V", xy=((st['k']) * TSTEP * 1e3, st['vf']),
                     xytext=(4, 8 if st['vf'] > 2 else -14), textcoords="offset points", fontsize=8.5)
    ax1.set_xlabel("time (ms)")
    ax1.set_ylabel("channel buffer output b1 (V)")
    ax1.set_xlim(0, 3.2)
    ax1.set_title("Buffer output during one scan of 16 pixels", fontsize=10, color=INK, loc="left")
    ax1.text(1.62, 2.75, "pixels 9 and 10 hold\nmid-range values", fontsize=8.5, color=INK2)

    fall = next(st for st in steps if st["vf"] < 1)
    rise = next(st for st in steps if st["v0"] < 1 and st["vf"] > 3.5)
    for st, col, lab in [(fall, CATEGORICAL[1], "falling 4.0 → 0.5 V"), (rise, CATEGORICAL[0], "rising 0.5 → 4.0 V")]:
        m = st["tt"] > 0
        ax2.semilogy(st["tt"][m] * 1e6, np.maximum(st["err"][m], 1e-7), color=col)
        ax2.annotate(f"{lab}\nsettled after {st['tsettle'] * 1e6:.1f} µs",
                     xy=(st["tsettle"] * 1e6, HALF_LSB), xytext=(st["tsettle"] * 1e6 + 2, HALF_LSB * (40 if col == CATEGORICAL[1] else 400)),
                     fontsize=8.5, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax2.axhline(HALF_LSB, color=INK2, lw=0.9, ls="--")
    ax2.text(29, HALF_LSB * 1.3, "1/2 LSB = 38 µV", fontsize=8.5, color=INK2, ha="right")
    ax2.set_xlim(0, 30)
    ax2.set_ylim(1e-6, 5)
    ax2.set_xlabel("time after the mux switches (µs)")
    ax2.set_ylabel("distance from final value (V)")
    ax2.set_title("Settling to 1/2 LSB", fontsize=10, color=INK, loc="left")
    ax2.text(0.97, 0.03, "falling is slower, the JFET nearly turns off\nand the 220k load discharges about 26 pF",
             transform=ax2.transAxes, fontsize=8.5, color=INK2, ha="right")
    save(fig, "readout_first_level.svg")


def adc_errors():
    rows = []
    for line in open(OUT / "readout_adc_errors.txt"):
        ts, ef, er = line.split()
        val = float(ts.replace("u", "e-6"))
        rows.append((val, float(ef), float(er)))
    rows.sort()
    ts = np.array([r[0] for r in rows])
    ef = np.array([r[1] for r in rows]) * 1e-6
    er = np.array([r[2] for r in rows]) * 1e-6
    # relative to the settled value at the longest slot (removes the static
    # gain error of the behavioural op-amp, which CDS and calibration remove)
    return ts, np.abs(ef - ef[-1]), np.abs(er - er[-1])


def plot_readout_adc():
    w = load("readout_adc_wave_3u")
    ts, ef, er = adc_errors()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw=dict(width_ratios=[1.3, 1]))
    fig.subplots_adjust(left=0.06, right=0.97, top=0.8, bottom=0.12, wspace=0.25)
    title(fig, "Readout chain, top mux, ADC driver and sampling",
          "sim/readout_adc.cir. MUX36S16 alternating 0.45 V and 4.0 V, OPA320 driver, 150 Ω and 1 nF kickback filter,\n"
          "ADS8860 59 pF sampling capacitor, discharged during each 0.71 µs conversion (shaded).")
    t = w["time"] * 1e6
    m = (t >= 6) & (t <= 15)
    for lo in np.arange(6, 15, 3):
        ax1.axvspan(lo, lo + 0.71, color=RESET_SHADE, lw=0, zorder=0)
    ax1.plot(t[m], w["v(d2)"][m], color=AXIS, lw=1.2)
    ax1.plot(t[m], w["v(af)"][m], color=CATEGORICAL[2])
    ax1.plot(t[m], w["v(cs)"][m], color=CATEGORICAL[3], lw=1.2)
    ax1.text(6.05, 4.35, "conversion", fontsize=8.5, color=INK2)
    ax1.annotate("top mux output", xy=(10.6, 4.0), xytext=(10.2, 3.0), fontsize=8.5,
                 arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax1.annotate("filter node at the ADC input", xy=(9.45, 2.0), xytext=(6.9, 2.6), fontsize=8.5,
                 arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax1.annotate("sampling capacitor,\nreset to 0 V in each conversion", xy=(12.3, 0.1), xytext=(12.4, 2.4), fontsize=8.5,
                 arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax1.set_xlim(6, 15)
    ax1.set_ylim(-0.2, 4.6)
    ax1.set_xlabel("time (µs)")
    ax1.set_ylabel("voltage (V)")
    ax1.set_title("Three slots of 3 µs", fontsize=10, color=INK, loc="left")

    ax2.semilogy(ts * 1e6, np.maximum(ef, 1e-7), color=CATEGORICAL[1], marker="o", ms=6)
    ax2.semilogy(ts * 1e6, np.maximum(er, 1e-7), color=CATEGORICAL[0], marker="o", ms=6)
    ax2.annotate("falling into 0.45 V", xy=(ts[1] * 1e6, ef[1]), xytext=(10, 6), textcoords="offset points", fontsize=8.5)
    ax2.annotate("rising into 4.0 V", xy=(ts[1] * 1e6, er[1]), xytext=(10, 6), textcoords="offset points", fontsize=8.5)
    ax2.axhline(HALF_LSB, color=INK2, lw=0.9, ls="--")
    ax2.text(7.8, HALF_LSB * 1.3, "1/2 LSB = 38 µV", fontsize=8.5, color=INK2, ha="right")
    ax2.set_xlabel("slot length per sample (µs)")
    ax2.set_ylabel("error of the held sample (V)")
    ax2.set_ylim(1e-7, 1e-2)
    ax2.set_xlim(1, 8.5)
    ax2.set_title("Sample error versus slot length", fontsize=10, color=INK, loc="left")
    ax2.text(0.97, 0.06, "below 1/2 LSB from 3 µs per slot\n(points at 1e-7 V are settled exactly)",
             transform=ax2.transAxes, fontsize=8.5, color=INK2, ha="right")
    save(fig, "readout_adc.svg")


def plot_readout_timing():
    _, steps = first_level_steps()
    ts, ef, er = adc_errors()
    t_first = max(st["tsettle"] for st in steps)
    t_slot = ts[np.argmax((ef < HALF_LSB) & (er < HALF_LSB))]
    margin = 1.5
    a = t_first * margin
    sl = t_slot * margin
    per_k = a + 8 * sl
    scan = 16 * per_k
    fig, ax = plt.subplots(figsize=(12, 3.6))
    fig.subplots_adjust(left=0.06, right=0.97, top=0.72, bottom=0.24)
    title(fig, "Readout timing for one line, from the two settling simulations",
          f"Worst settling {t_first * 1e6:.1f} µs (first level) and {t_slot * 1e6:.0f} µs per ADC slot, "
          f"both with 1.5x margin. Steps 3 and 5 of the readout sequence each scan 128 pixels.")
    x = 0
    for k in range(2):
        ax.broken_barh([(x, a * 1e6)], (0, 0.8), color=CATEGORICAL[1], edgecolor="white", lw=2)
        if k == 0:
            ax.text(x + a * 1e6 / 2, 0.4, f"A = k\nsettle\n{a * 1e6:.0f} µs", ha="center", va="center", fontsize=8.5, color="white")
        x += a * 1e6
        for ch in range(8):
            ax.broken_barh([(x, sl * 1e6)], (0, 0.8), color=CATEGORICAL[0], edgecolor="white", lw=2)
            if k == 0:
                ax.text(x + sl * 1e6 / 2, 0.4, f"ch{ch + 1}", ha="center", va="center", fontsize=8, color="white")
            x += sl * 1e6
    ax.text(x + 2, 0.4, "… 16 address steps per scan", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, x + 45)
    ax.set_ylim(-0.1, 1.0)
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("time (µs)")
    fig.text(0.06, 0.03, f"One address step {per_k * 1e6:.0f} µs, one scan of 128 pixels {scan * 1e3:.2f} ms, "
            f"reset plus signal scan {2 * scan * 1e3:.2f} ms per line.\nThe line time with the turntable is about 45 ms, "
            f"so the readout uses {2 * scan / 45e-3 * 100:.1f} % of it. The 220k load can stay, the current sink is not needed for speed.",
             fontsize=9, color=INK)
    save(fig, "readout_timing.svg")

PLOTS_BY_SIM = {
    "pixel_3t": (["pixel_3t_iph_250p"], plot_pixel_3t),
    "reset_compare": (["reset_compare_ADG1212"], plot_reset_compare),
    "readout_first_level": (["readout_first_level"], plot_readout_first_level),
    "readout_adc": (["readout_adc_errors.txt", "readout_adc_wave_3u", "readout_first_level"],
                    lambda: (plot_readout_adc(), plot_readout_timing())),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true", help="run the ngspice netlists first")
    ap.add_argument("sims", nargs="*", help=f"which simulations, default all: {', '.join(PLOTS_BY_SIM)}")
    args = ap.parse_args()
    sims = args.sims or list(PLOTS_BY_SIM)
    for s in sims:
        if s not in PLOTS_BY_SIM:
            sys.exit(f"unknown simulation {s}")
        if args.run:
            print(f"running ngspice on sim/{s}.cir")
            subprocess.run(["ngspice", "-b", f"sim/{s}.cir"], cwd=ROOT, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        needed, fn = PLOTS_BY_SIM[s]
        if not all((OUT / f).exists() for f in needed):
            print(f"skip {s}, no data in sim/out/ (use --run)")
            continue
        fn()


if __name__ == "__main__":
    main()
