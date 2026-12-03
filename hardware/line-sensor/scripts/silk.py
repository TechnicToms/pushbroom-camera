# Silkscreen references: 0.8 mm text (0.15 mm line), each placed in the nearest free spot around its part.
# Free means not on a pad, not over a part body (fab outline) or other silkscreen, at least 0.3 mm inside the board
# edge and outside the pixel array (no white ink near the photodiodes). Horizontal text first, vertical if needed.
# Mounting holes get no reference. A reference without any free spot is hidden and listed; it stays on the fab layer.
import pcbnew, sys, os, math
from pcbnew import FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import *
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
H, TH, PAD_CLR, SILK_CLR, EDGE = 0.8, 0.15, 0.1, 0.1, 0.3

boards = [(FX, FY, FX + FW, FY + FH), (CX, CY, CX + CW, CY + CHt)]
# pixel array: the photodiode rows plus the 16.4 mm deep cells on either side, across the whole line
diodes = [f for f in b.GetFootprints() if f.GetReference().startswith('D') and not f.Reference().IsVisible()
          and FY < ToMM(f.GetPosition().y) < FY + FH]
xs = [ToMM(f.GetPosition().x) for f in diodes]
EXCL = (min(xs) - 2.0, YA - 17.5, max(xs) + 2.0, YB + 17.5) if xs else None

def rect(bb, g=0.0):
    return (ToMM(bb.GetLeft()) - g, ToMM(bb.GetTop()) - g, ToMM(bb.GetRight()) + g, ToMM(bb.GetBottom()) + g)

