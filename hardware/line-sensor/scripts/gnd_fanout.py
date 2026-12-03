# GND fanout: every GND / C_GND SMD pad without a track gets a short straight stub to its own via.
# Usage: gnd_fanout.py board [net ...]   (default both grounds)
import pcbnew, sys, os, math
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
NETS = tuple(sys.argv[2:]) or ('GND', 'C_GND')        # optional: only these ground nets
VR, CLR = 0.225, 0.2
# obstacles: (kind, net, prm, layers) kind circle/rect/seg in mm; layers: set of layer ids or 'all'
obs = []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        lay = 'all' if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else {l for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)}
        obs.append(('rect', p.GetNetname(), (ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())), lay))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        obs.append(('circle', t.GetNetname(), (ToMM(t.GetPosition().x), ToMM(t.GetPosition().y), ToMM(t.GetWidth(pcbnew.F_Cu)) / 2), 'all'))
    else:
        obs.append(('seg', t.GetNetname(), (ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), ToMM(t.GetWidth()) / 2), {t.GetLayer()}))
rules = [z for z in b.Zones() if z.GetIsRuleArea()]
outline = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outline, True)

def dist(kind, prm, x, y):
    if kind == 'circle':
        cx, cy, r = prm; return math.hypot(x - cx, y - cy) - r
    if kind == 'rect':
        a, c, e, f = prm; dx = max(a - x, 0, x - e); dy = max(c - y, 0, y - f); return math.hypot(dx, dy)
    xa, ya, xb, yb, r = prm; vx, vy = xb - xa, yb - ya; L2 = vx * vx + vy * vy or 1e-12
    t = max(0, min(1, ((x - xa) * vx + (y - ya) * vy) / L2)); return math.hypot(x - xa - t * vx, y - ya - t * vy) - r
