# Two-layer grid router (B.Cu and F.Cu): 0.1 mm grid, 8 directions, only 45 degree bends, vias placed
# by the router where all four layers are free. F.Cu is closed over the pixel array.
# Routes the PIX lines of the focal plane board from the pixel vias to the mux pins.
import pcbnew, sys, os, math, heapq, time
import numpy as np
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
G, W, CLR = 0.1, 0.15, 0.15                  # 0.15 mm = clearance of every net class that meets on L4
VD, VDR = 0.45, 0.2                      # via diameter / drill
VIA_COST, BEND_COST = 6.0, 0.6
LAY = (pcbnew.B_Cu, pcbnew.F_Cu)         # layer index 0 = B.Cu, 1 = F.Cu
b = pcbnew.LoadBoard(OUT)
x0g, y0g = FX, FY
NX, NY = int(FW / G) + 1, int(FH / G) + 1
def gi(x, y): return int(round((x - x0g) / G)), int(round((y - y0g) / G))
def gx(i, j): return x0g + i * G, y0g + j * G
XEND = X0 + 127 * 1.27
PIX_Y1, PIX_Y2 = YA - 17.5, YB + 17.5    # pixel array: F.Cu closed, no new vias

# shapes: (kind, net, prm, layers) layers = set of copper layer ids
ALL = {pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu}
shapes = []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH): lay = ALL
        else: lay = {l for l in ALL if p.IsOnLayer(l)}
        shapes.append(('rect', p.GetNetname(), (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())), lay))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        shapes.append(('circle', t.GetNetname(), (ToMM(t.GetPosition().x), ToMM(t.GetPosition().y), ToMM(t.GetWidth(pcbnew.F_Cu)) / 2), ALL))
    else:
        shapes.append(('seg', t.GetNetname(), (ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), ToMM(t.GetWidth()) / 2), {t.GetLayer()}))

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

e = int(math.ceil((0.45 + W / 2) / G))
edge = np.zeros((NX, NY), dtype=bool); edge[:e, :] = True; edge[-e:, :] = True; edge[:, :e] = True; edge[:, -e:] = True
# F.Cu closed over the pixel array, no new vias there
pixarea = np.zeros((NX, NY), dtype=bool)
pi1, pj1 = gi(X0 - 2.0, PIX_Y1); pi2, pj2 = gi(XEND + 2.0, PIX_Y2); pixarea[pi1:pi2 + 1, pj1:pj2 + 1] = True
# the mux band ends where the north strip begins (power blocks, J2): stay out of it with vias
stripy = np.zeros((NX, NY), dtype=bool); _, sj = gi(0, YA - 25.6); stripy[:, :sj] = True

fanzone = np.zeros((NX, NY), dtype=bool); _, fj = gi(0, YA - 19.6); fanzone[:, :fj] = True
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
COST = [1.0, 1.4142, 1.0, 1.4142, 1.0, 1.4142, 1.0, 1.4142]
def astar(blk, viaok, starts, goals, window):
    """blk[l]: blocked grid per layer, starts/goals: sets of (i, j, l). direction 8 = free (after start or via)"""
    wi1, wj1, wi2, wj2 = window
    ga = np.array([(i, j) for i, j, l in goals]); gi1, gj1 = ga.min(0); gi2, gj2 = ga.max(0)
    def h(i, j):
        dx = max(gi1 - i, 0, i - gi2); dy = max(gj1 - j, 0, j - gj2)
        return max(dx, dy) + 0.4142 * min(dx, dy)
    openl = []; gs = {}; par = {}
    for (i, j, l) in starts:
        s = (i, j, l, 8); gs[s] = 0.0; par[s] = None; heapq.heappush(openl, (h(i, j), 0.0, s))
    n = 0
    while openl:
        f, g0, s = heapq.heappop(openl)
        if gs.get(s, 1e18) < g0 - 1e-9: continue
        i, j, l, d = s
        if (i, j, l) in goals:
            path = []
            while s is not None: path.append(s); s = par[s]
            return path[::-1]
        n += 1
        if n > 1_500_000: return None
        nds = range(8) if d == 8 else (d, (d + 1) % 8, (d - 1) % 8)
        B = blk[l]
        for nd in nds:
            di, dj = DIRS[nd]; ni, nj = i + di, j + dj
            if not (wi1 <= ni <= wi2 and wj1 <= nj <= wj2): continue
            if B[ni, nj] and (ni, nj, l) not in goals: continue
            if nd % 2 == 1 and B[i + di, j] and B[i, j + dj]: continue
            ng = g0 + COST[nd] + (0.0 if (nd == d or d == 8) else BEND_COST)
            ns = (ni, nj, l, nd)
            if ng < gs.get(ns, 1e18):
                gs[ns] = ng; par[ns] = s; heapq.heappush(openl, (ng + h(ni, nj), ng, ns))
        if d != 8 and viaok[i, j]:                      # change layer through a new via
            ns = (i, j, 1 - l, 8); ng = g0 + VIA_COST
            if ng < gs.get(ns, 1e18):
                gs[ns] = ng; par[ns] = s; heapq.heappush(openl, (ng + h(i, j), ng, ns))
    return None

