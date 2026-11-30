# Two-layer grid router for the remaining nets of the focal plane board (everything that is not a sense node,
# PIX line, bus or GND). Per net the existing copper is grouped into islands (pads, tracks, vias, In2 zones),
# then island after island is connected. 0.1 mm grid, 8 directions, only 45 degree bends, F.Cu closed over the
# pixel array, no new vias in the pixel array. Width, clearance and via size per net class.
import pcbnew, sys, os, math, heapq, time, json
import numpy as np
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
G, CLR = 0.1, 0.15
BEND_COST, VIA_COST = 0.6, 4.0
LAY = (pcbnew.B_Cu, pcbnew.F_Cu)
ALL = {pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu}
b = pcbnew.LoadBoard(OUT)
x0g, y0g = FX, FY
NX, NY = int(FW / G) + 1, int(FH / G) + 1
def gi(x, y): return int(round((x - x0g) / G)), int(round((y - y0g) / G))
def gx(i, j): return x0g + i * G, y0g + j * G
XEND = X0 + 127 * 1.27
PIX_Y1, PIX_Y2 = YA - 17.5, YB + 17.5
SKIP = {'GND', '5V_PIX_skip'}
POWER = {'5V_PIX', '5V_A', '10V5_SW', 'VDD_SW', '/Focal plane board/Focal power/12V_F'}
def width(net):
    # 5V_A, 10V5_SW and VDD_SW reach 0.25 mm QFN pins at 0.5 mm pitch next to the address taps, so 0.2 mm.
    # They carry at most about 15 mA: 100 mm of 0.2 mm x 35 um copper is about 0.24 ohm, 3.6 mV drop.
    if net in ('5V_A', '10V5_SW', 'VDD_SW'): return 0.2
    return 0.4 if net in POWER else 0.2
def via_size(net): return (0.6, 0.3) if net in POWER else (0.45, 0.2)
def on_focal(x, y): return FX <= x <= FX + FW and FY <= y <= FY + FH

# ---------------------------------------------------------------- shapes of all copper
PADOF = {}            # (net, bbox) -> pad, to test goal cells against the real pad shape
shapes = []           # (kind, net, prm, layers)
items = []            # (net, kind, prm, layers) for island building
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        lay = ALL if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else {l for l in ALL if p.IsOnLayer(l)}
        prm = (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom()))
        shapes.append(('rect', p.GetNetname(), prm, lay))
        if p.GetNetname(): items.append((p.GetNetname(), 'rect', prm, lay)); PADOF[(p.GetNetname(), prm)] = p
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        prm = (ToMM(t.GetPosition().x), ToMM(t.GetPosition().y), ToMM(t.GetWidth(pcbnew.F_Cu)) / 2)
        shapes.append(('circle', t.GetNetname(), prm, ALL)); items.append((t.GetNetname(), 'circle', prm, ALL))
    else:
        prm = (ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), ToMM(t.GetWidth()) / 2)
        shapes.append(('seg', t.GetNetname(), prm, {t.GetLayer()})); items.append((t.GetNetname(), 'seg', prm, {t.GetLayer()}))
zones = {}            # net -> list of SHAPE_POLY_SET outlines on In2 (plane nets)
for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetLayer() == pcbnew.In2_Cu and z.GetNetname() in ('5V_PIX', 'VDD_SW'):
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

e = int(math.ceil((0.5) / G))
edge = np.zeros((NX, NY), dtype=bool); edge[:e, :] = True; edge[-e:, :] = True; edge[:, :e] = True; edge[:, -e:] = True
pixarea = np.zeros((NX, NY), dtype=bool)
pi1, pj1 = gi(X0 - 2.0, PIX_Y1); pi2, pj2 = gi(XEND + 2.0, PIX_Y2); pixarea[pi1:pi2 + 1, pj1:pj2 + 1] = True
# the fan-out rows and the area just below them belong to the PIX lines: no new vias there either
fanband = np.zeros((NX, NY), dtype=bool); _, fj1 = gi(0, YA - 20.4); _, fj2 = gi(0, PIX_Y1); fanband[pi1:pi2 + 1, fj1:fj2 + 1] = True

