# Silkscreen easter eggs, mostly on the empty back side. Usage: easter.py board.kicad_pcb
# Idempotent: everything this script draws sits in one PCB_GROUP named "easter eggs", which is removed and drawn again.
# Each motif is drawn as seen from its own side (the back side ones mirrored in board coordinates, so they read
# correctly when the board is turned over) and placed at the free spot nearest to its anchor. Free means at least
# 0.3 mm from any pad or hole, 0.1 mm from via copper (vias are tented, but ink over them prints badly),
# 0.25 mm from other silkscreen, off the part courtyards of that side, 1 mm inside the board edge, outside the
# mouse-bite band, the M3 screw heads, the ESP32 module with its antenna and the pixel array. Fab limits are kept
# (lines 0.15 mm or wider, text 0.8 mm or higher with 0.15 mm stroke). A motif without a free spot is left out and listed.
import pcbnew, sys, os, math
from pcbnew import FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import *
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
GROUP = 'easter eggs'
W = 0.15                                   # silkscreen line width
PAD_CLR, VIA_CLR, SILK_CLR, CRT_CLR, EDGE, MOTIF_CLR = 0.3, 0.1, 0.25, 0.2, 1.0, 0.8

# remove the previous run (collect first, then delete)
old = [g for g in b.Groups() if g.GetName() == GROUP]
for g in old:
    items = list(g.GetItems())
    for it in items:
        g.RemoveItem(it)
        b.Remove(it)
    b.Remove(g)

