# Two-layer grid router for the controller board (F.Cu and B.Cu, In1 solid C_GND, rails as In2 pours).
# Same core as route_rest.py (0.1 mm grid, 8 directions, only 45 degree bends, no via in an SMD pad), with:
#  - the controller outline as the grid, the antenna keep-out blocked on all layers,
#  - every pad of a pour net (C_3V3, C_12V_F) gets its own short stub and via into its In2 pour,
#  - net order: buck switching nets and input path, analog chain, then the rest by size,
#  - widths per net with a 0.2 mm fallback where a wide track does not fit (QFN pins, 0.4 mm pitch),
#  - mild preferred directions (F.Cu horizontal, B.Cu vertical) so long lines do not wall each other in.
import pcbnew, sys, os, math, heapq, time, re
import numpy as np
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
ONLY = set(sys.argv[2:])                     # optional: route only these nets (debugging)
G, CLR = 0.1, 0.15
BEND_COST, VIA_COST = 0.6, 8.0          # vias cost about 8 grid steps: lines hug each other instead of hopping
# tuning knobs for experiments (environment), the defaults are the chosen values
BEND_COST = float(os.environ.get('RC_BEND', BEND_COST)); VIA_COST = float(os.environ.get('RC_VIA', VIA_COST))
ZONE_PEN = float(os.environ.get('RC_ZONE', 0.3))     # extra cost per cell for a digital net in the analog zone and back
SEED = int(os.environ.get('RC_SEED', 10))              # 0 = plain order by extent, else a shuffled variant
POLISH = int(os.environ.get('RC_POLISH', 2))          # rounds of rip-up and shorter reroute after convergence
LAY = (pcbnew.B_Cu, pcbnew.F_Cu)
ALL = {pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu}
b = pcbnew.LoadBoard(OUT)
x0g, y0g = CX, CY
NX, NY = int(round(CW / G)) + 1, int(round(CHt / G)) + 1
def gi(x, y): return int(round((x - x0g) / G)), int(round((y - y0g) / G))
def gx(i, j): return x0g + i * G, y0g + j * G
def on_ctrl(x, y): return CX - 0.01 <= x <= CX + CW + 0.01 and CY - 0.01 <= y <= CY + CHt + 0.01

P = '/Controller board/'
V12 = P + 'Controller power/C_12V_F'
ZONE_NETS = (V12, 'C_3V3')
WIDTH = {P + 'Controller power/C_12V_F': 0.4, 'Net-(D1001-K)': 0.8, 'Net-(D1001-A)': 0.8, 'Net-(U1001-SW)': 0.6,
         'C_3V3': 0.25, 'C_5VA': 0.3, 'C_5V3REF': 0.3, 'C_10V5': 0.3, 'C_3V3A': 0.3, P + 'MCU/DVDD_1V1': 0.25,
         P + 'MCU/C_VBUS': 0.3}
def width(net): return WIDTH.get(net, 0.2)
POWER = set(WIDTH)
BIGVIA = {V12, 'Net-(D1001-K)', 'Net-(D1001-A)', 'Net-(U1001-SW)'}
def via_size(net): return (0.6, 0.3) if net in BIGVIA else (0.45, 0.2)    # rails at the logic pins carry milliamps
FIRST = ['Net-(D1001-A)', 'Net-(D1001-K)', 'Net-(U1001-SW)', 'Net-(U1001-BST)', 'Net-(U1001-FB)', 'Net-(U1001-SS)',
         'Net-(U1101-D)', 'Net-(U1102--)', 'Net-(U1103-AINP)', P + 'ADC/REF_5V', 'Net-(U1104-FILT)', P + 'ADC/VREF_HALF',
         P + 'CONVST', P + 'SCLK', P + 'DOUT', P + 'DIN',
         'Net-(U1201-XIN)', 'Net-(U1201-XOUT)', 'Net-(C1215-Pad1)']

# ---------------------------------------------------------------- shapes of all copper on the controller
PADOF = {}
shapes = []; items = []
# Kelvin sense pins: their fixed sense track already joins the force side at the capacitor, nothing else may connect
# to them, so the pin and its track count as foreign copper for the router
SENSE = {('U1104', '5')}
sense_pads = [p for f in b.GetFootprints() for p in f.Pads() if (f.GetReference(), p.GetNumber()) in SENSE]
def on_sense(t):
    return any(sp.GetNetname() == t.GetNetname() and (sp.HitTest(t.GetStart()) or sp.HitTest(t.GetEnd())) for sp in sense_pads)
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        prm = (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom()))
        if not (on_ctrl(prm[0], prm[1]) or on_ctrl(prm[2], prm[3])): continue
        lay = ALL if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else {l for l in ALL if p.IsOnLayer(l)}
        if (f.GetReference(), p.GetNumber()) in SENSE: shapes.append(('rect', '#sense', prm, lay)); continue
        shapes.append(('rect', p.GetNetname(), prm, lay))
        if p.GetNetname(): items.append((p.GetNetname(), 'rect', prm, lay)); PADOF[(p.GetNetname(), prm)] = p
for t in b.GetTracks():
    if not on_ctrl(ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)) and not on_ctrl(ToMM(t.GetStart().x), ToMM(t.GetStart().y)): continue
    if t.GetClass() == 'PCB_VIA':
        prm = (ToMM(t.GetPosition().x), ToMM(t.GetPosition().y), ToMM(t.GetWidth(pcbnew.F_Cu)) / 2)
        shapes.append(('circle', t.GetNetname(), prm, ALL)); items.append((t.GetNetname(), 'circle', prm, ALL))
    else:
        prm = (ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), ToMM(t.GetWidth()) / 2)
        if on_sense(t): shapes.append(('seg', '#sense', prm, {t.GetLayer()})); continue
        shapes.append(('seg', t.GetNetname(), prm, {t.GetLayer()})); items.append((t.GetNetname(), 'seg', prm, {t.GetLayer()}))