def cells_near(x, y, r, layers):
    i, j = gi(x, y); k = int(r / G) + 1; out = set()
    for a in range(i - k, i + k + 1):
        for c in range(j - k, j + k + 1):
            px, py = gx(a, c)
            if (px - x) ** 2 + (py - y) ** 2 <= r * r:
                for l in layers: out.add((a, c, l))
    if not out:
        for l in layers: out.add((i, j, l))
    return out
def cells_in_rect(prm, layers, shrink=0.05):
    a, c, e2, f = prm; out = set()
    i1, j1 = gi(a + shrink, c + shrink); i2, j2 = gi(e2 - shrink, f - shrink)
    for i in range(i1, i2 + 1):
        for j in range(j1, j2 + 1):
            for l in layers: out.add((i, j, l))
    return out

made = {}          # net -> (board items, shape tuples) created by this router, for rip-up
trash = []
def emit(path, net):
    """path of states -> tracks per layer, vias at layer changes; returns tree cells"""
    ni = b.FindNet(net); cells = set()
    items, shp = made.setdefault(net, ([], []))
    runs = []; cur = [path[0]]
    for s in path[1:]:
        if s[2] != cur[-1][2]:
            runs.append(cur); x, y = gx(s[0], s[1])
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(VD)); v.SetDrill(MM(VDR))
            v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(ni); b.Add(v)
            sh = ('circle', net, (x, y, VD / 2), ALL); shapes.append(sh); items.append(v); shp.append(sh)
            cur = [s]
        else: cur.append(s)
    runs.append(cur)
    for run in runs:
        l = run[0][2]; cells |= {(s[0], s[1], l) for s in run}
        if len(run) < 2: continue
        pts = [run[0]]
        for k in range(1, len(run) - 1):
            a, c, e2 = run[k - 1], run[k], run[k + 1]
            if (c[0] - a[0], c[1] - a[1]) != (e2[0] - c[0], e2[1] - c[1]): pts.append(c)
        pts.append(run[-1])
        xy = [gx(s[0], s[1]) for s in pts]
        for (x1, y1), (x2, y2) in zip(xy, xy[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(W))
            t.SetLayer(LAY[l]); t.SetNet(ni); b.Add(t)
            sh = ('seg', net, (x1, y1, x2, y2, W / 2), {LAY[l]}); shapes.append(sh); items.append(t); shp.append(sh)
    return cells

def ripup(net):
    global shapes
    if net not in made: return
    items, shp = made.pop(net)
    for it in items: b.Remove(it); trash.append(it)
    ids = {id(s) for s in shp}
    shapes = [s for s in shapes if id(s) not in ids]

# jobs: PIX nets, goal = the mux pin, starts = pixel PIX vias
FPm = {f.GetReference(): f for f in b.GetFootprints()}
fanvia = {}
for t_ in b.GetTracks():
    if t_.GetClass() == 'PCB_VIA' and '/PIX' in t_.GetNetname() and ToMM(t_.GetPosition().y) < YA - 19.0:
        fanvia[t_.GetNetname()] = (ToMM(t_.GetPosition().x), ToMM(t_.GetPosition().y))
jobs = []
vias_by_net = {}
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' and '/PIX' in t.GetNetname() and ToMM(t.GetPosition().y) > YA - 19.0:
        vias_by_net.setdefault(t.GetNetname(), []).append((ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)))
for c in range(1, 9):
    U = FPm[f'U{c}05']
    for p in U.Pads():
        net = p.GetNetname()
        if '/PIX' not in net: continue
        bb = p.GetBoundingBox()
        pn = int(p.GetNumber()); depth = 8 - pn if pn <= 8 else pn - 17      # 0 = innermost pin of its side
        jobs.append((net, (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())), vias_by_net[net], depth))
