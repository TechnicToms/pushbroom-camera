# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "shapely"]
# ///
# Per-pixel capacitance extraction from cross-sections sampled along the copper (see fd2d.py for the solver).
#   python extract.py sense   -> sense.json   (sense node: C to own guard, ground, other sense nodes, PIX, signals)
#   python extract.py pix     -> pix.json     (PIX node: L1/L4 line, guard zone, pads; sense node at 0.92 V)
import os, sys, json, math, time, collections
import numpy as np
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
from shapely.ops import unary_union
from geo import G, P, layer_items
import fd2d

MODE = sys.argv[1]
STEP, HALF, XSTEP = 0.1, 1.5, 0.01
GAIN = 0.92                                     # follower gain, sim/pixel_3t.cir
EPS0 = 8.854e-12
fps = {f[0]: f for f in G['fps']}
LAYS = ('F', 'I1', 'I2', 'B')
items = {L: layer_items(L) for L in LAYS}
trees = {L: STRtree([g for n, k, g, i in items[L]]) for L in LAYS}

sense = sorted({net for ref, num, net, k, pl in G['pads'] if ref.startswith('D') and fps[ref][1].startswith('CH') and net.endswith('-K)')})
pix_of = {}
for ref, num, net, k, pl in G['pads']:
    if ref.startswith('Q') and num == '3' and net in sense:
        pix_of[net] = [n for r, nu, n, kk, p in G['pads'] if r == ref and nu == '2'][0]
SENSE, PIXN = set(sense), set(pix_of.values())
QUIET = ('GND', '5V_PIX', '5V_A', '10V5_SW', 'VDD_SW', 'VRST')   # static nodes (AC ground)

def category(net, own_sense, own_pix):
    if net == own_sense: return 'self'
    if net == own_pix: return 'guard'
    if net in SENSE: return 'sns'
    if net in PIXN: return 'pix'
    if net == '' or any(net.endswith(q) for q in QUIET): return 'gnd'
    return 'sig'

def section(c, nrm, own_sense, own_pix, self_net, self_geom_center):
    """intervals per layer along the line c + t*nrm, t in [-HALF, HALF]; labels; raw net per side label"""
    line = LineString([(c[0] - HALF * nrm[0], c[1] - HALF * nrm[1]), (c[0] + HALF * nrm[0], c[1] + HALF * nrm[1])])
    lay = {}; raw = {}
    for L in LAYS:
        ivs = []
        for k in trees[L].query(line):
            net, kind, g, info = items[L][k]
            inter = line.intersection(g)
            if inter.is_empty: continue
            parts = getattr(inter, 'geoms', [inter])
            for p in parts:
                if p.geom_type != 'LineString': continue
                ts = [((x - c[0]) * nrm[0] + (y - c[1]) * nrm[1]) for x, y in p.coords]
                t0, t1 = min(ts), max(ts)
                if t1 - t0 < XSTEP: continue
                if net == self_net:
                    lab = 'self' if (t0 <= 1e-6 <= t1 and L == self_geom_center) else 'selfx'
                else:
                    cat = category(net, own_sense, own_pix)
                    if MODE == 'pix' and net == own_sense: cat = 'snsown'
                    lab = cat if cat in ('gnd', 'guard', 'snsown') else f'{cat}_{"L" if (t0 + t1) < 0 else "R"}'
                    if lab not in raw or abs((t0 + t1) / 2) < raw[lab][1]: raw[lab] = (net, abs((t0 + t1) / 2))
                ivs.append([t0, t1, lab])
        # merge overlapping intervals with the same label, snap to the grid (node span = true width)
        ivs.sort()
        merged = []
        for t0, t1, lab in ivs:
            if merged and merged[-1][2] == lab and t0 <= merged[-1][1] + 1e-6: merged[-1][1] = max(merged[-1][1], t1)
            else: merged.append([t0, t1, lab])
        q = []
        for t0, t1, lab in merged:
            a = round((t0 + XSTEP / 2) / XSTEP) * XSTEP; b = round((t1 - XSTEP / 2) / XSTEP) * XSTEP
            if b < a: b = a
            q.append((round(a, 3), round(b, 3), lab))
        if q: lay[L] = tuple(q)
    return lay, {k: v[0] for k, v in raw.items()}