zones = {}
for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.In2_Cu and z.GetNetname() in ZONE_NETS:
        zones.setdefault(z.GetNetname(), []).append(z.Outline())

def mark(grid, kind, prm, infl):
    if kind == 'circle':
        x, y, r = prm; R = r + infl; x1, y1, x2, y2 = x - R, y - R, x + R, y + R
    elif kind == 'rect':
        a, c, e, f = prm; x1, y1, x2, y2 = a - infl, c - infl, e + infl, f + infl
    else:
        xa, ya, xb, yb, r = prm; R = r + infl
        x1, y1, x2, y2 = min(xa, xb) - R, min(ya, yb) - R, max(xa, xb) + R, max(ya, yb) + R
    i1, j1 = gi(x1, y1); i2, j2 = gi(x2, y2)
    i1, j1 = max(i1 - 1, 0), max(j1 - 1, 0); i2, j2 = min(i2 + 1, NX - 1), min(j2 + 1, NY - 1)
    if i1 > i2 or j1 > j2: return
    xs = x0g + np.arange(i1, i2 + 1) * G; ys = y0g + np.arange(j1, j2 + 1) * G
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    if kind == 'circle': m = (X - x) ** 2 + (Y - y) ** 2 <= R * R
    elif kind == 'rect':
        dx = np.maximum(np.maximum(a - X, X - e), 0); dy = np.maximum(np.maximum(c - Y, Y - f), 0)
        m = dx * dx + dy * dy <= infl * infl
    else:
        vx, vy = xb - xa, yb - ya; L2 = vx * vx + vy * vy or 1e-12
        tt = np.clip(((X - xa) * vx + (Y - ya) * vy) / L2, 0, 1)
        m = (X - xa - tt * vx) ** 2 + (Y - ya - tt * vy) ** 2 <= R * R
    grid[i1:i2 + 1, j1:j2 + 1] |= m

def poly_mask(pl, grow=0.0):
    m = np.zeros((NX, NY), dtype=bool)
    bb = pl.BBox(); i1, j1 = gi(ToMM(bb.GetLeft()) - grow, ToMM(bb.GetTop()) - grow); i2, j2 = gi(ToMM(bb.GetRight()) + grow, ToMM(bb.GetBottom()) + grow)
    for i in range(max(i1, 0), min(i2, NX - 1) + 1):
        for j in range(max(j1, 0), min(j2, NY - 1) + 1):
            x, y = gx(i, j)
            if pl.Contains(pcbnew.VECTOR2I(MM(x), MM(y))) or (grow and any(pl.Contains(pcbnew.VECTOR2I(MM(x + ox), MM(y + oy)))
                                                                       for ox, oy in ((grow, 0), (-grow, 0), (0, grow), (0, -grow)))):
                m[i, j] = True
    return m

e = int(math.ceil(0.5 / G))
edge = np.zeros((NX, NY), dtype=bool); edge[:e, :] = True; edge[-e:, :] = True; edge[:, :e] = True; edge[:, -e:] = True
keepout = np.zeros((NX, NY), dtype=bool)          # rule areas with no tracks: the ESP32 antenna keep-out
rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
for f in b.GetFootprints():
    for z in f.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks(): rules.append(z)
# no other copper on F.Cu under package bodies: leadless ICs (pads and exposed pad under the body), the ESP32
# module, the USB receptacle and the crystal
body = np.zeros((NX, NY), dtype=bool)
for f in b.GetFootprints():
    if f.GetReference() not in ('U1101', 'U1103', 'U1201', 'U1202', 'U1301', 'J1202', 'Y1201', 'U1002', 'U1003', 'U1004'): continue
    fab = [g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab]
    if not fab: continue
    x1 = min(ToMM(g.GetLeft()) for g in fab); x2 = max(ToMM(g.GetRight()) for g in fab)
    y1 = min(ToMM(g.GetTop()) for g in fab); y2 = max(ToMM(g.GetBottom()) for g in fab)
    if f.GetReference() == 'U1301': x2 = min(x2, CX + CW)
    i1, j1 = gi(x1 + 0.35, y1 + 0.35); i2, j2 = gi(x2 - 0.35, y2 - 0.35)      # every pad keeps a free outer part
    body[max(i1, 0):min(i2, NX - 1) + 1, max(j1, 0):min(j2, NY - 1) + 1] = True
for z in rules:
    bb = z.GetBoundingBox()
    if not (on_ctrl(ToMM(bb.GetLeft()), ToMM(bb.GetTop())) or on_ctrl(ToMM(bb.GetRight()), ToMM(bb.GetBottom()))): continue
    keepout |= poly_mask(z.Outline(), 0.3)