mx_of = lambda net: ToMM(FPm['U' + net.split('/CH')[1][0] + '05'].GetPosition().x)
# long lines first (row B), within a row the lines farthest from their mux first
jobs.sort(key=lambda j: fanvia[j[0]][0])            # west to east by fan via, the order the pin assignment was made in
jobs = [j[:3] for j in jobs]
INFL = CLR + W / 2
VINFL = CLR + VD / 2
t0 = time.time(); fails = []
def route_all(jobs, extra, twolayer=False):
  global fails
  for net, padrect, pix in jobs:
      ch = int(net.split('/CH')[1][0]); xc = X0 + (ch - 1) * 20.32
      wx1, wx2 = xc - 3.0 - extra, xc + 21.7 + extra    # every line stays (nearly) inside its own channel
      i1, _ = gi(wx1, 0); i2, _ = gi(wx2, 0)
      window = (max(i1, 1), 1, min(i2, NX - 2), NY - 2)
      blk = [edge.copy(), edge | pixarea]
      viaok = ~(edge | pixarea | stripy | fanzone) if twolayer else np.zeros((NX, NY), dtype=bool)   # layer change only in the band below the fan rows
      vblk = np.zeros((NX, NY), dtype=bool)
      for kind, n, prm, lay in shapes:
          xa = prm[0]; xb = prm[2] if kind != 'circle' else prm[0]
          if max(xa, xb) < wx1 - 1 or min(xa, xb) > wx2 + 1: continue
          if n != net:
              for k, L in enumerate(LAY):
                  if L in lay: mark(blk[k], kind, prm, INFL)
          mark(vblk, kind, prm, VINFL if n != net else VD / 2 + 0.15)   # a new via also keeps off own pads
      viaok &= ~vblk
      goals = cells_near(fanvia[net][0], fanvia[net][1], 0.15, (0, 1) if twolayer else (0,))
      order = sorted(pix, key=lambda v: -abs(v[1] - padrect[1]))
      ok = True; tree = None
      for k, v in enumerate(order):
          starts = cells_near(v[0], v[1], 0.15, (0,))
          path = astar(blk, viaok, starts, goals if tree is None else tree | goals, window)
          if path is None: ok = False; break
          cells = emit(path, net); tree = cells if tree is None else tree | cells
      if not ok: fails.append(net); ripup(net)
      print(f'{len(jobs) - len(fails)}/{jobs.index((net, padrect, pix)) + 1} {net.split("/")[-2]}/{net.split("/")[-1]} {"ok" if ok else "FAIL"} {time.time() - t0:.0f}s', flush=True)
