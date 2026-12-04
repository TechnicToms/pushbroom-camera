# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "shapely"]
# ///
# 2D electrostatic cross-section solver (finite volume on a nonuniform grid) for the JLC04161H-7628 stackup.
# A cross-section is a dict layer -> list of (x0, x1, label) copper intervals (mm). One conductor (label 'self')
# is driven to 1 V, every other copper interval is held at 0 V (labels 'selfx' are held at 1 V but not counted).
# Returns the induced charge per unit length on each label, in F/m (so pF/mm = 1e-3 * F/m ... see per_mm).
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl

EPS0 = 8.854e-12
T_OUT, T_IN = 0.035, 0.0152            # copper, outer 1 oz, inner 0.5 oz
H_PP, H_CORE = 0.2104, 1.065           # 7628 prepreg, core
ER_PP, ER_CORE, ER_SM, T_SM = 4.4, 4.6, 3.8, 0.015
# layer copper bottom/top y (mm), y = 0 at the top of In1
Y = {'F': (H_PP, H_PP + T_OUT), 'I1': (-T_IN, 0.0), 'I2': (-T_IN - H_CORE - T_IN, -T_IN - H_CORE),
     'B': (-T_IN - H_CORE - T_IN - H_PP - T_OUT, -T_IN - H_CORE - T_IN - H_PP)}
YTOP, YBOT = Y['F'][1] + 2.0, Y['B'][0] - 2.0

def eps_at(y, x, layers):
    """relative permittivity at a point that is not copper"""
    if Y['I1'][1] <= y <= Y['F'][0]: return ER_PP
    if Y['I2'][1] <= y <= Y['I1'][0]: return ER_CORE
    if Y['B'][1] <= y <= Y['I2'][0]: return ER_PP
    if Y['F'][0] <= y <= Y['F'][1] + T_SM: return ER_SM        # solder mask fills the gaps and covers L1
    if Y['B'][0] - T_SM <= y <= Y['B'][1]: return ER_SM
    if Y['I1'][0] <= y <= Y['I1'][1] or Y['I2'][0] <= y <= Y['I2'][1]: return ER_PP
    return 1.0

def axis(points):
    return np.unique(np.round(np.concatenate(points), 6))

def ygrid(fine=0.005):
    pts = [np.arange(YBOT, Y['B'][0] - 0.2, 0.25), np.linspace(Y['B'][0] - 0.2, Y['B'][0] - 0.03, 8)]
    for k in ('B', 'I2', 'I1', 'F'):
        lo, hi = Y[k]
        pts.append(np.arange(lo - 0.03, hi + 0.03 + 1e-9, fine))
    pts.append(np.linspace(Y['B'][1] + 0.03, Y['I2'][0] - 0.03, 16))          # prepreg 2
    pts.append(np.linspace(Y['I2'][1] + 0.03, Y['I1'][0] - 0.03, 24))         # core
    pts.append(np.arange(Y['I1'][1] + 0.03, Y['F'][0] - 0.03 + 1e-9, fine))  # prepreg 1, fine
    pts.append(np.linspace(Y['F'][1] + 0.03, Y['F'][1] + 0.2, 8))
    pts.append(np.arange(Y['F'][1] + 0.2, YTOP + 1e-9, 0.25))
    return axis(pts)