cache = {}; nsolve = 0
VOLT = {'self': 1.0, 'selfx': 1.0}           # PIX mode: the gate side (snsown) is held at 0 V, see report
def solve(lay):
    global nsolve
    key = tuple(sorted(lay.items()))
    if key not in cache:
        nsolve += 1
        cache[key] = fd2d.solve(fd2d.xgrid(HALF, XSTEP), {L: list(v) for L, v in lay.items()}, volts=VOLT)
    return cache[key]

def samples_seg(x1, y1, x2, y2, skip):
    L = math.hypot(x2 - x1, y2 - y1)
    if L < 1e-6: return []
    u = ((x2 - x1) / L, (y2 - y1) / L); nrm = (-u[1], u[0]); out = []
    n = max(1, int(math.ceil(L / STEP)))
    for i in range(n):
        s = (i + 0.5) * L / n
        c = (x1 + u[0] * s, y1 + u[1] * s)
        if skip is not None and skip.contains(Point(c)): continue
        out.append((c, nrm, L / n))
    return out

def samples_pad(g):
    """lines across the pad in both directions (3D combination, see report)"""
    r = g.minimum_rotated_rectangle
    xy = list(r.exterior.coords)[:4]
    e1 = (xy[1][0] - xy[0][0], xy[1][1] - xy[0][1]); e2 = (xy[2][0] - xy[1][0], xy[2][1] - xy[1][1])
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    cx, cy = g.centroid.x, g.centroid.y
    out = []
    for (e, l, eo, lo) in ((e1, l1, e2, l2), (e2, l2, e1, l1)):
        u = (e[0] / l, e[1] / l); nrm = (eo[0] / lo, eo[1] / lo)
        n = max(1, int(math.ceil(l / STEP)))
        S = []
        for i in range(n):
            s = -l / 2 + (i + 0.5) * l / n
            S.append(((cx + u[0] * s, cy + u[1] * s), nrm, l / n))
        out.append(S)
    return out

def add(acc, r, raw, w):
    for lab, q in r.items():
        if lab in ('selfx',): continue
        key = lab
        if lab[:-2] in ('sns', 'pix', 'sig') and lab in raw: key = lab[:-2] + ':' + raw[lab]
        acc[key] += q * w

ER_PP, H = fd2d.ER_PP, fd2d.H_PP
def pp_area(g, own_pix):
    """parallel plate part of a pad over In1, per label, pF"""
    out = collections.Counter()
    for k in trees['I1'].query(g):
        net, kind, gi, info = items['I1'][k]
        a = g.intersection(gi).area
        if a <= 0: continue
        lab = category(net, None, own_pix) if net != own_pix else 'guard'
        if lab in ('sns', 'pix', 'sig'): lab = lab + ':' + net
        out[lab] += EPS0 * ER_PP * a * 1e-6 / (H * 1e-3) * 1e12
    return out

results = {}
t0 = time.time()
targets = sense if MODE == 'sense' else [pix_of[s] for s in sense]
if len(sys.argv) > 2: targets = targets[:int(sys.argv[2])]
if os.environ.get('ONLY'):                     # ONLY=CH6/PIX1,CH1/PIX2 extracts just these nets
    targets = [t for t in targets if any(t.endswith(o) for o in os.environ['ONLY'].split(','))]
