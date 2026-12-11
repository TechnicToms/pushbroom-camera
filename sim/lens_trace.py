# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib", "numpy", "scipy"]
# ///
"""Ray trace of the DIY lens: one stock plano-convex lens, flat side to the scene, aperture stop in front of it
(landscape lens), imaging onto the flat focal plane board. docs/optics.md explains the design.

Run from the repo root.

    uv run sim/lens_trace.py        (or python3 with numpy, scipy and matplotlib installed)

Prints the numbers used by mechanical/body_std.scad and mechanical/lens_tube.scad and writes
sim/lens_layout.svg (drawing with rays) and sim/plots/lens_spots.svg (spot size along the line).

Body coordinates as in docs/mechanics.md, z = 0 in the outer face of the front wall, +z to the scene, the pixel
line along y. Lens coordinates have z = 0 in the flat front face of the lens.
"""
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

ROOT = Path(__file__).resolve().parent

# lens, Thorlabs LA1399 / Newport KPX196 / Edmund 50 x 175 class: N-BK7 (or K9), 2 inch, f = 175 mm
LENS_D = 50.8
LENS_R = 90.1           # convex radius (LA1399)
LENS_CT = 6.7           # centre thickness, check on the lens bought
N_BK7 = {"F 486 nm": 1.52238, "d 588 nm": 1.51680, "C 656 nm": 1.51432}
N_900 = 1.50890         # N-BK7 at 900 nm, photodiode peak, matters only without the IR-cut filter
STOP_D = 25.0           # stop in front of the flat face, 20 to 30 trades sharpness at the line ends against vignetting at close focus
CLEAR_R = 24.4          # the lip of the tube covers the outer 0.5 mm of the lens
LIP_T = 1.2             # lip under the convex face, its front face touches the lens at CLEAR_R
LINE_HALF = 81.28       # line end, pixel centre 64 pitches from the axis
PITCH = 1.27
STOPS = (8, 11, 16)

# mechanics (mechanical/lens_plate_std.scad, front_wall.scad, plate2_diy.scad, lens_tube.scad)
THREAD_CREST_R = 27.4   # internal thread of plate and collar, crest radius, z 0 to 30
COLLAR_TOP = 30.0
WALL_BORE = [(0.0, 29.0), (-3.5, 29.0), (-6.0, 33.0)]   # (z, radius) of the opening in the front wall
TR_INF = -3.0           # tube rear face at infinity focus, nominal lens
TR_RANGE = (-8.0, 17.0) # tube rear face, travel of the focus thread
# in front of the stop, tube coordinates (z from the tube rear face) and radius: pocket for the IR-cut glass disc
# (1.2 mm deep from the stop plane at 29.53), stop tube sleeve up to its rim, retainer ring, tube front
FRONT_APERTURES = [(30.73, 12.7), (50.5, 24.4), (56.5, 24.8), (58.0, 26.6)]


def sag(r, R=LENS_R):
    return R - np.sqrt(R * R - r * r)


FLAT_ABOVE_TR = LENS_CT - sag(CLEAR_R) + LIP_T   # flat face above the tube rear face


def efl(n=N_BK7["d 588 nm"]):
    return LENS_R / (n - 1)       # plano-convex, thickness does not enter


def refract(D, N, n1, n2):
    cosi = -np.sum(D * N, axis=1, keepdims=True)
    N = np.where(cosi < 0, -N, N)
    cosi = np.abs(cosi)
    r = n1 / n2
    k = 1 - r * r * (1 - cosi * cosi)
    return r * D + (r * cosi - np.sqrt(np.clip(k, 0, None))) * N