if os.environ.get('ASSIGN'):
    # pin swapping: per mux side the lines are routed west to east, each to the next free fan via east of the
    # previous one, so the result is crossing-free; the chosen pins are written to a JSON file for the schematic
    import json
    ch = int(os.environ.get('ASSIGN_CH', '3'))
    U = FPm[f'U{ch}05']; mx = ToMM(U.GetPosition().x)
    pin_net = {int(p.GetNumber()): p.GetNetname() for p in U.Pads() if '/PIX' in p.GetNetname()}
    mapping = {}
    def try_side(nets, vias):
        """route the nets of one side in this order; returns (mapping part, failed net or None)"""
        part = {}; free = list(vias); last_x = -1e9
        for idx, net in enumerate(nets):
            pix = vias_by_net[net]
            cand = [v for v in free if v[0] > last_x]
            cand = cand[:len(cand) - (len(nets) - idx - 1)]          # leave one via for each line still to come
            cand_ids = {(v[0], v[1]) for v in cand}
            xc = X0 + (ch - 1) * 20.32; wx1, wx2 = xc - 3.0, xc + 21.7
            i1, _ = gi(wx1, 0); i2, _ = gi(wx2, 0); window = (max(i1, 1), 1, min(i2, NX - 2), NY - 2)
            blk = [edge.copy(), edge | pixarea]; viaok = np.zeros((NX, NY), dtype=bool)
            for kind, n, prm, lay in shapes:
                xa = prm[0]; xb = prm[2] if kind != 'circle' else prm[0]
                if max(xa, xb) < wx1 - 1 or min(xa, xb) > wx2 + 1: continue
                if kind == 'circle' and (prm[0], prm[1]) in cand_ids: continue        # free fan vias are targets
                if n != net:
                    for k_, L in enumerate(LAY):
                        if L in lay: mark(blk[k_], kind, prm, INFL)
            goals = set()
            for v in cand: goals |= cells_near(v[0], v[1], 0.15, (0,))
            tree = None
            for v in sorted(pix, key=lambda v: v[1]):
                path = astar(blk, viaok, cells_near(v[0], v[1], 0.15, (0,)), goals if tree is None else tree, window) if goals else None
                if path is None:
                    for n_ in nets[:idx + 1]: ripup(n_)
                    return part, net
                cells = emit(path, net)
                if tree is None:
                    end = gx(path[-1][0], path[-1][1])
                    used = min(cand, key=lambda v: (v[0] - end[0]) ** 2 + (v[1] - end[1]) ** 2)
                    free.remove(used); last_x = used[0]; part[used[2]] = int(net.split('PIX')[1])
                tree = cells if tree is None else tree | cells
        return part, None
    for side, pins in (('left', range(1, 9)), ('right', range(17, 25))):
        vias = sorted(((fanvia[pin_net[p]][0], fanvia[pin_net[p]][1], p) for p in pins))
        nets = sorted((pin_net[p] for p in pins), key=lambda n: min(v[0] for v in vias_by_net[n]))
        tried = set(); queue = [list(nets)]
        while queue:
            order = queue.pop(0)
            if tuple(order) in tried: continue
            tried.add(tuple(order))
            part, failed = try_side(order, vias)
            print(side, 'order', [n.split('PIX')[1] for n in order], 'failed', failed and failed.split('/')[-1], flush=True)
            if failed is None: mapping.update(part); break
            if len(tried) > 30: break
            i = order.index(failed)               # try the failed line at every other position, nearest first
            for j in sorted(range(len(order)), key=lambda j: abs(j - i)):
                if j == i: continue
                o = list(order); o.insert(j, o.pop(i)); queue.append(o)
    json.dump(mapping, open(os.environ['ASSIGN'], 'w'), indent=1)
    print('mapping pin -> pixel', dict(sorted(mapping.items())), flush=True)
    os._exit(0)
route_all(jobs, 0.0)
print(f'first pass: {len(jobs) - len(fails)} of {len(jobs)}, failed {len(fails)}', flush=True)
# second pass for the lines that need a crossing (channel borders): one layer change to F.Cu in the mux band
jobd = {j[0]: j for j in jobs}
best = None
for rnd in range(5):
    first = list(fails)
    if not first: break
    still = []
    for fnet in first:
        if fnet in made: continue                                  # routed meanwhile as a neighbour
        fx = [v[0] for v in jobd[fnet][2]]
        nb = [n for n in made if n != fnet and min(abs(v[0] - x) for v in jobd[n][2] for x in fx) < 3.0]
        for n in nb: ripup(n)
        fails = []
        route_all([jobd[fnet]], 0.0)                               # the enclosed line first, on L4 ...
        if fails:
            fails = []; route_all([jobd[fnet]], 0.0, twolayer=True)   # ... or with a layer change if it must cross
        ok_f = not fails; fails = []
        route_all(sorted((jobd[n] for n in nb), key=lambda j: fanvia[j[0]][0]), 0.0, twolayer=True)
        still += ([] if ok_f else [fnet]) + fails
    fails = sorted(set(n for n in jobd if n not in made))
    print(f'round {rnd + 1}: {len(fails)} open: {[f.split("/")[-2] + "/" + f.split("/")[-1] for f in fails]}', flush=True)

# rip-up and retry per channel: failed lines first, then the rest inner-first; failures of a try go first next time
for attempt in range(int(os.environ.get('RETRIES', '0'))):
    if not fails: break
    chans = sorted({f.split('/CH')[1][0] for f in fails})
    pri = list(fails); fails = []
    for ch in chans:
        cj = [j for j in jobs if f'/CH{ch}/' in j[0]]
        for j in cj: ripup(j[0])
        first_ = [j for j in cj if j[0] in pri]; rest = [j for j in cj if j[0] not in pri]
        route_all(first_ + rest, 0.0)
    print(f'retry {attempt + 1}: {len(fails)} still failed: {fails}', flush=True)
print(f'routed {len(jobs) - len(fails)} of {len(jobs)} PIX nets in {time.time() - t0:.0f} s, failed: {fails}', flush=True)
pcbnew.SaveBoard(OUT, b)
os._exit(0)