# ---------------------------------------------------------------- obstacles per side, axis-aligned rectangles
FRONT, BACK = 'F', 'B'
LAY = {FRONT: (pcbnew.F_SilkS, pcbnew.F_Cu, pcbnew.F_CrtYd), BACK: (pcbnew.B_SilkS, pcbnew.B_Cu, pcbnew.B_CrtYd)}
CELL = 2.0
obs = {FRONT: {}, BACK: {}}
def add(side, r):
    for i in range(int(r[0] // CELL), int(r[2] // CELL) + 1):
        for j in range(int(r[1] // CELL), int(r[3] // CELL) + 1):
            obs[side].setdefault((i, j), []).append(r)
def near(side, r):
    out = {}
    for i in range(int(r[0] // CELL), int(r[2] // CELL) + 1):
        for j in range(int(r[1] // CELL), int(r[3] // CELL) + 1):
            for o in obs[side].get((i, j), ()):
                if o[0] < r[2] and r[0] < o[2] and o[1] < r[3] and r[1] < o[3]: out[id(o)] = o
    return list(out.values())
def rect(bb, g=0.0):
    return (ToMM(bb.GetLeft()) - g, ToMM(bb.GetTop()) - g, ToMM(bb.GetRight()) + g, ToMM(bb.GetBottom()) + g)
def both(r):
    add(FRONT, r); add(BACK, r)

FB, CT = FY + FH, CY
both((FX - 1, FB - 1.5, FX + FW + 1, CT + 1.5))                       # mouse-bite band between the boards
diodes = [f for f in b.GetFootprints() if f.GetReference().startswith('D') and ('/CH' in f.GetSheetname() or f.GetSheetname().startswith('CH'))
          and FY < ToMM(f.GetPosition().y) < FY + FH]
xs = [ToMM(f.GetPosition().x) for f in diodes]
if xs: both((min(xs) - 2.0, YA - 17.5, max(xs) + 2.0, YB + 17.5))      # pixel array, same zone as silk.py
for f in b.GetFootprints():
    ref = f.GetReference()
    if ref.startswith('H') and ref[1:].isdigit():
        x, y = ToMM(f.GetPosition().x), ToMM(f.GetPosition().y)
        both((x - 3.8, y - 3.8, x + 3.8, y + 3.8))                     # M3 screw head and washer
    if ref == 'U1301':                                                 # ESP32 module and its antenna overhang
        both(rect(f.GetCourtyard(pcbnew.F_CrtYd).BBox(), 1.0))
    for side, (silk, cu, crt) in LAY.items():
        for p in f.Pads():
            if p.IsOnLayer(cu) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                add(side, rect(p.GetBoundingBox(), PAD_CLR))
        for g in f.GraphicalItems():
            if g.GetLayer() == silk and (g.GetClass() != 'PCB_FIELD' or g.IsVisible()):
                add(side, rect(g.GetBoundingBox(), SILK_CLR))
        for fld in (f.Reference(), f.Value()):
            if fld.IsVisible() and fld.GetLayer() == silk: add(side, rect(fld.GetBoundingBox(), SILK_CLR))
        if f.IsFlipped() == (side == BACK):
            try:
                c = rect(f.GetCourtyard(crt).BBox(), CRT_CLR)
                if c[2] - c[0] > 0.5: add(side, c)
            except Exception: pass
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA': both(rect(t.GetBoundingBox(), VIA_CLR))
for d in b.GetDrawings():
    for side, (silk, _, _) in LAY.items():
        if d.GetLayer() == silk: add(side, rect(d.GetBoundingBox(), SILK_CLR))
for z in b.Zones():                                                    # any rule area (antenna keep-out)
    if z.GetIsRuleArea(): both(rect(z.GetBoundingBox(), 0.5))

def seg_hits_rect(x1, y1, x2, y2, hw, r):
    # Liang-Barsky clip of the segment against the rectangle grown by the half line width
    xmin, ymin, xmax, ymax = r[0] - hw, r[1] - hw, r[2] + hw, r[3] + hw
    t0, t1, dx, dy = 0.0, 1.0, x2 - x1, y2 - y1
    for p, q in ((-dx, x1 - xmin), (dx, xmax - x1), (-dy, y1 - ymin), (dy, ymax - y1)):
        if p == 0:
            if q < 0: return False
        else:
            t = q / p
            if p < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
            if t0 > t1: return False
    return True

# ---------------------------------------------------------------- motif drawing
class Motif:
    """Drawn in viewer coordinates (u right, v down, mm) as seen from its side, mapped to board coordinates."""
    def __init__(self, name, side, anchor, region):
        self.name, self.side, self.anchor = name, side, anchor
        self.region = region if isinstance(region, list) else [region]      # tried in this order
        self.layer = LAY[side][0]
        self.items, self.prims = [], []          # prims: ('s', x1, y1, x2, y2, hw) or ('r', x1, y1, x2, y2)
    def P(self, u, v):
        x0, y0 = self.anchor
        return (x0 - u if self.side == BACK else x0 + u, y0 + v)
    def _shape(self, kind):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(kind); s.SetLayer(self.layer); s.SetWidth(MM(W)); self.items.append(s); return s
    def line(self, u1, v1, u2, v2, w=W):
        s = self._shape(pcbnew.SHAPE_T_SEGMENT); s.SetWidth(MM(w))
        (x1, y1), (x2, y2) = self.P(u1, v1), self.P(u2, v2)
        s.SetStart(pcbnew.VECTOR2I_MM(x1, y1)); s.SetEnd(pcbnew.VECTOR2I_MM(x2, y2))
        self.prims.append(('s', x1, y1, x2, y2, w / 2))
    def polyline(self, pts, w=W):
        for a, c in zip(pts, pts[1:]): self.line(*a, *c, w=w)
    def poly(self, pts, filled=True):
        s = self._shape(pcbnew.SHAPE_T_POLY)
        bp = [self.P(u, v) for u, v in pts]
        s.SetPolyPoints([pcbnew.VECTOR2I_MM(x, y) for x, y in bp]); s.SetFilled(filled)
        for a, c in zip(bp, bp[1:] + bp[:1]): self.prims.append(('s', *a, *c, W / 2))
        if filled: self.prims.append(('r', min(p[0] for p in bp), min(p[1] for p in bp), max(p[0] for p in bp), max(p[1] for p in bp)))
    def box(self, u1, v1, u2, v2, filled=False):
        # a square pixel of the given outer size: the outline runs W/2 inside so the ink ends at the given edge
        h = W / 2
        self.poly([(u1 + h, v1 + h), (u2 - h, v1 + h), (u2 - h, v2 - h), (u1 + h, v2 - h)], filled)
    def circle(self, u, v, r, filled=False):
        s = self._shape(pcbnew.SHAPE_T_CIRCLE)
        x, y = self.P(u, v)
        s.SetCenter(pcbnew.VECTOR2I_MM(x, y)); s.SetEnd(pcbnew.VECTOR2I_MM(x + r, y)); s.SetFilled(filled)
        n = 24
        pts = [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for a, c in zip(pts, pts[1:] + pts[:1]): self.prims.append(('s', *a, *c, W / 2))
        if filled: self.prims.append(('r', x - r, y - r, x + r, y + r))
    def text(self, s, u, v, h, align='c'):
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(self.layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h))); t.SetTextThickness(MM(W))
        t.SetMirrored(self.side == BACK); t.SetKeepUpright(False)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(pcbnew.VECTOR2I_MM(*self.P(u, v)))
        w = ToMM(t.GetBoundingBox().GetWidth())
        if align != 'c':                                       # left or right aligned as seen from the viewer
            uc = u + w / 2 if align == 'l' else u - w / 2
            t.SetPosition(pcbnew.VECTOR2I_MM(*self.P(uc, v)))
        self.items.append(t); self.prims.append(('r', *rect(t.GetBoundingBox())))
    def bbox(self):
        xs, ys = [], []
        for p in self.prims:
            g = p[5] if p[0] == 's' else 0.0
            xs += [min(p[1], p[3]) - g, max(p[1], p[3]) + g]; ys += [min(p[2], p[4]) - g, max(p[2], p[4]) + g]
        return (min(xs), min(ys), max(xs), max(ys))
    def fits(self, dx, dy):
        bb = self.bbox(); bb = (bb[0] + dx, bb[1] + dy, bb[2] + dx, bb[3] + dy)
        if not any(x1 + EDGE <= bb[0] and bb[2] <= x2 - EDGE and y1 + EDGE <= bb[1] and bb[3] <= y2 - EDGE
                   for x1, y1, x2, y2 in ((FX, FY, FX + FW, FY + FH), (CX, CY, CX + CW, CY + CHt))): return False
        cand = near(self.side, bb)
        if not cand: return True
        for p in self.prims:
            if p[0] == 's':
                _, x1, y1, x2, y2, hw = p
                pb = (min(x1, x2) + dx - hw, min(y1, y2) + dy - hw, max(x1, x2) + dx + hw, max(y1, y2) + dy + hw)
                for o in cand:
                    if o[0] < pb[2] and pb[0] < o[2] and o[1] < pb[3] and pb[1] < o[3] and seg_hits_rect(x1 + dx, y1 + dy, x2 + dx, y2 + dy, hw, o): return False
            else:
                pb = (p[1] + dx, p[2] + dy, p[3] + dx, p[4] + dy)
                for o in cand:
                    if o[0] < pb[2] and pb[0] < o[2] and o[1] < pb[3] and pb[1] < o[3]: return False
        return True
    def place(self, step=0.25):
        return any(self._place(rg, step) for rg in self.region)
    def _place(self, rg, step):
        bb = self.bbox()
        nx0, nx1 = math.ceil((rg[0] - bb[0]) / step), math.floor((rg[2] - bb[2]) / step)
        ny0, ny1 = math.ceil((rg[1] - bb[1]) / step), math.floor((rg[3] - bb[3]) / step)
        offs = sorted(((i * step, j * step) for i in range(nx0, nx1 + 1) for j in range(ny0, ny1 + 1)), key=lambda o: math.hypot(*o))
        for dx, dy in offs:
            if self.fits(dx, dy):
                for it in self.items: it.Move(pcbnew.VECTOR2I_MM(dx, dy))
                self.prims = [(p[0], p[1] + dx, p[2] + dy, p[3] + dx, p[4] + dy) + tuple(p[5:]) for p in self.prims]
                add(self.side, tuple(c + g for c, g in zip(self.bbox(), (-MOTIF_CLR, -MOTIF_CLR, MOTIF_CLR, MOTIF_CLR))))
                return True
        return False

def arrow(m, u1, v1, u2, v2, head=0.5, hw=0.2):
    """Line with a filled head whose tip is at (u2, v2)."""
    L = math.hypot(u2 - u1, v2 - v1); du, dv = (u2 - u1) / L, (v2 - v1) / L
    bu, bv = u2 - head * du, v2 - head * dv
    m.line(u1, v1, bu, bv)
    m.poly([(u2, v2), (bu - hw * dv, bv + hw * du), (bu + hw * dv, bv - hw * du)])

def ground(m, u, v):
    m.line(u - 0.6, v, u + 0.6, v); m.line(u - 0.35, v + 0.35, u + 0.35, v + 0.35); m.line(u - 0.1, v + 0.7, u + 0.1, v + 0.7)

motifs = []
NORTH_F = (FX, FY, FX + FW, YA - 17.5)                 # focal plane board north of the pixel array
CTRL = (CX, CY, CX + CW, CY + CHt)

# 1. the pushbroom: a broom sweeping a row of pixels (1.27 mm pitch like the real line), one pixel tumbling away
m = Motif('pushbroom', BACK, (203.0, 51.0), NORTH_F)
for i in range(6):
    u = -8.0 + 1.27 * i
    m.box(u - 0.45, 0.05, u + 0.45, 0.95, filled=i < 3)
c, a = (-0.35, 0.05), 0.6                                           # the tumbling pixel, turned 30 degrees
m.poly([(c[0] + a * math.cos(math.radians(30 + 90 * k)), c[1] + a * math.sin(math.radians(30 + 90 * k))) for k in range(4)], filled=False)
m.box(0.6, -0.25, 3.4, 0.35, filled=True)                           # broom head
for k in range(7): m.line(0.8 + 0.4 * k, 0.35, 0.8 + 0.4 * k + 0.12 * (k - 3) / 3, 1.0)   # bristles, slightly splayed
m.line(2.0, -0.25, 6.0, -4.25, w=0.25)                              # handle at 45 degrees
for v, u1, u2 in ((0.0, 4.4, 5.4), (0.45, 4.0, 5.6), (0.9, 4.4, 5.4)): m.line(u1, v, u2, v)      # speed lines
m.line(-8.7, 1.35, 6.0, 1.35)                                       # the line
m.text('128 px, one line at a time', -1.3, 2.75, 1.0)
motifs.append(m)

# 2. the Moon with a few real craters in orthographic view (north up, east right) and the Apollo 11 landing site
m = Motif('moon', BACK, (62.0, 118.0), [CTRL])
R = 3.4
m.circle(0, 0, R)
def lunar(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return R * math.cos(la) * math.sin(lo), -R * math.sin(la)
for name, lat, lon, r in (('Tycho', -43.3, -11.2, 0.45), ('Copernicus', 9.6, -20.1, 0.4), ('Plato', 51.6, -9.4, 0.35),
                          ('Kepler', 8.1, -38.0, 0.3), ('Aristarchus', 23.7, -47.4, 0.3), ('Albategnius', -11.2, 4.1, 0.4),
                          ('Posidonius', 31.8, 29.9, 0.35)):
    m.circle(*lunar(lat, lon), r)
u, v = lunar(0.674, 23.473)                                         # Tranquility Base, marked with a cross
m.line(u - 0.45, v, u + 0.45, v); m.line(u, v - 0.45, u, v + 0.45)
m.text('Tranquility Base', R + 1.0, -0.75, 0.8, 'l')
m.text('0.674 N 23.473 E', R + 1.0, 0.85, 0.8, 'l')
motifs.append(m)

# 3. the 3T pixel itself (reset switch, photodiode, JFET follower with its load) and how it integrates
m = Motif('3T pixel', BACK, (100.0, 50.0), NORTH_F)
m.circle(0.3, 1.0, 0.25)                                            # VRST terminal
m.line(0.55, 1.0, 1.3, 1.0); m.line(1.3, 1.0, 2.45, 0.3)            # reset switch, open
m.line(2.55, 1.0, 3.5, 1.0); m.line(3.5, 1.0, 3.5, 4.4)             # sense node
m.circle(3.5, 2.4, 0.2, filled=True)
m.line(3.0, 4.4, 4.0, 4.4); m.poly([(3.0, 5.2), (4.0, 5.2), (3.5, 4.45)], filled=False)        # photodiode, cathode up
m.line(3.5, 5.2, 3.5, 5.8); ground(m, 3.5, 5.8)
arrow(m, 1.7, 3.4, 2.8, 4.5); arrow(m, 1.15, 3.95, 2.25, 5.05)     # light
m.line(3.6, 2.4, 5.25, 2.4); m.poly([(5.15, 2.4), (4.7, 2.2), (4.7, 2.6)])                    # gate with n-channel arrow
m.line(5.25, 1.5, 5.25, 3.3, w=0.2)                                 # JFET channel
m.line(5.25, 1.8, 6.3, 1.8); m.line(6.3, 1.8, 6.3, 0.4); m.line(5.8, 0.4, 6.8, 0.4)            # drain to 5V_PIX
m.line(5.25, 3.0, 6.3, 3.0); m.line(6.3, 3.0, 6.3, 4.0)             # source
m.circle(6.3, 3.6, 0.2, filled=True); m.line(6.4, 3.6, 7.6, 3.6); m.circle(7.85, 3.6, 0.25)   # output
m.box(5.95, 4.0, 6.65, 5.4); m.line(6.3, 5.4, 6.3, 5.8); ground(m, 6.3, 5.8)                  # 220k load
m.text('dV = I t / C', 4.0, 8.0, 1.0)
motifs.append(m)

# 4. the bring-up checklist on the controller, boxes left empty for a marker pen
m = Motif('checklist', BACK, (95.0, 118.0), CTRL)
m.box(0, 0, 1.5, 1.5); m.text('smoke test passed', 2.2, 0.75, 1.0, 'l')
m.box(0, 2.4, 1.5, 3.9); m.text('first light', 2.2, 3.15, 1.0, 'l')
motifs.append(m)

# 5. a crescent Moon in 9 x 9 pixels, the first picture of the line camera
m = Motif('pixel moon', BACK, (60.0, 50.0), [NORTH_F, CTRL])
ART = ('..####...',
       '....####.',
       '.....###.',
       '......###',
       '......###',
       '......###',
       '.....###.',
       '....####.',
       '..####...')
P_ = 0.85
for j, row in enumerate(ART):
    for i, ch in enumerate(row):
        if ch == '#': m.box(i * P_, j * P_, i * P_ + 0.6, j * P_ + 0.6, filled=True)
motifs.append(m)

# 6. front: a small crescent with two stars in the free strip north of the line
m = Motif('crescent', FRONT, (124.0, 44.0), NORTH_F)
Ro, (ic, ir) = 1.5, ((0.65, -0.35), 1.3)
def arc_part(c, r, keep, n=72):
    """Points of a circle for which keep() holds, in circle order, starting just after the excluded part."""
    pts = [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    k0 = next(k for k in range(n) if not keep(pts[k]) and keep(pts[(k + 1) % n]))
    return [p for p in (pts[(k0 + 1 + k) % n] for k in range(n)) if keep(p)]
arc_o = arc_part((0, 0), Ro, lambda p: math.hypot(p[0] - ic[0], p[1] - ic[1]) > ir)
arc_i = arc_part(ic, ir, lambda p: math.hypot(*p) < Ro)
if math.dist(arc_i[0], arc_o[-1]) > math.dist(arc_i[-1], arc_o[-1]): arc_i.reverse()
m.poly(arc_o + arc_i, filled=True)
def star(m, u, v, r):
    m.poly([(u + (r if k % 2 == 0 else r * 0.3) * math.cos(math.pi / 4 * k), v + (r if k % 2 == 0 else r * 0.3) * math.sin(math.pi / 4 * k)) for k in range(8)])
star(m, 2.4, -1.0, 0.55); star(m, 3.3, 0.6, 0.4)
motifs.append(m)

# 7. the designer, on the back of each board (they snap apart), placed last so the motifs above keep their spots
for name, anchor, region in (('designer focal', (131.0, 50.0), NORTH_F), ('designer controller', (95.0, 142.0), CTRL)):
    m = Motif(name, BACK, anchor, region)
    m.text('Designed by Tom Sander', 0.0, 0.0, 1.2)
    motifs.append(m)

# ---------------------------------------------------------------- place and add
grp = pcbnew.PCB_GROUP(b); grp.SetName(GROUP); b.Add(grp)
placed, skipped = [], []
for m in motifs:
    if not m.place():
        skipped.append(m.name); continue
    for it in m.items:
        b.Add(it); grp.AddItem(it)
    bb = m.bbox()
    placed.append(f'{m.name} ({m.side}, {bb[0]:.1f} {bb[1]:.1f} to {bb[2]:.1f} {bb[3]:.1f})')
pcbnew.SaveBoard(OUT, b)
print('easter eggs: ' + ', '.join(placed) + (f', no room for {skipped}' if skipped else ''), flush=True)
os._exit(0)