def trace(theta, n, a, pupil=13, xs=None, ys=None):
    """Rays from infinity at field angle theta (in the y-z plane) through a stop of radius a at z = STOP_D.
    Returns the segment start points and directions: [object space, in glass, image space]."""
    if xs is None:
        u = np.linspace(-1, 1, pupil)
        X, Y = np.meshgrid(u, u)
        m = X * X + Y * Y <= 1
        xs, ys = a * X[m], a * Y[m]
    D = np.tile([0.0, -np.sin(theta), -np.cos(theta)], (len(xs), 1))   # travelling to -z
    S = np.stack([xs, ys, np.full_like(xs, STOP_D)], 1)
    t = -S[:, 2] / D[:, 2]
    P1 = S + t[:, None] * D                                              # flat face at z = 0
    D1 = refract(D, np.tile([0, 0, 1.0], (len(xs), 1)), 1.0, n)
    C = np.array([0, 0, -LENS_CT + LENS_R])                              # convex face, vertex at -CT, centre in front
    L = P1 - C
    b = np.sum(L * D1, 1)
    c = np.sum(L * L, 1) - LENS_R ** 2
    t2 = -b + np.sqrt(b * b - c)      # the ray starts inside the sphere, exit point
    P2 = P1 + t2[:, None] * D1
    D2 = refract(D1, (P2 - C) / LENS_R, n, 1.0)
    return S, D, P1, D1, P2, D2


def at_z(P, D, z):
    return P + ((z - P[:, 2]) / D[:, 2])[:, None] * D


def spot(theta, a, zi, waves=None):
    pts = []
    for n in (waves or N_BK7.values()):
        *_, P2, D2 = trace(theta, n, a)
        pts.append(at_z(P2, D2, zi)[:, :2])
    p = np.concatenate(pts)
    return 2 * np.sqrt(((p - p.mean(0)) ** 2).sum(1).mean()), p.mean(0)


def chief_y(theta, zi):
    *_, P2, D2 = trace(theta, N_BK7["d 588 nm"], 0, xs=np.zeros(1), ys=np.zeros(1))
    return -at_z(P2, D2, zi)[0, 1]


