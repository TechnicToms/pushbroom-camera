# Mux band: PIX fanout of the 8 MUX36S16 (two staggered via columns per side), address bus A0..A3 on In2
# with a tap via under every mux address pin, GND pins to the exposed pad.
import pcbnew, sys, os, math
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
FP = {f.GetReference(): f for f in b.GetFootprints()}
XEND = X0 + 127 * 1.27

def octi(a, c):
    (x1, y1), (x2, y2) = a, c
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6: return [a, c]
    d = min(abs(dx), abs(dy)); sx = 1 if dx > 0 else -1; sy = 1 if dy > 0 else -1
    return [a, (x2 - sx * d, y2 - sy * d), c]
def chamfer(pts, cmax=0.35):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        (ax, ay), (vx, vy), (bx, by) = out[-1], pts[i], pts[i + 1]
        l1 = math.hypot(vx - ax, vy - ay); l2 = math.hypot(bx - vx, by - vy)
        if l1 < 1e-6 or l2 < 1e-6: continue
        d1 = ((vx - ax) / l1, (vy - ay) / l1); d2 = ((bx - vx) / l2, (by - vy) / l2)
        if abs(d1[0] * d2[0] + d1[1] * d2[1]) < 1e-3:
            c = min(cmax, l1 / 2, l2 / 2)
            out += [(vx - d1[0] * c, vy - d1[1] * c), (vx + d2[0] * c, vy + d2[1] * c)]
        else: out.append((vx, vy))
    out.append(pts[-1]); return out
def track(pts, net, w, layer=pcbnew.F_Cu):
    o = [pts[0]]
    for a, c in zip(pts, pts[1:]): o += octi(a, c)[1:]
    for (x1, y1), (x2, y2) in zip(chamfer(o), chamfer(o)[1:]):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w))
        t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t)
def via(x, y, net, d=0.45, drill=0.2):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(b.FindNet(net)); b.Add(v); return (x, y)
def pad(ref, num):
    for p in FP[ref].Pads():
        if p.GetNumber() == num: return p
def padxy(ref, num):
    p = pad(ref, num).GetPosition(); return ToMM(p.x), ToMM(p.y)

BUS = {'15': YA - 18.9, '14': YA - 18.4, '11': YA - 17.9, '10': YA - 17.4}   # A0, A1, A2, A3 on In2
bus_net = {}; bus_x = {}
mux_x = []
for c in range(1, 9):
    U = f'U{c}05'
    mx, my = ToMM(FP[U].GetPosition().x), ToMM(FP[U].GetPosition().y); mux_x.append(mx)
    # PIX fan-out: horizontal from the pin, then 45 degrees down and outward; every pin further out bends
    # 0.25 mm further out, so the 8 vias of a side end up in one row 0.75 mm apart below the mux side,
    # in the crossing-free order of the pixels
    for n in list(range(1, 9)) + list(range(17, 25)):
        px, py = padxy(U, n if False else str(n)); side = -1 if n <= 8 else 1
        k_out = (8 - n) if n <= 8 else (n - 17)          # 0 = innermost (bottom) pin, 7 = top pin
        xk = mx + side * (3.1 + 0.25 * k_out)
        t_k = 0.5 + 0.5 * k_out
        vx, vy = xk + side * t_k, py + t_k
        net = pad(U, str(n)).GetNetname()
        track([(px, py), (xk, py), (vx, vy)], net, 0.15); via(vx, vy, net)
    # address pins: straight south to a via on their In2 bus line
    for n, y in BUS.items():
        px, py = padxy(U, n); net = pad(U, n).GetNetname(); bus_net[n] = net
        track([(px, py), (px, y)], net, 0.15); via(px, y, net); bus_x.setdefault(n, []).append(px)
    # VDD (31) over the top pin row west to the 100 nF (NC pin 32 is the only pin it passes)
    vx, vy = padxy(U, '31'); cx_, cy_ = padxy(f'C{c}05', '1')
    track([(vx, vy), (vx, my - 3.3), (cx_ + 0.5, my - 3.3), (cx_, cy_)], '10V5_SW', 0.2)
    # EN (16): straight down past the A0 tap, along the bottom of the right fan row, up into the corridor to the
    # next channel and a via there (the In2 address bus leaves no room for a via below the mux)
    ex_, ey_ = padxy(U, '16')
    track([(ex_, ey_), (ex_, my + 3.0), (mx + 9.1, my + 3.0), (mx + 9.6, my + 2.5), (mx + 9.6, my + 0.5)], '5V_A', 0.2)
    via(mx + 9.6, my + 0.5, '5V_A')
    # GND (9) and VSS (25) to the exposed pad, exposed pad via
    ex, ey = padxy(U, '33'); via(ex, ey, 'GND', 0.6, 0.3)
    for n in ('9', '25'):          # corner pins: straight inward, then 45 degrees onto the exposed pad corner
        px, py = padxy(U, n); sx = 1 if px > ex else -1; sy = 1 if py > ey else -1
        track([(px, py), (px, ey + sy * 1.77), (ex + sx * 1.69, ey + sy * 1.71)], 'GND', 0.15)
# In2 bus lines from the first to the last mux tap (the ribbon resistors join at a tap, routed later)
for n, y in BUS.items():
    track([(min(bus_x[n]), y), (max(bus_x[n]), y)], bus_net[n], 0.2, pcbnew.In2_Cu)
pcbnew.SaveBoard(OUT, b)
print('mux fanout and address bus done', flush=True)
os._exit(0)
