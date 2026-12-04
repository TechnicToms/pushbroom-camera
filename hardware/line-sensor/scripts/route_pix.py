# Route the pixel cells. Sense nodes on L1 without vias, every other pad gets a short stub to a via.
# Usage: route_pix.py board.kicad_pcb ch [ch ...]
import pcbnew, sys, os
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]; CHANNELS = [int(c) for c in sys.argv[2:]] or list(range(1, 9))
b = pcbnew.LoadBoard(OUT)
FP = {f.GetReference(): f for f in b.GetFootprints()}
PITCH, CH_W, GROUP_SPAN = 2.54, 20.32, 3 * 2.54

def cell_xy(row, xg, u, v):
    if row == 'A': return xg + u, YA - v
    return xg + GROUP_SPAN - u, YB + v
def pad(ref, num):
    for p in FP[ref].Pads():
        if p.GetNumber() == num: return p
def padxy(ref, num):
    p = pad(ref, num).GetPosition(); return ToMM(p.x), ToMM(p.y)
def octi(a, b, diag_first=False):
    """a -> b with segments in 0/45/90 degree directions only"""
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) < 1e-6 or abs(dy) < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6: return [a, b]
    d = min(abs(dx), abs(dy)); sx = 1 if dx > 0 else -1; sy = 1 if dy > 0 else -1
    if diag_first: return [a, (x1 + sx * d, y1 + sy * d), b]
    return [a, (x2 - sx * d, y2 - sy * d), b]
def chamfer(pts, cmax=0.35):
    """replace every 90 degree corner by two 45 degree bends"""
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
        else:
            out.append((vx, vy))
    out.append(pts[-1]); return out
def track(pts, net, w, layer=pcbnew.F_Cu):
    ni = b.FindNet(net)
    o = [pts[0]]
    for a, c in zip(pts, pts[1:]): o += octi(a, c)[1:]
    pts = chamfer(o)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w))
        t.SetLayer(layer); t.SetNet(ni); b.Add(t)
def via(x, y, net, d=0.45, drill=0.2):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(b.FindNet(net)); b.Add(v); return (x, y)
def netof(ref, num): return pad(ref, num).GetNetname()

NE = 12.48 + 1.88 + 0.45            # entry level north of the far switch pins
# sense node routes per role, template coordinates, first point = cathode pad, last = switch pin
SN = {
    0: [(0, 0.8), (0, 2.832), (0, 5.75), (0.88, 5.75), (0.88, NE), (3.06, NE), (3.06, 13.92)],
    1: [(2.54, 0.8), (2.54, 6.882), (2.54, 9.95), (3.06, 9.95), (3.06, 11.04)],
    2: [(5.08, 0.8), (5.08, 2.832), (5.08, 5.75), (5.96, 5.75), (5.96, 10.15), (4.56, 10.15), (4.56, 11.04)],
    3: [(7.62, 0.8), (7.62, 6.882), (7.62, 9.95), (6.74, 9.95), (6.74, NE), (4.56, NE), (4.56, 13.92)],
}
SW_PIN = {0: '12', 1: '1', 2: '4', 3: '9'}       # S2, S1, S4, S3
# where the guard patch of each role connects to its PIX via (template coordinates: point on the route, via)
GUARD_LINK = {0: ((0, 5.75), (-0.95, 6.35)), 1: ((2.54, 7.4), (1.59, 7.4)), 2: ((5.08, 5.75), (4.13, 6.35)), 3: ((7.62, 7.4), (6.67, 7.4))}

GUARD_PAD = 0.3                        # the patch covers the whole cathode pad plus this margin on every side
def guard(pts, link, net, cathode):
    """In1 patch under the sense node route and the photodiode cathode pad, driven by the pixel's own follower
    output (bootstrapped guard). Neighbouring patches stay 0.49 mm apart, the anode pad is not covered."""
    import math
    hw = 0.075 + 0.3                     # half width of the patch: trace half width plus 0.3 mm
    ps = pcbnew.SHAPE_POLY_SET()
    def outline(poly):
        ps.NewOutline()
        for x, y in poly: ps.Append(MM(x), MM(y))
    for (x1, y1), (x2, y2) in list(zip(pts, pts[1:])) + [link]:
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 1e-6: continue
        nx, ny = -(y2 - y1) / L * hw, (x2 - x1) / L * hw
        outline([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)])
    for (x, y) in pts + [link[1]]:
        outline([(x + hw * math.cos(a * math.pi / 4 + math.pi / 8), y + hw * math.sin(a * math.pi / 4 + math.pi / 8)) for a in range(8)])
    cb = cathode.GetBoundingBox(); m = GUARD_PAD
    l, t, r, bt = ToMM(cb.GetLeft()) - m, ToMM(cb.GetTop()) - m, ToMM(cb.GetRight()) + m, ToMM(cb.GetBottom()) + m
    outline([(l, t), (r, t), (r, bt), (l, bt)])
    ps.Simplify()
    z = pcbnew.ZONE(b); z.SetLayer(pcbnew.In1_Cu); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(2)
    zo = z.Outline()
    for i in range(ps.OutlineCount()):
        ch = ps.Outline(i); zo.NewOutline()
        for j in range(ch.PointCount()):
            pt = ch.CPoint(j); zo.Append(pt.x, pt.y)
    z.SetZoneName('guard ' + net.split('/')[-1]); z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetIsFilled(False); b.Add(z)