# ---------------------------------------------------------------- islands per net
def touches(a, b_):
    """same-net geometric contact of two items on a common layer"""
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
def islands(net):
    its = [it for it in items if it[0] == net and on_focal(*(it[2][0], it[2][1]))]
    n = len(its); par = list(range(n))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i in range(n):
        for j in range(i + 1, n):
            if find(i) != find(j) and touches(its[i], its[j]): par[find(i)] = find(j)
    # plane nets: every via / through pad inside the In2 zone belongs to the zone island
    zid = None
    for pl in zones.get(net, []):
        for i, it in enumerate(its):
            if pcbnew.In2_Cu in it[3] and it[1] in ('circle', 'rect'):
                x, y = (it[2][0], it[2][1]) if it[1] == 'circle' else ((it[2][0] + it[2][2]) / 2, (it[2][1] + it[2][3]) / 2)
                if pl.Contains(pcbnew.VECTOR2I(MM(x), MM(y))):
                    if zid is None: zid = i
                    else: par[find(i)] = find(zid)
    groups = {}
    for i in range(n): groups.setdefault(find(i), []).append(its[i])
    return list(groups.values())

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
                    if not all(pad.HitTest(pcbnew.VECTOR2I(MM(x + ox), MM(y + oy)), 0)        # at least 0.1 mm inside the copper
                               for ox, oy in ((0, 0), (0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1))): continue
                for l in ls: out.add((a, c, l))
        if not out:
            a, c = gi((p[0] + p[2]) / 2, (p[1] + p[3]) / 2)
            for l in ls: out.add((a, c, l))
    else:
        n = max(1, int(math.hypot(p[2] - p[0], p[3] - p[1]) / G))
        for s in range(n + 1):
            a, c = gi(p[0] + (p[2] - p[0]) * s / n, p[1] + (p[3] - p[1]) * s / n)
            for l in ls: out.add((a, c, l))
    return out

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
COST = [1.0, 1.4142, 1.0, 1.4142, 1.0, 1.4142, 1.0, 1.4142]
# preferred directions north of the pixel array (mux band and strip): F.Cu horizontal, B.Cu vertical, so two
# long lines on the two layers can never stack into a wall that nothing can cross
_, NORTH_J = gi(0, PIX_Y1)
DCOST = {0: [3.0, 2.0 * 1.4142, 1.0, 2.0 * 1.4142, 3.0, 2.0 * 1.4142, 1.0, 2.0 * 1.4142],     # B.Cu: vertical cheap
         1: [1.0, 2.0 * 1.4142, 3.0, 2.0 * 1.4142, 1.0, 2.0 * 1.4142, 3.0, 2.0 * 1.4142]}     # F.Cu: horizontal cheap
NS = 2 * 9 * NX * NY                         # states: layer, direction (8 = free), cell
gbuf = np.full(NS, np.inf, dtype=np.float32); pbuf = np.full(NS, -1, dtype=np.int64)
def sid(i, j, l, d): return ((l * 9 + d) * NX + i) * NY + j
def unsid(s):
    j = s % NY; s //= NY; i = s % NX; s //= NX; d = s % 9; l = s // 9; return i, j, l, d
def astar(blk, viaok, starts, goals, zonegoal, window, limit=8_000_000):
    """A* on flat numpy arrays (cost and predecessor per state), so long nets fit in memory"""
    wi1, wj1, wi2, wj2 = window
    gl = [(i, j) for i, j, l in goals]
    if zonegoal is not None: gl += list(zip(*np.nonzero(zonegoal)))[:4000:20]
    ga = np.array(gl); gi1, gj1 = ga.min(0); gi2, gj2 = ga.max(0)
    def h(i, j):
        dx = max(gi1 - i, 0, i - gi2); dy = max(gj1 - j, 0, j - gj2)
        return max(dx, dy) + 0.4142 * min(dx, dy)
    touched = []
    openl = []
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
        B = blk[l]
        for nd in nds:
            di, dj = DIRS[nd]; ni, nj = i + di, j + dj
            if not (wi1 <= ni <= wi2 and wj1 <= nj <= wj2): continue
            if B[ni, nj] and (ni, nj, l) not in goals: continue
            if nd % 2 == 1 and B[i + di, j] and B[i, j + dj]: continue
            ng = g0 + (DCOST[l][nd] if nj < NORTH_J else COST[nd]) + (0.0 if (nd == d or d == 8) else BEND_COST)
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
    tt = np.array(touched, dtype=np.int64); gbuf[tt] = np.inf; pbuf[tt] = -1      # reset only what was used
    return path