def main():
    f = efl()
    print(f"lens f = {f:.1f} mm at 588 nm, R {LENS_R}, CT {LENS_CT}, stop {STOP_D} mm in front of the flat face")
    print(f"flat face {FLAT_ABOVE_TR:.2f} mm above the tube rear face, convex vertex {LENS_CT - FLAT_ABOVE_TR:.2f} mm behind it")

    # best flat focal plane per stop, fields up to the line end
    zi0 = -(f + LENS_CT)      # paraxial focus behind the convex vertex, close enough to find the line end
    th_end = brentq(lambda t: chief_y(t, zi0) - LINE_HALF, 0.3, 0.6)
    fields = np.linspace(0, th_end, 9)
    best = {}
    for N in STOPS:
        a = f / N / 2
        r = minimize_scalar(lambda z: max(spot(t, a, z)[0] for t in fields), bounds=(zi0 - 10, zi0 + 25), method="bounded")
        best[N] = r.x
    zi = best[11]   # the board is set for f/11, the default stop
    th_end = brentq(lambda t: chief_y(t, zi) - LINE_HALF, 0.3, 0.6)
    fields = np.linspace(0, th_end, 9)
    print(f"best flat focal plane, flat face to focal plane: " + ", ".join(f"f/{N} {-best[N]:.2f}" for N in STOPS))
    print(f"design: focal plane {-zi:.2f} mm behind the flat face (f/11)")
    ys = [chief_y(t, zi) for t in fields]
    print(f"line end at {np.degrees(th_end):.2f} deg, line FOV {2 * np.degrees(th_end):.1f} deg, "
          f"IFOV on axis {PITCH / f * 1e3:.3f} mrad ({np.degrees(PITCH / f):.4f} deg), "
          f"at the line end {np.degrees(th_end - brentq(lambda t: chief_y(t, zi) - LINE_HALF + PITCH, 0.3, 0.6)):.4f} deg")
    print(f"distortion at the line end {100 * (LINE_HALF / (f * np.tan(th_end)) - 1):+.2f} %")
    *_, P2, D2 = trace(th_end, N_BK7["d 588 nm"], 0, xs=np.zeros(1), ys=np.zeros(1))
    print(f"chief ray lands at {np.degrees(np.arcsin(abs(D2[0, 1]))):.1f} deg at the line end, cos^4 falloff about "
          f"{np.cos(th_end) ** 4:.2f} (relative illumination, the tilted stop adds about cos)")

    table = {}
    for N in STOPS:
        a = f / N / 2
        table[N] = [spot(t, a, zi)[0] for t in fields]
        tb = [spot(t, a, best[N])[0] for t in fields]
        print(f"f/{N:<3} rms spot diameter (mm) along the line, board at the f/11 focus: "
              + " ".join(f"{s:.2f}" for s in table[N]) + f" | refocused: max {max(tb):.2f}")
    a = f / 11 / 2
    s900 = [spot(t, a, zi, waves=list(N_BK7.values()) + [N_900])[0] for t in (0, th_end)]
    print(f"f/11 with 900 nm added (no IR-cut filter): axis {s900[0]:.2f} mm, line end {s900[1]:.2f} mm")
    dz900 = f * (N_BK7["d 588 nm"] - N_900) / (N_900 - 1)
    print(f"focus shift 588 to 900 nm: {dz900:.2f} mm")

    # focus travel
    fp_body = None
    z_flat_inf = TR_INF + FLAT_ABOVE_TR
    fp_body = z_flat_inf + zi
    print(f"focal plane in body z = {fp_body:.2f} (tube rear at {TR_INF} for infinity)")
    for tr in TR_RANGE:
        ext = tr - TR_INF
        if ext > 0:
            u = f + f * f / ext
            print(f"tube rear at {tr:+.1f}: {ext:.1f} mm out, focus at about {u / 1000:.2f} m")
        else:
            print(f"tube rear at {tr:+.1f}: {-ext:.1f} mm in, takes a lens {-ext / f * 100:.1f} % shorter than nominal at infinity")

    # vignetting: fraction of the stop that reaches the pixel, behind the lens through plate, collar and wall
    def passed(theta, N, tr, n=21):
        a = f / N / 2
        S, D, P1, _, P2, D2 = trace(theta, N_BK7["d 588 nm"], a, pupil=n)
        ok = np.hypot(P1[:, 0], P1[:, 1]) <= CLEAR_R
        z0 = STOP_D + FLAT_ABOVE_TR          # stop plane in tube coordinates
        for zt in np.linspace(z0, FRONT_APERTURES[-1][0], 60):
            lim = next(r for z, r in FRONT_APERTURES if zt <= z)
            Q = at_z(S, D, zt - FLAT_ABOVE_TR)
            ok &= np.hypot(Q[:, 0], Q[:, 1]) <= lim
        z_flat = tr + FLAT_ABOVE_TR
        for zb in np.linspace(-6, COLLAR_TOP, 145):
            zl = zb - z_flat
            if zl >= -LENS_CT:
                continue
            Q = at_z(P2, D2, zl)
            r = np.hypot(Q[:, 0], Q[:, 1])
            lim = THREAD_CREST_R if zb >= 0 else np.interp(zb, [w[0] for w in WALL_BORE[::-1]], [w[1] for w in WALL_BORE[::-1]])
            ok &= r <= lim
        return ok.mean()
    for tr, name in ((TR_RANGE[0], "fully in"), (TR_INF, "infinity"), (TR_RANGE[1], "closest focus")):
        print(f"transmission at the line end, tube {name:13s}: " + ", ".join(f"f/{N} {passed(th_end, N, tr):.3f}" for N in STOPS))

    plot_spots(fields, zi, table)
    draw_layout(zi, th_end)


def plot_spots(fields, zi, table):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ys = [chief_y(t, zi) for t in fields]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for N, c in zip(STOPS, ("#d9531e", "#1f6fb2", "#2a9d4a")):
        ax.plot(ys, table[N], "o-", color=c, label=f"f/{N}")
    ax.axhline(PITCH, color="#555", ls="--", lw=1)
    ax.text(2, PITCH + 0.03, "pixel pitch 1.27 mm", color="#555", fontsize=9)
    ax.set_xlabel("position along the line from the axis (mm), line end at 81.3")
    ax.set_ylabel("rms spot diameter (mm)")
    ax.set_title("DIY lens, plano-convex f = 175 mm, stop 25 mm in front, flat board at the f/11 focus\n"
                 "F, d and C lines, the stop takes the f-number", fontsize=10)
    ax.set_ylim(0, 1.6)
    ax.set_xlim(0, 85)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    out = ROOT / "plots" / "lens_spots.svg"
    fig.savefig(out)
    print("wrote", out.relative_to(ROOT.parent))