def solve(xs, layers, labels_out=None, fine=0.005, xpad=0.0, volts=None):
    """xs: x grid (mm). layers: {layer: [(x0, x1, label)]}. Returns {label: C per unit length in pF/mm}."""
    ys = ygrid(fine)
    nx, ny = len(xs), len(ys)
    # conductor map: -1 free, else index into names
    names = []; cmap = -np.ones((ny, nx), dtype=int); cval = np.zeros((ny, nx))
    for lay, ivs in layers.items():
        y0, y1 = Y[lay]
        jy = np.where((ys >= y0 - 1e-9) & (ys <= y1 + 1e-9))[0]
        for x0, x1, lab in ivs:
            ix = np.where((xs >= x0 - 1e-9) & (xs <= x1 + 1e-9))[0]
            if len(ix) == 0: continue
            if lab not in names: names.append(lab)
            k = names.index(lab)
            cmap[np.ix_(jy, ix)] = k
            cval[np.ix_(jy, ix)] = (volts or {'self': 1.0, 'selfx': 1.0}).get(lab, 0.0)
    # face conductances: eps * (cross length) / (distance)
    dx = np.diff(xs); dy = np.diff(ys)
    hx = np.zeros(nx); hx[:-1] += dx / 2; hx[1:] += dx / 2
    hy = np.zeros(ny); hy[:-1] += dy / 2; hy[1:] += dy / 2
    xm = (xs[:-1] + xs[1:]) / 2; ym = (ys[:-1] + ys[1:]) / 2
    # permittivity of each face from the material at the face centre
    epsx = np.array([[eps_at(ys[j], xm[i], layers) for i in range(nx - 1)] for j in range(ny)])
    epsy = np.array([[eps_at(ym[j], xs[i], layers) for i in range(nx)] for j in range(ny - 1)])
    gx = epsx * hy[:, None] / dx[None, :]          # between (j,i) and (j,i+1)
    gy = epsy * hx[None, :] / dy[:, None]          # between (j,i) and (j+1,i)
    N = nx * ny
    idx = np.arange(N).reshape(ny, nx)
    free = (cmap < 0)
    # boundaries: top and bottom air at 0 V (far ground), sides Neumann
    bnd = np.zeros((ny, nx), bool); bnd[0, :] = True; bnd[-1, :] = True
    fixed = (~free) | bnd
    V = np.where(fixed, cval, 0.0)
    rows, cols, vals = [], [], []
    diag = np.zeros((ny, nx)); rhs = np.zeros((ny, nx))
    def couple(a_sl, b_sl, g):
        # a and b index arrays (same shape), g conductance
        nonlocal rows, cols, vals
        fa, fb = fixed[a_sl], fixed[b_sl]
        ia, ib = idx[a_sl], idx[b_sl]
        diag[a_sl] += g; diag[b_sl] += g
        # off-diagonals between free nodes
        m = (~fa) & (~fb)
        rows.append(ia[m]); cols.append(ib[m]); vals.append(-g[m])
        rows.append(ib[m]); cols.append(ia[m]); vals.append(-g[m])
        # fixed neighbour goes to the right-hand side
        m2 = (~fa) & fb; rhs[a_sl] += np.where(m2, g * V[b_sl], 0)
        m3 = fa & (~fb); rhs[b_sl] += np.where(m3, g * V[a_sl], 0)
    couple((slice(None), slice(0, nx - 1)), (slice(None), slice(1, nx)), gx)
    couple((slice(0, ny - 1), slice(None)), (slice(1, ny), slice(None)), gy)
    fr = idx[~fixed]
    pos = -np.ones(N, int); pos[fr] = np.arange(len(fr))
    r = np.concatenate(rows); c = np.concatenate(cols); v = np.concatenate(vals)
    A = sp.csr_matrix((np.concatenate([v, diag.ravel()[fr]]), (np.concatenate([pos[r], pos[fr]]), np.concatenate([pos[c], pos[fr]]))), shape=(len(fr), len(fr)))
    sol = spl.spsolve(A.tocsc(), rhs.ravel()[fr])
    Vf = V.ravel().copy(); Vf[fr] = sol; V = Vf.reshape(ny, nx)
    # charge on each conductor: sum of outward fluxes eps*g*(Vn - Vnb) over its nodes
    q = np.zeros((ny, nx))
    dxv = V[:, :-1] - V[:, 1:]; q[:, :-1] += gx * dxv; q[:, 1:] -= gx * dxv
    dyv = V[:-1, :] - V[1:, :]; q[:-1, :] += gy * dyv; q[1:, :] -= gy * dyv
    out = {}
    for k, lab in enumerate(names):
        out[lab] = float(q[cmap == k].sum()) * EPS0 * 1e9      # F/m -> pF/mm is *1e9 ... (F/m * 1e12 pF/F * 1e-3 m/mm)
    out['_far'] = float(q[bnd].sum()) * EPS0 * 1e9
    return out

def xgrid(half=1.5, step=0.01):
    return np.round(np.arange(-half, half + 1e-9, step), 6)

if __name__ == '__main__':
    import time
    xs = xgrid(2.0)
    t = time.time()
    # validation: 0.15 mm microstrip on L1 over a solid In1 plane, compare with Hammerstad-Jensen
    r = solve(xs, {'F': [(-0.075, 0.075, 'self')], 'I1': [(-2.0, 2.0, 'gnd')]})
    print('microstrip 0.15 over In1:', {k: round(v * 1000, 2) for k, v in r.items()}, 'fF/mm', round(time.time() - t, 2), 's')
    # Hammerstad-Jensen (no solder mask)
    import math
    w, h, er = 0.15, H_PP, ER_PP
    u = w / h
    a = 1 + math.log((u**4 + (u/52)**2) / (u**4 + 0.432)) / 49 + math.log(1 + (u/18.1)**3) / 18.7
    bb = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * bb)
    f = 6 + (2 * math.pi - 6) * math.exp(-(30.666 / u) ** 0.7528)
    z0 = 60 / math.sqrt(ee) * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))
    print('Hammerstad-Jensen: eeff', round(ee, 3), 'Z0', round(z0, 1), 'ohm, C', round(math.sqrt(ee) / (2.998e8 * z0) * 1e15 * 1e-3, 2), 'fF/mm')