def seg_dist(kind, prm, x1, y1, x2, y2, n=6):
    return min(dist(kind, prm, x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(n + 1))
def via_ok(x, y, net):
    if not outline.Contains(pcbnew.VECTOR2I(MM(x), MM(y))): return False
    if outline.COutline(0).PointCount() and False: pass
    for kind, n, prm, lay in obs:
        if n == net and kind == 'circle':                # same-net via: keep the drill holes apart
            if dist(kind, prm, x, y) < VR + 0.05: return False
            continue
        if n == net and kind != 'rect': continue
        if dist(kind, prm, x, y) < VR + (CLR if n != net else -10): return False
    for z in rules:
        if z.GetDoNotAllowVias() and z.Outline().Contains(pcbnew.VECTOR2I(MM(x), MM(y))): return False
    # 0.5 mm from the board edge
    for dx, dy in ((0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7)):
        if not outline.Contains(pcbnew.VECTOR2I(MM(x + dx), MM(y + dy))): return False
    return True
def stub_ok(x1, y1, x2, y2, net, layer, w):
    for kind, n, prm, lay in obs:
        if n == net: continue
        if lay != 'all' and layer not in lay: continue
        if seg_dist(kind, prm, x1, y1, x2, y2) < w / 2 + CLR: return False
    return True

has_track = set()
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA' and t.GetNetname() in NETS:
        for p in (t.GetStart(), t.GetEnd()): has_track.add((p.x, p.y))
done = fail = 0; failed = []; served = []
def add_via(vx, vy, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(vx, vy)); v.SetWidth(MM(0.45)); v.SetDrill(MM(0.2))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(net); b.Add(v); obs.append(('circle', net.GetNetname(), (vx, vy, VR), 'all'))
def add_seg(x1, y1, x2, y2, net, layer, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(net); b.Add(t)
    obs.append(('seg', net.GetNetname(), (x1, y1, x2, y2, w / 2), {layer}))
for f in b.GetFootprints():
    eps = [q for q in f.Pads() if q.GetNetname() in NETS and q.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
           and ToMM(q.GetBoundingBox().GetWidth()) * ToMM(q.GetBoundingBox().GetHeight()) > 1.5]
    own_vias = any(q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and q.GetNetname() in NETS for q in f.Pads())
    for p in f.Pads():
        if p.GetNetname() not in NETS or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
        px, py = ToMM(p.GetPosition().x), ToMM(p.GetPosition().y)
        bb = p.GetBoundingBox(); hw, hh = ToMM(bb.GetWidth()) / 2, ToMM(bb.GetHeight()) / 2
        big_ep = p in eps and hw * hh * 4 > 4.0             # a QFN exposed pad: a pin stub ending in it does not
        if big_ep:                                          # count as served, only vias in it do
            if any(t.GetClass() == 'PCB_VIA' and p.HitTest(t.GetPosition()) for t in b.GetTracks()): continue
        elif any(p.HitTest(pcbnew.VECTOR2I(x, y)) for (x, y) in has_track): continue
        if any(abs(px - sx) < 0.05 and abs(py - sy) < 0.05 for sx, sy in served): continue      # stacked pads (USB-C)
        layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        if p in eps and own_vias: served.append((px, py)); continue     # the footprint brings its own thermal vias
        if p in eps:                                        # exposed pad: thermal vias in the pad
            n = 2 if hw * hh * 4 > 4 else 1
            for k in range(n):
                vx = px + (k - (n - 1) / 2) * min(hw, 1.0); add_via(vx, py, p.GetNet())
            served.append((px, py)); done += 1; continue
        ep = [q for q in eps if q.GetNetname() == p.GetNetname()]
        if ep:                                              # pin next to a GND exposed pad: straight inward stub
            q = ep[0]; qx, qy = ToMM(q.GetPosition().x), ToMM(q.GetPosition().y)
            qb = q.GetBoundingBox(); qw, qh = ToMM(qb.GetWidth()) / 2, ToMM(qb.GetHeight()) / 2
            if abs(px - qx) > qw:                           # pin left or right of the pad
                tx = qx + (qw - 0.1) * (1 if px > qx else -1); ty = min(max(py, qy - qh + 0.1), qy + qh - 0.1)
            else:
                ty = qy + (qh - 0.1) * (1 if py > qy else -1); tx = min(max(px, qx - qw + 0.1), qx + qw - 0.1)
            ws = min(0.2, 2 * min(hw, hh) - 0.05)
            if (abs(px - tx) < 1e-6 or abs(py - ty) < 1e-6) and stub_ok(px, py, tx, ty, p.GetNetname(), layer, ws):
                add_seg(px, py, tx, ty, p.GetNet(), layer, ws); served.append((px, py)); done += 1; continue
        layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        w = min(0.4, 2 * min(hw, hh))
        cands = []
        for d in (0.45, 0.7, 1.0, 1.4, 2.0, 2.5, 3.0):
            # prefer the pad's long axis outward, then the diagonals (45 degree stub)
            order = [(1, 0), (-1, 0), (0, 1), (0, -1)] if hw >= hh else [(0, 1), (0, -1), (1, 0), (-1, 0)]
            order += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
            for ux, uy in order:
                if ux and uy: cands.append((px + ux * (hw + d * 0.7071), py + uy * (hw + d * 0.7071)))
                else: cands.append((px + ux * (hw + d), py + uy * (hh + d)))
        for vx, vy in cands:
            if abs(abs(vx - px) - abs(vy - py)) > 1e-6 and abs(vx - px) > 1e-6 and abs(vy - py) > 1e-6: continue   # 0/45/90 only
            if via_ok(vx, vy, p.GetNetname()) and stub_ok(px, py, vx, vy, p.GetNetname(), layer, w):
                v = pcbnew.PCB_VIA(b); v.SetPosition(V(vx, vy)); v.SetWidth(MM(0.45)); v.SetDrill(MM(0.2))
                v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(p.GetNet()); b.Add(v)
                t = pcbnew.PCB_TRACK(b); t.SetStart(V(px, py)); t.SetEnd(V(vx, vy)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(p.GetNet()); b.Add(t)
                obs.append(('circle', p.GetNetname(), (vx, vy, VR), 'all'))
                obs.append(('seg', p.GetNetname(), (px, py, vx, vy, w / 2), {layer}))
                served.append((px, py)); done += 1; break
        else:
            fail += 1; failed.append(f'{f.GetReference()}.{p.GetNumber()}')
print(f'GND fanout: {done} pads, {fail} without a free spot: {failed[:20]}', flush=True)
pcbnew.SaveBoard(OUT, b)
os._exit(0)