# ---------------------------------------------------------------- islands per net
def touches(a, b_):
    (_, ka, pa, la), (_, kb, pb, lb) = a, b_
    if not (la & lb): return False
    def pts(k, p):
        if k == 'seg': return [(p[0], p[1]), (p[2], p[3])]
        if k == 'circle': return [(p[0], p[1])]
        return [((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)]
    def inside(k, p, x, y, tol=0.02):
        if k == 'rect': return p[0] - tol <= x <= p[2] + tol and p[1] - tol <= y <= p[3] + tol
        if k == 'circle': return math.hypot(x - p[0], y - p[1]) <= p[2] + tol
        vx, vy = p[2] - p[0], p[3] - p[1]; L2 = vx * vx + vy * vy or 1e-12
        t = max(0, min(1, ((x - p[0]) * vx + (y - p[1]) * vy) / L2))
        return math.hypot(x - p[0] - t * vx, y - p[1] - t * vy) <= p[4] + tol
    return any(inside(kb, pb, x, y) for x, y in pts(ka, pa)) or any(inside(ka, pa, x, y) for x, y in pts(kb, pb))
def in_zone(net, it):
    if pcbnew.In2_Cu not in it[3] or it[1] == 'seg': return False
    x, y = (it[2][0], it[2][1]) if it[1] == 'circle' else ((it[2][0] + it[2][2]) / 2, (it[2][1] + it[2][3]) / 2)
    return any(pl.Contains(pcbnew.VECTOR2I(MM(x), MM(y))) for pl in zones.get(net, []))
def islands(net):
    its = [it for it in items if it[0] == net]
    n = len(its); par = list(range(n))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i in range(n):
        for j in range(i + 1, n):
            if find(i) != find(j) and touches(its[i], its[j]): par[find(i)] = find(j)
    zid = None
    for i, it in enumerate(its):
        if in_zone(net, it):
            if zid is None: zid = i
            else: par[find(i)] = find(zid)
    groups = {}
    for i in range(n): groups.setdefault(find(i), []).append(its[i])
    return list(groups.values()), (find(zid) if zid is not None else None), its, find

def item_cells(it):
    net, k, p, lay = it; out = set(); ls = [l for l, L in enumerate(LAY) if L in lay]
    if not ls: return out
    if k == 'circle':
        i, j = gi(p[0], p[1])
        for a in range(i - 1, i + 2):
            for c in range(j - 1, j + 2):
                x, y = gx(a, c)
                if math.hypot(x - p[0], y - p[1]) <= p[2] - 0.05:
                    for l in ls: out.add((a, c, l))
        if not out:
            for l in ls: out.add((i, j, l))
    elif k == 'rect':
        i1, j1 = gi(p[0] + 0.05, p[1] + 0.05); i2, j2 = gi(p[2] - 0.05, p[3] - 0.05)
        pad = PADOF.get((net, p))
        for a in range(i1, i2 + 1):
            for c in range(j1, j2 + 1):
                if pad is not None:
                    x, y = gx(a, c)
                    if not all(pad.HitTest(pcbnew.VECTOR2I(MM(x + ox), MM(y + oy)), 0)
                               for ox, oy in ((0, 0), (0.07, 0), (-0.07, 0), (0, 0.07), (0, -0.07))): continue
                for l in ls: out.add((a, c, l))
        if not out:
            a, c = gi((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)
            for l in ls: out.add((a, c, l))
    else:
        n = max(1, int(math.hypot(p[2] - p[0], p[3] - p[1]) / G))
        for s in range(n + 1):
            a, c = gi(p[0] + (p[2] - p[0]) * s / n, p[1] + (p[3] - p[1]) * s / n)
            for l in ls: out.add((a, c, l))
    out = {(a, c, l) for a, c, l in out if 0 <= a < NX and 0 <= c < NY}
    return out

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
D2 = 1.4142
DCOST = {0: [1.4, 1.2 * D2, 1.0, 1.2 * D2, 1.4, 1.2 * D2, 1.0, 1.2 * D2],     # B.Cu: vertical preferred
         1: [1.0, 1.2 * D2, 1.4, 1.2 * D2, 1.0, 1.2 * D2, 1.4, 1.2 * D2]}     # F.Cu: horizontal preferred
NS = 2 * 9 * NX * NY
gbuf = np.full(NS, np.inf, dtype=np.float32); pbuf = np.full(NS, -1, dtype=np.int64)
def sid(i, j, l, d): return ((l * 9 + d) * NX + i) * NY + j
def unsid(s):
    j = s % NY; s //= NY; i = s % NX; s //= NX; d = s % 9; l = s // 9; return i, j, l, d
def astar(blk, viaok, starts, goals, zonegoal, limit=2_500_000):
    gl = [(i, j) for i, j, l in goals]
    if zonegoal is not None:
        zz = list(zip(*np.nonzero(zonegoal)))
        gl += zz[::max(1, len(zz) // 3000)]
    ga = np.array(gl); gi1, gj1 = ga.min(0); gi2, gj2 = ga.max(0)
    def h(i, j):
        if zonegoal is not None: return 0.0
        dx = max(gi1 - i, 0, i - gi2); dy = max(gj1 - j, 0, j - gj2)
        return max(dx, dy) + 0.4142 * min(dx, dy)
    touched = []; openl = []
    for (i, j, l) in starts:
        s = sid(i, j, l, 8); gbuf[s] = 0.0; pbuf[s] = -1; touched.append(s); heapq.heappush(openl, (h(i, j), 0.0, s))
    n = 0; found = None
    while openl:
        f, g0, s = heapq.heappop(openl)
        if gbuf[s] < g0 - 1e-6: continue
        i, j, l, d = unsid(s)
        if (i, j, l) in goals or (zonegoal is not None and zonegoal[i, j] and viaok[i, j] and d != 8): found = s; break
        n += 1
        if n > limit: break
        nds = range(8) if d == 8 else (d, (d + 1) % 8, (d - 1) % 8)
        B = blk[l]
        for nd in nds:
            di, dj = DIRS[nd]; ni, nj = i + di, j + dj
            if not (0 <= ni < NX and 0 <= nj < NY): continue
            if B[ni, nj] and (ni, nj, l) not in goals: continue
            if nd % 2 == 1 and B[i + di, j] and B[i, j + dj]: continue
            ng = g0 + DCOST[l][nd] + (0.0 if (nd == d or d == 8) else BEND_COST)
            ns = sid(ni, nj, l, nd)
            if ng < gbuf[ns]:
                if gbuf[ns] == np.inf: touched.append(ns)
                gbuf[ns] = ng; pbuf[ns] = s; heapq.heappush(openl, (ng + h(ni, nj), ng, ns))
        if d != 8 and viaok[i, j]:
            ns = sid(i, j, 1 - l, 8); ng = g0 + VIA_COST
            if ng < gbuf[ns]:
                if gbuf[ns] == np.inf: touched.append(ns)
                gbuf[ns] = ng; pbuf[ns] = s; heapq.heappush(openl, (ng + h(i, j), ng, ns))
    path = None
    if found is not None:
        path = []; s = found
        while s != -1: path.append(unsid(s)); s = int(pbuf[s])
        path = path[::-1]
    tt = np.array(touched, dtype=np.int64); gbuf[tt] = np.inf; pbuf[tt] = -1
    return path

conns = []            # (net, [(board object, shape tuple, item tuple)]) per routed connection
def emit(path, net, endvia, w):
    ni = b.FindNet(net); vd, vdr = via_size(net); new = []; rec = []; conns.append((net, rec))
    def via(x, y):
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(vd)); v.SetDrill(MM(vdr))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(ni); b.Add(v)
        it = (net, 'circle', (x, y, vd / 2), ALL); sh = ('circle', net, it[2], ALL); shapes.append(sh); items.append(it); new.append(it)
        rec.append((v, sh, it))
    runs = []; cur = [path[0]]
    for s in path[1:]:
        if s[2] != cur[-1][2]: runs.append(cur); via(*gx(s[0], s[1])); cur = [s]
        else: cur.append(s)
    runs.append(cur)
    for run in runs:
        l = run[0][2]
        if len(run) < 2: continue
        pts = [run[0]]
        for k in range(1, len(run) - 1):
            a, c, e2 = run[k - 1], run[k], run[k + 1]
            if (c[0] - a[0], c[1] - a[1]) != (e2[0] - c[0], e2[1] - c[1]): pts.append(c)
        pts.append(run[-1])
        xy = [gx(s[0], s[1]) for s in pts]
        for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w))
            t.SetLayer(LAY[l]); t.SetNet(ni); b.Add(t)
            it = (net, 'seg', (x1, y1, x2, y2, w / 2), {LAY[l]}); sh = ('seg', net, it[2], it[3]); shapes.append(sh); items.append(it); new.append(it)
            rec.append((t, sh, it))
    if endvia: via(*gx(path[-1][0], path[-1][1]))
    return new

zmask = {net: np.logical_or.reduce([poly_mask(pl) for pl in pls]) for net, pls in zones.items()}

def sbox(kind, prm):
    if kind == 'circle': return prm[0] - prm[2], prm[1] - prm[2], prm[0] + prm[2], prm[1] + prm[2]
    if kind == 'rect': return prm
    return min(prm[0], prm[2]) - prm[4], min(prm[1], prm[3]) - prm[4], max(prm[0], prm[2]) + prm[4], max(prm[1], prm[3]) + prm[4]

def obstacles(net, w, win=None):
    """blocked cells per layer and allowed via cells; with a window (mm box) only that part of the board is searched"""
    vd, _ = via_size(net)
    INFL = CLR + w / 2 + 0.01; VINFL = CLR + vd / 2 + 0.01
    blk = [edge | keepout, edge | keepout | body]
    vblk = np.zeros((NX, NY), dtype=bool)
    for kind, n, prm, lay in shapes:
        if win is not None:
            a, c, e_, f = sbox(kind, prm)
            if e_ < win[0] - 1 or a > win[2] + 1 or f < win[1] - 1 or c > win[3] + 1: continue
        if n == net:
            if kind == 'rect' and lay != ALL: mark(vblk, kind, prm, vd / 2 + 0.05)      # no via in an SMD pad
            continue
        for k, L in enumerate(LAY):
            if L in lay: mark(blk[k], kind, prm, INFL)
        mark(vblk, kind, prm, VINFL)
    ev = int(math.ceil((0.3 + vd / 2 + 0.05) / G))
    vedge = np.zeros((NX, NY), dtype=bool); vedge[:ev, :] = True; vedge[-ev:, :] = True; vedge[:, :ev] = True; vedge[:, -ev:] = True
    if win is not None:
        out = np.ones((NX, NY), dtype=bool)
        i1, j1 = gi(win[0], win[1]); i2, j2 = gi(win[2], win[3])
        out[max(i1, 0):min(i2, NX - 1) + 1, max(j1, 0):min(j2, NY - 1) + 1] = False
        blk = [blk[0] | out, blk[1] | out]; vedge |= out
    viaok = ~(edge | vedge | keepout | vblk)
    return blk, viaok

def connect(net, start_items, goal_groups, to_zone, w):
    """route from the start island to any goal island (or into the pour); first inside a window around the
    island(s), then over the whole board. Returns (ok, reached index or -1)"""
    boxes = [sbox(it[1], it[2]) for it in start_items]
    for g in goal_groups:
        boxes += [sbox(it[1], it[2]) for it in g]
    m = 6.0 if to_zone and not goal_groups else 5.0
    win = (min(bx[0] for bx in boxes) - m, min(bx[1] for bx in boxes) - m, max(bx[2] for bx in boxes) + m, max(bx[3] for bx in boxes) + m)
    starts = set().union(*(item_cells(it) for it in start_items))
    goals = set(); owner = {}
    for k, g in enumerate(goal_groups):
        for c in set().union(*(item_cells(it) for it in g)):
            goals.add(c); owner[c] = k
    if not starts or (not goals and not to_zone): return False, -1
    for wn in (win, None):
        blk, viaok = obstacles(net, w, wn)
        zg = (zmask[net] & viaok) if to_zone else None
        if zg is not None and not zg.any() and not goals: continue
        path = astar(blk, viaok, starts, goals, zg)
        if path is not None: break
    if path is None: return False, -1
    end = path[-1][:3]
    hit_zone = end not in goals
    emit(path, net, endvia=hit_zone, w=w)
    return True, (-1 if hit_zone else owner[end])

# ---------------------------------------------------------------- nets to route
nets = sorted({it[0] for it in items} - {'C_GND', ''})
nets = [n for n in nets if not n.startswith('unconnected-') and (not ONLY or n in ONLY)]
def extent(isl):
    xs = [it[2][0] for g in isl for it in g]; ys = [it[2][1] for g in isl for it in g]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))
