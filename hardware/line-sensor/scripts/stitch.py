# GND stitching vias along the board edges (both boards), skipping positions near any other copper.
import pcbnew, sys, os, math
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]; PITCH = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
WHICH = sys.argv[3] if len(sys.argv) > 3 else 'both'      # focal, controller or both
b = pcbnew.LoadBoard(OUT)
obst = []      # (x1, y1, x2, y2) bounding boxes in mm of all copper items and holes
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox(); obst.append((ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
    if f.GetReference().startswith(('H', 'U1301')):
        bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox(); obst.append((ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
for t in b.GetTracks():
    bb = t.GetBoundingBox(); obst.append((ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
for z in b.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox(); obst.append((ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
def free(x, y, r=0.225 + 0.4):
    return all(x + r < a or x - r > c or y + r < bb or y - r > d for a, bb, c, d in obst)
def ring(x1, y1, x2, y2, net, inset=1.0):
    pts = []
    for (ax, ay), (bx, by) in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
        L = math.hypot(bx - ax, by - ay); n = max(1, int(L / PITCH))
        for k in range(n):
            pts.append((ax + (bx - ax) * k / n, ay + (by - ay) * k / n))
    placed = 0
    for x, y in pts:
        # move inside by the inset
        x = min(max(x, x1 + inset), x2 - inset); y = min(max(y, y1 + inset), y2 - inset)
        if free(x, y):
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(0.45)); v.SetDrill(MM(0.2))
            v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(b.FindNet(net)); b.Add(v)
            obst.append((x - 0.225, y - 0.225, x + 0.225, y + 0.225)); placed += 1
    return placed
n1 = ring(FX, FY, FX + FW, FY + FH, 'GND') if WHICH in ('focal', 'both') else 0
n2 = ring(CX, CY, CX + CW, CY + CHt, 'C_GND') if WHICH in ('controller', 'both') else 0
print('stitching vias', n1, n2, flush=True)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
os._exit(0)