for ti, tnet in enumerate(targets):
    own_sense = tnet if MODE == 'sense' else [s for s in sense if pix_of[s] == tnet][0]
    own_pix = pix_of[own_sense]
    acc = collections.Counter(); length = collections.Counter(); area = 0.0
    if MODE == 'sense':
        own = [(k, g, i) for n, k, g, i in items['F'] if n == tnet]
        pads = unary_union([g for k, g, i in own if k == 'pad'])
        segs = [t for t in G['tracks'] if t[0] == 'seg' and t[1] == tnet]
        for t in segs:
            _, net, L, x1, y1, x2, y2, w = t
            length[L] += math.hypot(x2 - x1, y2 - y1)
            for c, nrm, w_ in samples_seg(x1, y1, x2, y2, pads):
                lay, raw = section(c, nrm, own_sense, own_pix, tnet, L)
                add(acc, solve(lay), raw, w_)
        for k, g, i in own:
            if k != 'pad': continue
            area += g.area
            SA, SB = samples_pad(g)
            for S in (SA, SB):
                for c, nrm, w_ in S:
                    lay, raw = section(c, nrm, own_sense, own_pix, tnet, 'F')
                    add(acc, solve(lay), raw, w_)
            # subtract the area term once (it is in both directions); the In1 label carries a negative charge
            for lab, v in pp_area(g, own_pix).items():
                acc['self'] -= v
                acc[lab] += v
    else:
        # PIX node: its L1/L4 tracks, its guard zone on In1 (sampled along the sense trace it lies under), its pads
        segs = [t for t in G['tracks'] if t[0] == 'seg' and t[1] == tnet]
        padsF = unary_union([g for n, k, g, i in items['F'] if n == tnet and k == 'pad'] + [g for n, k, g, i in items['B'] if n == tnet and k == 'pad'])
        for t in segs:
            _, net, L, x1, y1, x2, y2, w = t
            length[L] += math.hypot(x2 - x1, y2 - y1)
            for c, nrm, w_ in samples_seg(x1, y1, x2, y2, padsF):
                lay, raw = section(c, nrm, own_sense, own_pix, tnet, L)
                add(acc, solve(lay), raw, w_)
        # guard zone: cross-sections along the sense trace segments (the guard follows them)
        gz = unary_union([g for n, k, g, i in items['I1'] if n == tnet and k == 'zone'])
        length['guard_area_mm2'] = gz.area
        for t in [t for t in G['tracks'] if t[0] == 'seg' and t[1] == own_sense]:
            _, net, L, x1, y1, x2, y2, w = t
            for c, nrm, w_ in samples_seg(x1, y1, x2, y2, None):
                if not gz.buffer(0.05).contains(Point(c)): continue
                lay, raw = section(c, nrm, own_sense, own_pix, tnet, 'I1')
                add(acc, solve(lay), raw, w_)
        # pads of the PIX net: parallel plate plus fringe, from both cross-section directions
        for Lay in ('F', 'B'):
            for n, k, g, i in items[Lay]:
                if n != tnet or k not in ('pad', 'via'): continue
                SA, SB = samples_pad(g)
                for S in (SA, SB):
                    for c, nrm, w_ in S:
                        lay, raw = section(c, nrm, own_sense, own_pix, tnet, Lay)
                        add(acc, solve(lay), raw, w_)
                plane = 'I1' if Lay == 'F' else 'I2'                # area term is in both directions, remove once
                for kk in trees[plane].query(g):
                    pn, pk, pg, pi = items[plane][kk]
                    if pn == tnet: continue
                    a = g.intersection(pg).area
                    if a <= 0: continue
                    v = EPS0 * ER_PP * a * 1e-6 / (H * 1e-3) * 1e12
                    lab = category(pn, own_sense, own_pix)
                    lab = 'snsown' if pn == own_sense else (lab if lab in ('gnd', 'guard') else lab + ':' + pn)
                    acc['self'] -= v; acc[lab] += v
    results[tnet] = {'C': dict(acc), 'len': dict(length), 'pad_area': area, 'own_sense': own_sense, 'own_pix': own_pix}
    if ti % 8 == 7:
        print(f'{ti + 1}/{len(targets)} nets, {nsolve} solves, {time.time() - t0:.0f} s', flush=True)
json.dump(results, open(f'{MODE}.json', 'w'), indent=1)
print('done', len(results), 'nets', nsolve, 'solves', round(time.time() - t0), 's')