def draw_layout(zi, th_end):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon
    f = efl()
    fig, ax = plt.subplots(figsize=(11, 5.2))
    z_flat = TR_INF + FLAT_ABOVE_TR      # body z of the flat face at infinity focus
    # lens outline
    r = np.linspace(-LENS_D / 2, LENS_D / 2, 60)
    outline = [(z_flat, -LENS_D / 2), (z_flat, LENS_D / 2)] + [(z_flat - LENS_CT + sag(abs(x)), x) for x in r[::-1]]
    ax.add_patch(Polygon(outline, closed=True, fc="#bfe0f5", ec="#1f6fb2", lw=1.2))
    # stop (f/11), tube, plate, wall, board
    a = f / 11 / 2
    zs = z_flat + STOP_D
    for s in (1, -1):
        ax.plot([zs, zs], [s * a, s * 26], color="k", lw=2.5)
    ax.plot([-6, 0, 0, -6], [-56.25, -56.25, 56.25, 56.25], color="#777")
    ax.fill_between([-6, 0], 29, 60, color="#ccc")
    ax.fill_between([-6, 0], -60, -29, color="#ccc")
    ax.fill_between([0, 4], 27.4, 40, color="#999")
    ax.fill_between([0, 4], -40, -27.4, color="#999")
    ax.fill_between([4, COLLAR_TOP], 27.4, 31.5, color="#999")
    ax.fill_between([4, COLLAR_TOP], -31.5, -27.4, color="#999")
    tr = TR_INF
    for s in (1, -1):
        ax.fill_between([tr, tr + 60], s * 25.6, s * 27.8, color="#444")
    zfp = z_flat + zi
    ax.plot([zfp, zfp], [-91, 91], color="#2a7d2a", lw=3)
    ax.text(zfp + 2, 88, "focal plane board", color="#2a7d2a", fontsize=9)
    ax.text(-5, 62, "front wall", fontsize=9)
    ax.text(5, 42, "plate 2 with collar", fontsize=9)
    ax.text(tr + 30, 30, "focus tube", fontsize=9, color="#444")
    ax.text(zs + 2, 12, "stop f/11", fontsize=9)
    # rays: axis, middle and line end, both sides
    for th, c in ((0, "#888"), (th_end / 2, "#2a9d4a"), (th_end, "#d9531e"), (-th_end, "#1f6fb2")):
        xs = np.zeros(5)
        ys = np.linspace(-a, a, 5)
        S, D, P1, D1, P2, D2 = trace(th, N_BK7["d 588 nm"], a, xs=xs, ys=ys)
        S0 = S - 40 * D
        I = at_z(P2, D2, zi)
        for k in range(len(xs)):
            pz = [S0[k, 2], P1[k, 2], P2[k, 2], I[k, 2]]
            py = [S0[k, 1], P1[k, 1], P2[k, 1], I[k, 1]]
            ax.plot(np.array(pz) + z_flat, py, color=c, lw=0.7)
    ax.set_aspect("equal")
    ax.set_xlim(zfp - 8, zs + 45)
    ax.set_ylim(-100, 100)
    ax.set_xlabel("z in the body (mm), front wall face at 0, scene to the right")
    ax.set_ylabel("y along the line (mm)")
    ax.set_title(f"DIY lens at infinity focus, plano-convex f = 175 mm (R {LENS_R}), flat side to the scene\n"
                 f"stop f/11 {STOP_D:.0f} mm in front of the lens, focal plane at z = {zfp:.1f}", fontsize=10)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    out = ROOT / "lens_layout.svg"
    fig.savefig(out)
    print("wrote", out.relative_to(ROOT.parent))


if __name__ == "__main__":
    main()