removed = 0
trash = []
for c in CHANNELS:
    # clear earlier routing of this channel's pixel cells
    refs = {f'{p}{c}{k:02d}' for p in 'DQR' for k in range(1, 17)} | {f'U{c}0{u}' for u in range(1, 5)} | {f'C{c}0{u}' for u in range(1, 5)}
    nets = {p.GetNetname() for r in refs for p in FP[r].Pads()} - {'GND', '5V_PIX', 'VDD_SW', '/Focal plane board/VRST', '/Focal plane board/RST'}
    x0c = X0 + (c - 1) * CH_W
    for z in list(b.Zones()):
        if z.GetZoneName().startswith('guard') and z.GetNetname() in nets: b.Remove(z); trash.append(z)
    for t in list(b.GetTracks()):
        x = ToMM(t.GetPosition().x)
        if t.GetNetname() in nets:
            b.Remove(t); trash.append(t); removed += 1
    for row, first, ufirst in (('A', 1, 1), ('B', 9, 3)):
        for g in range(2):
            xg = x0c + (0 if row == 'A' else 1.27) + g * 4 * PITCH
            P = lambda u, v: cell_xy(row, xg, u, v)
            U = f'U{c}{ufirst + g:02d}'; C = f'C{c}{ufirst + g:02d}'
            for pos in range(4):
                k = first + g * 4 + pos
                role = pos if row == 'A' else 3 - pos
                D, Q, R = f'D{c}{k:02d}', f'Q{c}{k:02d}', f'R{c}{k:02d}'
                sn = netof(D, '1'); pix = netof(Q, '2')
                assert netof(U, SW_PIN[role]) == sn, (U, role, sn)
                u = role * PITCH
                # sense node, exact pad centres at both ends
                pts = [P(*q) for q in SN[role]]
                pts[0] = padxy(D, '1'); pts[-1] = padxy(U, SW_PIN[role])
                gx, gy = padxy(Q, '3')
                track(pts, sn, 0.15)
                guard(pts, (P(*GUARD_LINK[role][0]), P(*GUARD_LINK[role][1])), pix, pad(D, '1'))
                # drain to the 5V_PIX plane (In2), source to the load and to a via for the mux line
                dx, dy = padxy(Q, '1'); sx, sy = padxy(Q, '2')
                if role in (0, 2):
                    vx, vy = P(u + 1.85, 4.708); track([(dx, dy), (vx, vy)], '5V_PIX', 0.3); via(vx, vy, '5V_PIX')
                    px, py = P(u - 0.95, 6.35); r1x, r1y = padxy(R, '1')
                    track([(sx, sy), P(u - 0.95, 5.75), (px, py), (r1x, r1y)], pix, 0.15); via(px, py, pix)
                    gnx, gny = padxy(R, '2'); vx, vy = P(u, 9.55); track([(gnx, gny), (vx, vy)], 'GND', 0.3); via(vx, vy, 'GND')
                else:
                    vx, vy = P(u + 0.95, 7.4); track([(dx, dy), (vx, vy)], '5V_PIX', 0.3); via(vx, vy, '5V_PIX')
                    vx, vy = P(u - 0.95, 7.4); track([(sx, sy), (vx, vy)], pix, 0.15); via(vx, vy, pix)
                    ru = -0.4 if role == 1 else 7.6
                    r1x, r1y = padxy(R, '1'); vx, vy = P(ru, 10.85); track([(r1x, r1y), (vx, vy)], pix, 0.15); via(vx, vy, pix)
                    gnx, gny = padxy(R, '2'); vx, vy = P(ru, 14.2); track([(gnx, gny), (vx, vy)], 'GND', 0.3); via(vx, vy, 'GND')
                # anode to GND, one via between the two rows per row-A column
                if row == 'A':
                    ax, ay = padxy(D, '2'); vx, vy = P(u + 1.27, -1.725)
                    track([(ax, ay), (vx, vy)], 'GND', 0.3); via(vx, vy, 'GND')
                else:
                    ax, ay = padxy(D, '2'); track([(ax, ay), (ax, (ay + YA + 1.725) / 2 if False else YA + 1.725)], 'GND', 0.3)
            # switch: exposed pad and VSS/GND pins to GND, IN pins to RST, D pins to VRST, VDD over the 100 nF
            ex, ey = padxy(U, '17'); via(ex, ey, 'GND', 0.45, 0.2)
            for n in ('2', '3'): track([padxy(U, n), (ex, ey)], 'GND', 0.25)
            for side, ucol in ((('5', '6', '7', '8'), 6.065), (('16', '15', '14', '13'), 1.555)):
                d1, i1, i2, d2 = side
                v_d1 = via(*P(ucol, 11.48), netof(U, d1)); v_in = via(*P(ucol, 12.48), netof(U, i1)); v_d2 = via(*P(ucol, 13.48), netof(U, d2))
                track([padxy(U, d1), v_d1], netof(U, d1), 0.2)
                track([padxy(U, i1), v_in], netof(U, i1), 0.2); track([padxy(U, i2), v_in], netof(U, i2), 0.2)
                track([padxy(U, d2), v_d2], netof(U, d2), 0.2)
            vddx, vddy = padxy(U, '11'); c1x, c1y = padxy(C, '1'); c2x, c2y = padxy(C, '2')
            track([(vddx, vddy), P(3.56, 15.0), (c1x, c1y)], 'VDD_SW', 0.25)
            v = via(*P(2.1, 16.4), 'VDD_SW'); track([(c1x, c1y), v], 'VDD_SW', 0.3)
            v = via(*P(5.5, 16.4), 'GND'); track([(c2x, c2y), v], 'GND', 0.3)
print('removed', removed, 'old tracks')
pcbnew.SaveBoard(OUT, b)
sys.stdout.flush(); os._exit(0)