def emit(path, net, endvia, w):
    ni = b.FindNet(net); vd, vdr = via_size(net); new = []
    def via(x, y):
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(vd)); v.SetDrill(MM(vdr))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(ni); b.Add(v)
        it = (net, 'circle', (x, y, vd / 2), ALL); shapes.append(('circle', net, (x, y, vd / 2), ALL)); items.append(it); new.append(it)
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
            it = (net, 'seg', (x1, y1, x2, y2, w / 2), {LAY[l]}); shapes.append(('seg', net, it[2], it[3])); items.append(it); new.append(it)
    if endvia: via(*gx(path[-1][0], path[-1][1]))
    return new

# ---------------------------------------------------------------- nets to route
nets = sorted({it[0] for it in items if on_focal(it[2][0], it[2][1])} - SKIP)
todo = []
for net in nets:
    import re as _re
    if _re.fullmatch(r'Net-\(D\d{3}-K\)', net) or '/PIX' in net or net.startswith('unconnected-'): continue
    isl = islands(net)
    if len(isl) > 1: todo.append((net, isl))
prio = lambda n: (0 if ('MUX_OUT' in n or n.endswith(('/CH1', '/CH2', '/CH3', '/CH4', '/CH5', '/CH6', '/CH7', '/CH8'))) else 1 if n in POWER else 2)
def extent(isl):
    xs = [it[2][0] for g in isl for it in g]; ys = [it[2][1] for g in isl for it in g]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))
