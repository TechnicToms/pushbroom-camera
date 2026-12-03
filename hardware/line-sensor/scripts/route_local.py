# Fixed local connections inside the regulator blocks.
# TPS7A49: EN (5) is tied to IN (8). Both sit in the same pin column with NR/SS (6) and DNC (7) between them,
# so the strap runs on B.Cu: a via outside pin 5, a via outside pin 8, joined on B.Cu. NR/SS can then leave on
# F.Cu between the two vias (0.65 mm and 1.3 mm from them).
import pcbnew, sys, os
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
OUT = sys.argv[1]
ONLY_CTRL = len(sys.argv) > 2 and sys.argv[2] == 'controller'      # only the controller regulators
sys.path.insert(0, os.path.dirname(__file__))
from geom import CY
b = pcbnew.LoadBoard(OUT)
def track(pts, net, w, layer):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(net); b.Add(t)
def via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(0.45)); v.SetDrill(MM(0.2))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(net); b.Add(v)
n = 0
for f in b.GetFootprints():
    if f.GetValue() != 'TPS7A49': continue
    if ONLY_CTRL and ToMM(f.GetPosition().y) < CY: continue
    P = {p.GetNumber(): p for p in f.Pads()}
    p5, p8 = P['5'], P['8']
    x5, y5 = ToMM(p5.GetPosition().x), ToMM(p5.GetPosition().y); x8, y8 = ToMM(p8.GetPosition().x), ToMM(p8.GetPosition().y)
    side = 1 if x5 > ToMM(f.GetPosition().x) else -1
    half = ToMM(max(p5.GetSize().x, p5.GetSize().y)) / 2
    vx = x5 + side * (half + 0.45)                       # pad end + via radius + 0.225 clearance
    track([(x5, y5), (vx, y5)], p5.GetNet(), 0.25, pcbnew.F_Cu); via(vx, y5, p5.GetNet())
    track([(x8, y8), (vx, y8)], p8.GetNet(), 0.25, pcbnew.F_Cu); via(vx, y8, p8.GetNet())
    track([(vx, y5), (vx, y8)], p5.GetNet(), 0.25, pcbnew.B_Cu)
    n += 1
pcbnew.SaveBoard(OUT, b)
print(f'EN-IN straps on B.Cu for {n} TPS7A49', flush=True)
os._exit(0)
