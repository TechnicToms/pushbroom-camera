# VRST / RST buses on In2 along both rows of switches, joined at the right end in nested U shapes,
# and the VDD_SW pour on In2 (north strip, west link, south strip).
import pcbnew, sys, os
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
FP = {f.GetReference(): f for f in b.GetFootprints()}
PITCH, CH_W, GROUP_SPAN = 2.54, 20.32, 3 * 2.54
L2 = pcbnew.In2_Cu
VRST, RST = '/Focal plane board/VRST', '/Focal plane board/RST'

def octi(a, c):
    (x1, y1), (x2, y2) = a, c
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6: return [a, c]
    d = min(abs(dx), abs(dy)); sx = 1 if dx > 0 else -1; sy = 1 if dy > 0 else -1
    return [a, (x2 - sx * d, y2 - sy * d), c]
def chamfer(pts, cmax=0.5):
    import math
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
def track(pts, net, w, layer):
    o = [pts[0]]
    for a, c in zip(pts, pts[1:]): o += octi(a, c)[1:]
    pts = chamfer(o)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w))
        t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t)

XEND = X0 + 127 * 1.27                          # last pixel column
# bus heights from the diode row (template v): VRST at 11.48 and 13.48, RST at 12.48
LINES = [(11.48, VRST, 0), (12.48, RST, 1), (13.48, VRST, 2)]   # nesting index for the end connector
W = 0.2
for v, net, nest in LINES:
    rows = {}
    for row in ('A', 'B'):
        y = YA - v if row == 'A' else YB + v
        # switch centres of this row, west to east
        cx = sorted(ToMM(FP[f'U{c}0{u}'].GetPosition().x) for c in range(1, 9) for u in ((1, 2) if row == 'A' else (3, 4)))
        x_start = cx[0] - 2.255
        x_end = XEND + 2.8 + 0.6 * nest
        pts = [(x_start, y)]
        if net == RST:                              # 45 degree jog around the exposed-pad via of every switch
            dj = 0.52 if row == 'A' else -0.52      # outward, away from the diode row
            for x in cx:
                pts += [(x - 1.25, y), (x - 0.73, y - dj), (x + 0.73, y - dj), (x + 1.25, y)]
        pts.append((x_end, y))
        rows[row] = pts
    # one polyline per bus: row A west to east, down the U east of the 5V_PIX plane, row B east to west,
    # so the corners of the U get their 45 degree chamfers like every other bend
    track(rows['A'] + rows['B'][::-1], net, W, L2)

# VDD_SW pour on In2: north strip, south strip, link around the west end of the 5V_PIX plane
def zone_poly(net, layer, pts, prio, name):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetZoneName(name); b.Add(z)
xw = X0 - 4.4; xe = XEND + 2.2                 # west link 2 mm wide (x0 - 4.4 .. x0 - 2.4)
yn1, yn2 = YA - 17.05, YA - 14.8               # north strip (v 14.8..17.05): between the load GND vias and the address bus,
ys1, ys2 = YB + 14.8, YB + 17.05               # wide enough to flow around the capacitor GND vias at v 16.4
zone_poly('VDD_SW', L2, [(xw, yn1), (xe, yn1), (xe, yn2), (xw + 2.0, yn2), (xw + 2.0, ys1), (xe, ys1), (xe, ys2), (xw, ys2)], 3, 'VDD_SW switches')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print('buses and VDD_SW pour done', flush=True)
os._exit(0)