todo = []
for net in nets:
    isl, zroot, its, find = islands(net)
    if net in ZONE_NETS or len(isl) > 1: todo.append((net, extent(isl)))
U_FINE = {'U1201', 'U1101'}          # nets on the fine-pitch QFNs go first: their pin escape closes fastest
fine = {p.GetNetname() for f in b.GetFootprints() if f.GetReference() in U_FINE for p in f.Pads()}
def order(t):
    net, ext = t
    if net in FIRST: return (0, FIRST.index(net), 0)
    if net in fine and net not in ZONE_NETS: return (1, 0, ext)
    if net in ZONE_NETS: return (2, 0, ext)
    return (3, 0, ext)
todo.sort(key=order)
print(f'{len(todo)} nets to route', flush=True)

def near(rec_items, pts, d):
    for _, _, it in rec_items:
        p = it[2]
        if it[1] == 'circle': q = [(p[0], p[1])]
        else: q = [(p[0], p[1]), (p[2], p[3]), ((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)]
        if any(math.hypot(a - x, c - y) < d for a, c in q for x, y in pts): return True
    return False
def rip(k):
    net, rec = conns[k]
    for obj, sh, it in rec:
        b.Delete(obj); shapes.remove(sh); items.remove(it)
    conns[k] = (net, [])
def group_pts(g):
    return [((it[2][0] + it[2][2]) / 2, (it[2][1] + it[2][3]) / 2) if it[1] == 'rect' else (it[2][0], it[2][1]) for it in g]

def route_once(net):
    """one connection of the net; returns 'done', 'ok' or ('fail', points of the stuck islands)"""
    w0 = width(net); widths = (w0, 0.2) if w0 > 0.2 else (w0,)
    isl, _, _, _ = islands(net)
    if net in ZONE_NETS:
        outside = [g for g in isl if not any(in_zone(net, it) for it in g)]
        if not outside: return 'done'
        g = outside[0]
        for w in widths:
            if connect(net, g, [], True, w)[0]: return 'ok'
        others = [o for o in isl if o is not g]
        for w in widths:
            if others and connect(net, g, others, False, w)[0]: return 'ok'
        return ('fail', group_pts(g))
    if len(isl) < 2: return 'done'
    isl.sort(key=lambda g: -len(g))
    for w in widths:
        if connect(net, isl[0], isl[1:], False, w)[0]: return 'ok'
    return ('fail', [p for g in isl[1:] for p in group_pts(g)] + group_pts(isl[0])[:4])

t0 = time.time()
# ================================================================ phase A: fixed nets, greedy with rip-up
# the power stage, the analog chain, SPI, crystal and the mux address bundle in their FIRST order, and the
# analog rails at their full width. They become fixed copper for phase B.
# analog rails (C_5VA, C_5V3REF, C_10V5, C_3V3A) carry a few mA and negotiate in phase B at 0.2 mm; only the 12 V
# input with its wide stubs and big vias is fixed here
PHASE_A = [n for n, _ in todo if n in FIRST or n in BIGVIA]
PHASE_B = [n for n, _ in todo if n not in PHASE_A]
fails = []; ripped = {}
queue = list(PHASE_A)
while queue:
    net = queue.pop(0); status = None
    while True:
        r = route_once(net)
        if r == 'done': status = 'ok'; break
        if r == 'ok': continue
        pts = r[1]
        cand = [k for k, (n2, rec) in enumerate(conns) if rec and n2 != net and n2 in PHASE_A and n2 not in FIRST and ripped.get(n2, 0) < 3 and near(rec, pts, 1.5)]
        if not cand or ripped.get(net, 0) >= 6: status = 'FAIL'; break
        ripped[net] = ripped.get(net, 0) + 1
        for k in cand[:4]:
            v = conns[k][0]; ripped[v] = ripped.get(v, 0) + 1; rip(k)
            if v not in queue: queue.append(v)
    if status == 'FAIL': fails.append(net)
    print(f'A {net.split("/")[-1][:22]:22s} {status} {time.time() - t0:5.0f}s', flush=True)

# ================================================================ phase B: negotiated congestion (PathFinder)
# All remaining nets at 0.2 mm with 0.45 mm vias. Fixed copper (pads, phase A, power stage, fanout) is a hard
# obstacle; phase B routes may overlap each other at a price. After every pass the price of overlapping rises
# and contested cells get a growing history cost, until every net has found its own corridor.
PW, PVD = 0.2, 0.45
RT = CLR + PW / 2 + 0.01; RV = CLR + PVD / 2 + 0.01
def disk(r):
    n = int(math.ceil(r / G))
    return np.array([(a, c) for a in range(-n, n + 1) for c in range(-n, n + 1) if (a * G) ** 2 + (c * G) ** 2 <= r * r + 1e-9], dtype=np.int64)
D_TT, D_TV, D_VT, D_VV = disk(PW / 2 + RT), disk(PW / 2 + RV), disk(PVD / 2 + RT), disk(PVD / 2 + RV)

def mark_local(kind, prm, infl):
    if kind == 'circle':
        x, y, r = prm; R = r + infl; x1, y1, x2, y2 = x - R, y - R, x + R, y + R
    elif kind == 'rect':
        a, c, e, f = prm; x1, y1, x2, y2 = a - infl, c - infl, e + infl, f + infl
    else:
        xa, ya, xb, yb, r = prm; R = r + infl
        x1, y1, x2, y2 = min(xa, xb) - R, min(ya, yb) - R, max(xa, xb) + R, max(ya, yb) + R
    i1, j1 = gi(x1, y1); i2, j2 = gi(x2, y2)
    i1, j1 = max(i1 - 1, 0), max(j1 - 1, 0); i2, j2 = min(i2 + 1, NX - 1), min(j2 + 1, NY - 1)
    if i1 > i2 or j1 > j2: return None
    xs = x0g + np.arange(i1, i2 + 1) * G; ys = y0g + np.arange(j1, j2 + 1) * G
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    if kind == 'circle': m = (X - x) ** 2 + (Y - y) ** 2 <= R * R
    elif kind == 'rect':
        dx = np.maximum(np.maximum(a - X, X - e), 0); dy = np.maximum(np.maximum(c - Y, Y - f), 0)
        m = dx * dx + dy * dy <= infl * infl
    else:
        vx, vy = xb - xa, yb - ya; L2 = vx * vx + vy * vy or 1e-12
        tt = np.clip(((X - xa) * vx + (Y - ya) * vy) / L2, 0, 1)
        m = (X - xa - tt * vx) ** 2 + (Y - ya - tt * vy) ** 2 <= R * R
    ii, jj = np.nonzero(m)
    return ii + i1, jj + j1

fixT = [np.zeros((NX, NY), np.int16), np.zeros((NX, NY), np.int16)]; fixV = np.zeros((NX, NY), np.int16)
own = {}
for kind, n, prm, lay in shapes:
    o = own.setdefault(n, {'T0': [], 'T1': [], 'V': [], 'NV': []})
    for l, L in enumerate(LAY):
        if L in lay:
            idx = mark_local(kind, prm, RT)
            if idx is not None: np.add.at(fixT[l], idx, 1); o[f'T{l}'].append(idx)
    idx = mark_local(kind, prm, RV)
    if idx is not None: np.add.at(fixV, idx, 1); o['V'].append(idx)
    if kind == 'rect' and lay != ALL:
        idx = mark_local(kind, prm, PVD / 2 + 0.05)
        if idx is not None: o['NV'].append(idx)
ev = int(math.ceil((0.3 + PVD / 2 + 0.05) / G))
vedge = np.zeros((NX, NY), dtype=bool); vedge[:ev, :] = True; vedge[-ev:, :] = True; vedge[:, :ev] = True; vedge[:, -ev:] = True
def hard_for(net):
    o = own.get(net, {'T0': [], 'T1': [], 'V': [], 'NV': []})
    hT = []
    for l in (0, 1):
        a = fixT[l].copy()
        for idx in o[f'T{l}']: np.subtract.at(a, idx, 1)
        hT.append((a > 0) | edge | keepout | (body if l == 1 else False))
    v = fixV.copy()
    for idx in o['V']: np.subtract.at(v, idx, 1)
    hV = (v > 0) | edge | vedge | keepout
    for idx in o['NV']: hV[idx] = True
    return hT, hV

occT = [np.zeros((NX, NY), np.float32), np.zeros((NX, NY), np.float32)]; occV = np.zeros((NX, NY), np.float32)
histT = [np.zeros((NX, NY), np.float32), np.zeros((NX, NY), np.float32)]; histV = np.zeros((NX, NY), np.float32)

def astar_pf(hT, hV, eT, eV, starts, goals, zonegoal, win, limit=1_500_000):
    wi1, wj1, wi2, wj2 = win
    gl = [(i, j) for i, j, l in goals]
    if zonegoal is not None:
        zz = list(zip(*np.nonzero(zonegoal)))
        gl += zz[::max(1, len(zz) // 3000)]
    if not gl: return None
    ga = np.array(gl); gi1, gj1 = ga.min(0); gi2, gj2 = ga.max(0)
    def h(i, j):
        if zonegoal is not None: return 0.0
        dx = max(gi1 - i, 0, i - gi2); dy = max(gj1 - j, 0, j - gj2)
        return max(dx, dy) + 0.4142 * min(dx, dy)
    touched = []; openl = []
    for (i, j, l) in starts:
        s = sid(i, j, l, 8); gbuf[s] = 0.0; pbuf[s] = -1; touched.append(s); heapq.heappush(openl, (h(i, j), 0.0, s))
    n = 0; found = None
    while openl:
        f, g0, s = heapq.heappop(openl)
        if gbuf[s] < g0 - 1e-6: continue
        i, j, l, d = unsid(s)
        if (i, j, l) in goals or (zonegoal is not None and zonegoal[i, j] and d != 8): found = s; break
        n += 1
        if n > limit: break
        nds = range(8) if d == 8 else (d, (d + 1) % 8, (d - 1) % 8)
        B = hT[l]; E = eT[l]
        for nd in nds:
            di, dj = DIRS[nd]; ni, nj = i + di, j + dj
            if not (wi1 <= ni <= wi2 and wj1 <= nj <= wj2): continue
            if B[ni, nj] and (ni, nj, l) not in goals: continue
            if nd % 2 == 1 and B[i + di, j] and B[i, j + dj]: continue
            ng = g0 + DCOST[l][nd] + (0.0 if (nd == d or d == 8) else BEND_COST) + E[ni, nj]
            ns = sid(ni, nj, l, nd)
            if ng < gbuf[ns]:
                if gbuf[ns] == np.inf: touched.append(ns)
                gbuf[ns] = ng; pbuf[ns] = s; heapq.heappush(openl, (ng + h(ni, nj), ng, ns))
        if d != 8 and not hV[i, j]:
            ns = sid(i, j, 1 - l, 8); ng = g0 + VIA_COST + eV[i, j]
            if ng < gbuf[ns]:
                if gbuf[ns] == np.inf: touched.append(ns)
                gbuf[ns] = ng; pbuf[ns] = s; heapq.heappush(openl, (ng + h(i, j), ng, ns))
    path = None
    if found is not None:
        path = []; s = found
        while s != -1: path.append(unsid(s)); s = int(pbuf[s])
        path = path[::-1]
    tt = np.array(touched, dtype=np.int64); gbuf[tt] = np.inf; pbuf[tt] = -1
    return path

ownc = {}                 # net -> grid cells inside its own fixed copper (pads, fixed tracks); not stamped or checked
def path_geom(path, endvia, net):
    oc = ownc.get(net, ())
    cells = [[], []]; vias = []
    for k, (i, j, l, d) in enumerate(path):
        if (i, j, l) not in oc: cells[l].append((i, j))
        if k and path[k - 1][2] != l: vias.append((i, j))
    if endvia: vias.append((path[-1][0], path[-1][1]))
    return cells, vias
def stamp(cells, vias, sign):
    def add(arr, centers, dsk):
        if not centers: return
        c = np.array(centers, dtype=np.int64)
        pts = (c[:, None, :] + dsk[None, :, :]).reshape(-1, 2)
        ok = (pts[:, 0] >= 0) & (pts[:, 0] < NX) & (pts[:, 1] >= 0) & (pts[:, 1] < NY)
        pts = pts[ok]; np.add.at(arr, (pts[:, 0], pts[:, 1]), sign)
    for l in (0, 1):
        add(occT[l], cells[l], D_TT); add(occV, cells[l], D_TV)
        add(occT[l], vias, D_VT)
    add(occV, vias, D_VV)

isl0 = {net: islands(net)[0] for net in PHASE_B}
for net in PHASE_B:
    ownc[net] = set().union(*(item_cells(it) for g in isl0[net] for it in g)) if isl0[net] else set()
def win_of(groups, m):
    boxes = [sbox(it[1], it[2]) for g in groups for it in g]
    x1 = min(bx[0] for bx in boxes) - m; y1 = min(bx[1] for bx in boxes) - m
    x2 = max(bx[2] for bx in boxes) + m; y2 = max(bx[3] for bx in boxes) + m
    i1, j1 = gi(x1, y1); i2, j2 = gi(x2, y2)
    return max(i1, 1), max(j1, 1), min(i2, NX - 2), min(j2, NY - 2)
FULL = (1, 1, NX - 2, NY - 2)
routes = {}
AX = gi(CX + 44.6, CY)[0]                  # analog zone: west of the C_3V3 pour edge
zone_of = {}
for net in PHASE_B:
    xs_ = [((it[2][0] + it[2][2]) / 2 if it[1] == 'rect' else it[2][0]) for g in isl0[net] for it in g if it[1] in ('rect',)]
    zone_of[net] = 'A' if xs_ and sum(1 for x in xs_ if x < CX + 44.6) * 2 > len(xs_) else 'D'
zpen = {'A': np.zeros((NX, NY), np.float32), 'D': np.zeros((NX, NY), np.float32)}
zpen['A'][AX:, :] = ZONE_PEN; zpen['D'][:AX, :] = ZONE_PEN
def pf_route(net, pf, use_hist=True):
    hT, hV = hard_for(net)
    zp = zpen[zone_of.get(net, 'D')]
    eT = [(histT[l] if use_hist else 0.0) + pf * occT[l] + zp for l in (0, 1)]; eV = (histV if use_hist else 0.0) + pf * occV
    isl = isl0[net]; out = []
    if net in ZONE_NETS:
        zg = zmask[net] & ~hV
        for g in isl:
            if any(in_zone(net, it) for it in g): continue
            st = set().union(*(item_cells(it) for it in g))
            path = astar_pf(hT, hV, eT, eV, st, set(), zg, win_of([g], 6.0))
            if path is None: path = astar_pf(hT, hV, eT, eV, st, set(), zg, FULL)
            if path is None: return None
            out.append((path, True))
        return out
    groups = [set().union(*(item_cells(it) for it in g)) for g in isl]
    groups = [g for g in groups if g]
    groups.sort(key=lambda g: -len(g))
    tree = set(groups.pop(0)); wn = win_of(isl, 6.0)
    while groups:
        goals = set().union(*groups)
        path = astar_pf(hT, hV, eT, eV, tree, goals, None, wn)
        if path is None: path = astar_pf(hT, hV, eT, eV, tree, goals, None, FULL)
        if path is None: return None
        out.append((path, False))
        end = tuple(path[-1][:3])
        k = next(i for i, g in enumerate(groups) if end in g); tree |= groups.pop(k)
        for (i, j, l, d) in path: tree.add((i, j, l))
        for (i, j) in path_geom(path, False, net)[1]: tree.add((i, j, 0)); tree.add((i, j, 1))
    return out
def conflicts(net):
    """cells of the net's routes that lie in the keep-out of another phase B net"""
    bad = []
    for path, ev_ in routes.get(net, []):
        cells, vias = path_geom(path, ev_, net)
        stamp(cells, vias, -1)                   # own marks out
        for l in (0, 1):
            for (i, j) in cells[l]:
                if occT[l][i, j] > 0.5: bad.append((i, j, l))
        for (i, j) in vias:
            if occV[i, j] > 0.5: bad.append((i, j, 2))
        stamp(cells, vias, +1)
    return bad

def unmark(net):
    for path, ev_ in routes.get(net, []): stamp(*path_geom(path, ev_, net), -1)
def remark(net):
    for path, ev_ in routes.get(net, []): stamp(*path_geom(path, ev_, net), +1)
PB = sorted(PHASE_B, key=lambda n: extent(isl0[n]) if isl0[n] else 0)
if SEED:
    import random; rnd = random.Random(SEED)
    PB = sorted(PB, key=lambda n: (extent(isl0[n]) if isl0[n] else 0) * rnd.uniform(0.6, 1.4))
hard_fail = set(); need = set(PB); pf = 0.6
for it in range(40):
    for net in PB:
        if net not in need: continue
        unmark(net)
        r = pf_route(net, pf)
        if r is None: hard_fail.add(net); routes[net] = []; continue
        hard_fail.discard(net); routes[net] = r; remark(net)
    conf = {}
    for net in PB:
        c = conflicts(net)
        if c: conf[net] = c
    print(f'B pass {it + 1}: {len(conf)} nets in conflict, {len(hard_fail)} without any path, pf {pf:.2f}, {time.time() - t0:5.0f}s', flush=True)
    if not conf and not hard_fail: break
    if it % 5 == 4:
        if hard_fail: print('     no path:', sorted(n.split('/')[-1] for n in hard_fail), flush=True)
        for net, cells in sorted(conf.items(), key=lambda kv: -len(kv[1]))[:12]:
            x, y = gx(cells[0][0], cells[0][1]); print(f'     {net.split("/")[-1][:20]:20s} {len(cells):3d} cells, first at ({x - CX:.1f}, {y - CY:.1f}) L{cells[0][2]}', flush=True)
    for net, cells in conf.items():
        for (i, j, l) in cells:
            if l == 2: histV[i, j] += 0.6
            else: histT[l][i, j] += 0.6
    need = set(conf) | hard_fail
    pf = min(pf * 1.35, 200.0)
# polish: with every net settled, each one in turn (longest first) is ripped up and rerouted against the others
# without history costs; the new route is kept only if it is collision free and shorter
def plen(r): return sum(len(p) + VIA_COST * sum(1 for a, c in zip(p, p[1:]) if a[2] != c[2]) for p, _ in r)
if not conf and not hard_fail:
    for rnd_ in range(POLISH):
        better = 0
        for net in sorted(PB, key=lambda n: -plen(routes.get(n, []))):
            old = routes.get(net, [])
            if not old: continue
            unmark(net); r = pf_route(net, 1e5, use_hist=False)
            if r is not None and plen(r) < plen(old) - 0.5:
                routes[net] = r; remark(net)
                if conflicts(net): unmark(net); routes[net] = old; remark(net)
                else: better += 1
            else: remark(net)
        print(f'polish round {rnd_ + 1}: {better} nets shorter', flush=True)
        if not better: break
# whatever still collides is dropped, worst first, and reported
while True:
    conf = {n: len(c) for n in PB if (c := conflicts(n))}
    if not conf: break
    worst = max(conf, key=conf.get); unmark(worst); routes[worst] = []; hard_fail.add(worst)
# second chance for the dropped nets, smallest first: everything placed so far is now strictly in the way
# (huge present cost, no history), so a net only comes back if it finds a free corridor of its own
for net in sorted(hard_fail, key=lambda n: extent(isl0[n]) if isl0[n] else 0):
    r = pf_route(net, 1e5)
    if r is None: continue
    routes[net] = r; remark(net)
    if conflicts(net): unmark(net); routes[net] = []
    else: hard_fail.discard(net); print(f'     second chance: {net.split("/")[-1]} routed', flush=True)
for net in PB:
    for path, ev_ in routes.get(net, []): emit(path, net, ev_, PW)
fails = sorted(set(fails) | hard_fail)
# 90 degree corners left where a route meets fixed copper at a right angle (exit stubs, fixed straps): cut each
# corner with a short 45 degree piece. Corners inside a pad or on a via stay, the pad or via covers them.
ends = {}
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' or not on_ctrl(ToMM(t.GetStart().x), ToMM(t.GetStart().y)): continue
    for e in (0, 1):
        q = t.GetStart() if e == 0 else t.GetEnd()
        ends.setdefault((t.GetLayer(), t.GetNetCode(), q.x, q.y), []).append((t, e))
viapos = {(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA'}
allpads = [p for f in b.GetFootprints() for p in f.Pads()]
nch = 0
for (lay, nc, x, y), lst in ends.items():
    if len(lst) != 2 or (x, y) in viapos: continue
    (t1, e1), (t2, e2) = lst
    o1 = t1.GetEnd() if e1 == 0 else t1.GetStart(); o2 = t2.GetEnd() if e2 == 0 else t2.GetStart()
    v1 = (ToMM(o1.x - x), ToMM(o1.y - y)); v2 = (ToMM(o2.x - x), ToMM(o2.y - y))
    l1, l2 = math.hypot(*v1), math.hypot(*v2)
    if l1 < 1e-3 or l2 < 1e-3 or abs(v1[0] * v2[0] + v1[1] * v2[1]) > 1e-3 * l1 * l2: continue      # not 90 degrees
    pt = pcbnew.VECTOR2I(x, y)
    if any(p.IsOnLayer(lay) and p.HitTest(pt) for p in allpads): continue
    c = min(0.2, 0.45 * l1, 0.45 * l2)
    a = pcbnew.VECTOR2I(x + MM(v1[0] / l1 * c), y + MM(v1[1] / l1 * c)); d = pcbnew.VECTOR2I(x + MM(v2[0] / l2 * c), y + MM(v2[1] / l2 * c))
    (t1.SetStart if e1 == 0 else t1.SetEnd)(a); (t2.SetStart if e2 == 0 else t2.SetEnd)(d)
    t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(d); t.SetWidth(min(t1.GetWidth(), t2.GetWidth())); t.SetLayer(lay)
    t.SetNetCode(nc); b.Add(t); nch += 1
print(f'chamfered {nch} right-angle corners', flush=True)
print(f'routed {len(todo) - len(fails)} of {len(todo)} nets, failed: {fails}', flush=True)
pcbnew.SaveBoard(OUT, b)
os._exit(0)