# analog lines first, then the short local nets (they have the least freedom), the long rails last
todo.sort(key=lambda t: (0 if prio(t[0]) == 0 else 1, extent(t[1])))
print(f'{len(todo)} nets with {sum(len(i) - 1 for _, i in todo)} open connections', flush=True)
t0 = time.time(); fails = []
def route_net(net, isl, w):
    global shapes, items
    vd, _ = via_size(net)
    INFL = CLR + w / 2 + 0.01; VINFL = CLR + vd / 2 + 0.01      # 0.01 mm against grid rounding
    blk = [edge.copy(), edge | pixarea]
    vblk = np.zeros((NX, NY), dtype=bool)
    for kind, n, prm, lay in shapes:
        if n == net:
            # no new via inside an SMD pad, not even of the own net (solder would wick into it)
            if kind == 'rect' and lay != ALL: mark(vblk, kind, prm, vd / 2 + 0.05)
            continue
        for k, L in enumerate(LAY):
            if L in lay: mark(blk[k], kind, prm, INFL)
        mark(vblk, kind, prm, VINFL)
    # no vias of other nets inside the narrow VDD_SW pour (strips 2 mm wide): they would cut it apart
    if net != 'VDD_SW':
        for pl in zones.get('VDD_SW', []):
            bb = pl.BBox(); i1, j1 = gi(ToMM(bb.GetLeft()), ToMM(bb.GetTop())); i2, j2 = gi(ToMM(bb.GetRight()), ToMM(bb.GetBottom()))
            if not hasattr(route_net, 'vddmask'):
                m = np.zeros((NX, NY), dtype=bool)
                for i in range(max(i1 - 6, 0), min(i2 + 6, NX - 1) + 1):
                    for j in range(max(j1 - 6, 0), min(j2 + 6, NY - 1) + 1):
                        x, y = gx(i, j)
                        if pl.Contains(pcbnew.VECTOR2I(MM(x), MM(y))) or any(pl.Contains(pcbnew.VECTOR2I(MM(x + ox), MM(y + oy))) for ox, oy in ((0.55, 0), (-0.55, 0), (0, 0.55), (0, -0.55))):
                            m[i, j] = True
                route_net.vddmask = m
            vblk |= route_net.vddmask
    ev = int(math.ceil((0.3 + vd / 2 + 0.05) / G))                # vias keep the 0.3 mm copper-to-edge rule
    vedge = np.zeros((NX, NY), dtype=bool); vedge[:ev, :] = True; vedge[-ev:, :] = True; vedge[:, :ev] = True; vedge[:, -ev:] = True
    viaok = ~(edge | vedge | pixarea | fanband | vblk)
    zonegoal = None
    if net in zones:
        zonegoal = np.zeros((NX, NY), dtype=bool)
        for pl in zones[net]:
            bb = pl.BBox(); i1, j1 = gi(ToMM(bb.GetLeft()), ToMM(bb.GetTop())); i2, j2 = gi(ToMM(bb.GetRight()), ToMM(bb.GetBottom()))
            for i in range(max(i1, 0), min(i2, NX - 1) + 1, 2):
                for j in range(max(j1, 0), min(j2, NY - 1) + 1, 2):
                    if pl.Contains(pcbnew.VECTOR2I(MM(gx(i, j)[0]), MM(gx(i, j)[1]))): zonegoal[i, j] = True
        # a via into the plane only beyond the outermost pixel columns (the cell array itself takes no new vias)
        ci1, _ = gi(X0 - 1.6, 0); ci2, _ = gi(XEND + 1.6, 0)
        zonegoal[ci1:ci2 + 1, :] = False
        zonegoal &= ~(edge | vblk)
    in_zone = lambda it: any(pl.Contains(pcbnew.VECTOR2I(MM(it[2][0]), MM(it[2][1]))) for pl in zones.get(net, []))
    zisl = [g for g in isl if zonegoal is not None and any(pcbnew.In2_Cu in it[3] and in_zone(it) for it in g)]
    isl = [g for g in isl if not any(g is z for z in zisl)]       # the zone island is reached through the plane
    groups = [set().union(*(item_cells(it) for it in g)) for g in isl]
    groups = [g for g in groups if g]
    if not groups: print(f'{net}: nothing outside the plane', flush=True); return True
    tree = groups.pop(0); ok = True
    window = (1, 1, NX - 2, NY - 2)
    zone_done = zonegoal is None
    while groups or not zone_done:
        goals = set().union(*groups) if groups else set()
        zg = None if zone_done else zonegoal
        path = astar(blk, viaok, tree, goals, zg, window)
        if path is None:
            ok = False
            for g in groups:
                ii = [c[0] for c in g]; jj = [c[1] for c in g]
                print(f'   unreached island at {gx(sum(ii) / len(ii), sum(jj) / len(jj))}', flush=True)
            if not zone_done: print('   plane not reached', flush=True)
            break
        end = (path[-1][0], path[-1][1], path[-1][2])
        hit_zone = zg is not None and end not in goals
        new = emit(path, net, endvia=hit_zone, w=w)
        if hit_zone: zone_done = True
        else:
            k = next(i for i, g in enumerate(groups) if end in g); tree |= groups.pop(k)
        tree |= set().union(*(item_cells(it) for it in new))
    return ok
for net, isl in todo:
    n_items = len(items); n_shapes = len(shapes)
    ok = route_net(net, isl, width(net))
    if not ok and width(net) > 0.2:                  # power net blocked at its class width: retry at 0.2 mm
        ok = route_net(net, islands(net), 0.2)
    if not ok: fails.append(net)
    print(f'{net.split("/")[-1][:18]:18s} {"ok" if ok else "FAIL"} {time.time() - t0:.0f}s', flush=True)
print(f'routed {len(todo) - len(fails)} of {len(todo)} nets, failed: {fails}', flush=True)
removed = 0   # unused vias are removed afterwards by cleanup_vias.py, using KiCad's own DRC
pcbnew.SaveBoard(OUT, b)
os._exit(0)
