# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib", "numpy"]
# ///
"""Plots for docs/post-layout-analysis.md, in the style of sim/plot_sim.py.

Run from the repo root after the extraction (see README.md in this folder) and the two netlists:

    ngspice -b sim/postlayout_pixel.cir
    ngspice -b sim/postlayout_first_level.cir
    uv run analysis/postlayout/plots.py
"""
import csv, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sim"))
import plot_sim as ps                     # noqa: E402  (palette, rcParams, title, save, load)
plt = ps.plt
DATA = ROOT / "docs" / "post-layout"


def rows(name):
    with open(DATA / name) as f:
        return list(csv.DictReader(f))


def plot_sense_nodes():
    r = rows("sense_nodes.csv")
    x = np.array([float(a["x_mm"]) for a in r]); ceff = np.array([float(a["C_board_eff_pF"]) for a in r])
    cg = np.array([float(a["conversion_gain_nV_per_e"]) for a in r]); ln = np.array([float(a["trace_mm"]) for a in r])
    rowA = np.array([a["row"] == "A" for a in r])
    sim = sorted((float(l.split()[0].rstrip("p")), float(l.split()[1]), float(l.split()[4]))
                 for l in open(ps.OUT / "postlayout_pixel.txt"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw=dict(width_ratios=[1.5, 1]))
    fig.subplots_adjust(left=0.06, right=0.97, top=0.8, bottom=0.12, wspace=0.25)
    ps.title(fig, "Sense node board capacitance from the routed layout",
             "128 pixels, cross-section field solver along every sense trace and pad. Effective value C_total - 0.92 x C_guard "
             "(the guard follows the node). Guard under the trace and the whole cathode pad.")
    long_ = ln > 14
    for m, col, lab in ((long_, ps.CATEGORICAL[1], "17.2 mm sense trace"), (~long_, ps.CATEGORICAL[0], "10.5 or 11.8 mm sense trace")):
        ax1.scatter(x[m] - x.min(), ceff[m], s=14, color=col, label=lab, zorder=3)
    ax1.axhline(1.0, color=ps.INK2, lw=0.9, ls="--")
    ax1.text(0.5, 1.01, "assumed before layout, 1.0 pF", fontsize=8.5, color=ps.INK2, va="bottom")
    ax1.set_ylim(0, 1.1)
    ax1.set_xlabel("position along the line (mm)")
    ax1.set_ylabel("effective board capacitance (pF)")
    ax1.set_title("Per pixel", fontsize=10, color=ps.INK, loc="left")
    ax1.legend(loc="lower right", frameon=False, fontsize=8.5)
    cs = np.linspace(min(v[0] for v in sim), max(v[0] for v in sim), 50)
    ax2.plot(cs, np.interp(cs, [s[0] for s in sim], [s[2] for s in sim]), color=ps.INK2, lw=1.0)
    for c, lab, col in ((1.0, "old assumption", ps.INK2), (ceff.min(), "min", ps.CATEGORICAL[0]),
                        (ceff.mean(), "mean", ps.CATEGORICAL[2]), (ceff.max(), "max", ps.CATEGORICAL[1])):
        g = float(np.interp(c, [s[0] for s in sim], [s[2] for s in sim]))
        ax2.plot([c], [g], "o", color=col, zorder=3)
        ax2.annotate(f"{lab}\n{c:.2f} pF, {g:.1f} nV/e-", xy=(c, g), xytext=(8, -18) if lab == "min" else (6, 4),
                     textcoords="offset points", fontsize=8.5)
    ax2.set_xlim(0.3, 1.15); ax2.set_ylim(34, 41)
    ax2.set_xlabel("effective board capacitance (pF)")
    ax2.set_ylabel("conversion gain at the follower output (nV/e-)")
    ax2.set_title("sim/postlayout_pixel.cir, 250 pA", fontsize=10, color=ps.INK, loc="left")
    ps.save(fig, "postlayout_sense_nodes.svg")


def plot_pix_lines():
    r = rows("pix_lines.csv")
    x = np.array([float(a["x_mm"]) for a in r]); c = np.array([float(a["C_node_pF"]) for a in r])
    rowA = np.array([a["row"] == "A" for a in r])
    fig, ax = plt.subplots(figsize=(12, 4.2))
    fig.subplots_adjust(left=0.06, right=0.97, top=0.78, bottom=0.14)
    ps.title(fig, "PIX node capacitance from the routed layout",
             "Follower output line to the mux (short L1 stub in the cell, then L4), its guard patch on In1 and the pads. "
             "sim/readout_first_level.cir has only the mux input, 2.4 pF.")
    for m, col, lab in ((rowA, ps.CATEGORICAL[0], "row A pixels"), (~rowA, ps.CATEGORICAL[1], "row B pixels")):
        ax.scatter(x[m] - x.min(), c[m], s=14, color=col, label=lab, zorder=3)
    ax.set_ylim(0, c.max() * 1.15)
    ax.set_xlabel("position along the line (mm)")
    ax.set_ylabel("board capacitance of the PIX node (pF)")
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    ps.save(fig, "postlayout_pix_lines.svg")


def steps(name, tstep=200e-6, tbbm=50e-9):
    d = ps.load(name)
    t, b = d["time"], d["v(b1)"]
    out = []
    for k in range(1, 16):
        t0, t1 = k * tstep + tbbm, (k + 1) * tstep - 1e-6
        m = (t >= t0) & (t <= t1)
        tt, vv = t[m] - t0, b[m]
        vf, v0 = vv[-1], float(np.interp(t0 - 1e-6, t, b))
        bad = np.where(np.abs(vv - vf) > ps.HALF_LSB)[0]
        out.append(dict(k=k, v0=v0, vf=vf, tt=tt, err=np.abs(vv - vf), tsettle=tt[bad[-1]] if len(bad) else 0.0))
    return out


def plot_first_level(cases):
    """cases: list of (wrdata name, label, extra pF)"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.8, bottom=0.12, wspace=0.25)
    ps.title(fig, "First mux level settling with the layout capacitance of the PIX nodes",
             "sim/postlayout_first_level.cir, same circuit as sim/readout_first_level.cir with the extracted PIX node "
             "capacitance added to every pixel.")
    res = []
    for (name, lab, extra), col in zip(cases, ps.CATEGORICAL):
        st = steps(name)
        fall = max((s for s in st if s["vf"] < 1), key=lambda s: s["tsettle"])
        rise = max((s for s in st if s["v0"] < 1 and s["vf"] > 3.5), key=lambda s: s["tsettle"])
        res.append((lab, fall["tsettle"], rise["tsettle"]))
        for ax, s in ((ax1, rise), (ax2, fall)):
            m = s["tt"] > 0
            ax.semilogy(s["tt"][m] * 1e6, np.maximum(s["err"][m], 1e-7), color=col,
                        label=f"{lab}, settled after {s['tsettle'] * 1e6:.1f} µs")
    for ax, t, xl in ((ax1, "Rising step 0.5 → 4.0 V", 10), (ax2, "Falling step 4.0 → 0.5 V", 40)):
        ax.axhline(ps.HALF_LSB, color=ps.INK2, lw=0.9, ls="--")
        ax.text(xl * 0.98, ps.HALF_LSB * 1.3, "1/2 LSB = 38 µV", fontsize=8.5, color=ps.INK2, ha="right")
        ax.set_xlim(0, xl); ax.set_ylim(1e-6, 5)
        ax.set_xlabel("time after the mux switches (µs)")
        ax.set_ylabel("distance from final value (V)")
        ax.set_title(t, fontsize=10, color=ps.INK, loc="left")
        ax.legend(loc="upper right", frameon=False, fontsize=8.5)
    ps.save(fig, "postlayout_first_level.svg")
    return res


if __name__ == "__main__":
    plot_sense_nodes()
    if (DATA / "pix_lines.csv").exists():
        plot_pix_lines()
    names = [l.split() for l in open(ps.OUT / "postlayout_first_level_cases.txt")] if (ps.OUT / "postlayout_first_level_cases.txt").exists() else []
    if names:
        nice = {"0p": "mux input only (original)", "6.59p": "plus 6.6 pF (mean of the layout)", "9.09p": "plus 9.1 pF (largest PIX node)"}
        for lab, tf, tr in plot_first_level([(n, nice.get(n.rsplit("_", 1)[1], n), 0) for n, *rest in names]):
            print(f"{lab}: falling {tf * 1e6:.1f} us, rising {tr * 1e6:.1f} us")