# obstacles per side, in a coarse spatial hash
CELL = 2.0
obs = {pcbnew.F_SilkS: {}, pcbnew.B_SilkS: {}}
def add(side, r):
    for i in range(int(r[0] // CELL), int(r[2] // CELL) + 1):
        for j in range(int(r[1] // CELL), int(r[3] // CELL) + 1):
            obs[side].setdefault((i, j), []).append(r)
def hits(side, r):
    seen = set()
    for i in range(int(r[0] // CELL), int(r[2] // CELL) + 1):
        for j in range(int(r[1] // CELL), int(r[3] // CELL) + 1):
            for o in obs[side].get((i, j), ()):
                if id(o) in seen: continue
                seen.add(id(o))
                if o[0] < r[2] and r[0] < o[2] and o[1] < r[3] and r[1] < o[3]: return True
    return False

SIDES = ((pcbnew.F_SilkS, pcbnew.F_Cu, pcbnew.F_Fab), (pcbnew.B_SilkS, pcbnew.B_Cu, pcbnew.B_Fab))
for f in b.GetFootprints():
    for silk, cu, fab in SIDES:
        for p in f.Pads():
            if p.IsOnLayer(cu) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                add(silk, rect(p.GetBoundingBox(), PAD_CLR))
        body = [g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() == fab]
        if body:
            add(silk, (min(ToMM(g.GetLeft()) for g in body), min(ToMM(g.GetTop()) for g in body),
                       max(ToMM(g.GetRight()) for g in body), max(ToMM(g.GetBottom()) for g in body)))
        for g in f.GraphicalItems():
            if g.GetLayer() == silk and g.GetClass() != 'PCB_FIELD':
                add(silk, rect(g.GetBoundingBox(), SILK_CLR))
for g in b.GetDrawings():                                    # board level silkscreen (logos, text)
    for silk, _, _ in SIDES:
        if g.GetLayer() == silk: add(silk, rect(g.GetBoundingBox(), SILK_CLR))

def inside_board(r):
    return any(x1 + EDGE <= r[0] and r[2] <= x2 - EDGE and y1 + EDGE <= r[1] and r[3] <= y2 - EDGE
               for x1, y1, x2, y2 in boards)
def in_excl(r):
    return EXCL is not None and r[0] < EXCL[2] and EXCL[0] < r[2] and r[1] < EXCL[3] and EXCL[1] < r[3]

todo = []
for f in b.GetFootprints():
    ref = f.Reference()
    if f.GetReference().startswith('H'): ref.SetVisible(False); continue
    if not ref.IsVisible(): continue
    todo.append(f)
# small parts first: they have the least room around them
def crt(f):
    side = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
    try: return rect(f.GetCourtyard(side).BBox())
    except Exception: return rect(f.GetBoundingBox(False, False))
todo.sort(key=lambda f: (lambda c: (c[2] - c[0]) * (c[3] - c[1]))(crt(f)))

hidden = []; vertical = 0; onbody = []
def bodyrect(f):
    fab = pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab
    g = [x.GetBoundingBox() for x in f.GraphicalItems() if x.GetLayer() == fab]
    if not g: return None
    return (min(ToMM(x.GetLeft()) for x in g), min(ToMM(x.GetTop()) for x in g),
            max(ToMM(x.GetRight()) for x in g), max(ToMM(x.GetBottom()) for x in g))
def pads_hit(f, rr):
    return any(rect(p.GetBoundingBox(), PAD_CLR)[0] < rr[2] and rr[0] < rect(p.GetBoundingBox(), PAD_CLR)[2] and
               rect(p.GetBoundingBox(), PAD_CLR)[1] < rr[3] and rr[1] < rect(p.GetBoundingBox(), PAD_CLR)[3] for p in f.Pads())
def own_silk_hit(f, rr):
    silk = pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS
    for g in f.GraphicalItems():
        if g.GetLayer() != silk or g.GetClass() == 'PCB_FIELD': continue
        o = rect(g.GetBoundingBox(), SILK_CLR)
        if g.GetShape() == pcbnew.SHAPE_T_RECTANGLE if hasattr(g, 'GetShape') else False:     # outline only
            ins = (o[0] + 2 * SILK_CLR + 0.2, o[1] + 2 * SILK_CLR + 0.2, o[2] - 2 * SILK_CLR - 0.2, o[3] - 2 * SILK_CLR - 0.2)
            if ins[0] <= rr[0] and rr[2] <= ins[2] and ins[1] <= rr[1] and rr[3] <= ins[3]: continue
        if o[0] < rr[2] and rr[0] < o[2] and o[1] < rr[3] and rr[1] < o[3]: return True
    return False
for f in todo:
    ref = f.Reference(); silk = pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS
    ref.SetLayer(silk); ref.SetTextSize(pcbnew.VECTOR2I(MM(H), MM(H))); ref.SetTextThickness(MM(TH))
    ref.SetKeepUpright(True); ref.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
    ref.SetPosition(f.GetPosition())
    tw = ToMM(ref.GetBoundingBox().GetWidth()) - 0.1          # glyph width; the height is the cap height plus line
    th = H + TH
    l, t, r, bt = crt(f); cx, cy = (l + r) / 2, (t + bt) / 2
    best = None
    for ang in (0, 90):
        w, h = (tw, th) if ang == 0 else (th, tw)
        for k in range(22):
            gap = -0.3 + 0.15 * k
            if best and gap > best[0]: break
            for m in range(9):
                sx = (m - 4) * 0.3
                cands = [(cx + sx * w, t - gap - h / 2), (cx + sx * w, bt + gap + h / 2),
                         (l - gap - w / 2, cy + sx * h), (r + gap + w / 2, cy + sx * h)]
                if m == 4:                                     # the four corners, once per gap
                    cands += [(l - gap - w / 2, t - gap - h / 2), (r + gap + w / 2, t - gap - h / 2),
                              (l - gap - w / 2, bt + gap + h / 2), (r + gap + w / 2, bt + gap + h / 2)]
                for px, py in cands:
                    rr = (px - w / 2, py - h / 2, px + w / 2, py + h / 2)
                    if not inside_board(rr) or in_excl(rr) or hits(silk, rr): continue
                    d = max(gap, 0.0) + 0.25 * abs(sx) + (0.5 if ang else 0.0)
                    if best is None or d < best[0]: best = (d, ang, px, py, rr)
    if best is None:                                           # last resort: on the part's own body
        br = bodyrect(f)                                       # (visible while placing the parts by hand)
        if br:
            bx, by = (br[0] + br[2]) / 2, (br[1] + br[3]) / 2
            for ang in (0, 90):
                w, h = (tw, th) if ang == 0 else (th, tw)
                nx, ny = int((br[2] - br[0] - w) / 0.1), int((br[3] - br[1] - h) / 0.1)
                for i in range(max(nx, -1) + 1):
                    for j in range(max(ny, -1) + 1):
                        px, py = br[0] + w / 2 + 0.1 * i, br[1] + h / 2 + 0.1 * j
                        rr = (px - w / 2, py - h / 2, px + w / 2, py + h / 2)
                        d = math.hypot(px - bx, py - by) + (0.5 if ang else 0.0)
                        if best and d >= best[0]: continue
                        if pads_hit(f, rr) or not inside_board(rr) or own_silk_hit(f, rr): continue
                        best = (d, ang, px, py, rr)
            if best: onbody.append(f.GetReference())
    if best is None:
        ref.SetVisible(False); hidden.append(f.GetReference()); continue
    _, ang, px, py, rr = best
    ref.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
    ref.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
    if ang: vertical += 1
    g = 0.15; add(silk, (rr[0] - g, rr[1] - g, rr[2] + g, rr[3] + g))
pcbnew.SaveBoard(OUT, b)
print(f'silkscreen: {len(todo) - len(hidden)} references placed ({vertical} vertical, on the part body: {onbody}), hidden for lack of room: {hidden}', flush=True)
os._exit(0)
