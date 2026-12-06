# Fixed copper of the controller power stage on F.Cu, laid before the router so it cannot take a detour:
#  - buck input loop: C1004 (100 nF) pad 1 to VIN (pin 3), pad 2 to GND (pin 4), the two 10 uF beside it in parallel,
#  - SW (pin 5) straight down to the inductor, BST capacitor C1006 between BST (pin 6) and SW,
#  - inductor output to the 22 uF output capacitors and on to the ESP32 bulk capacitors and its pin 1.
import pcbnew, sys, os
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
FP = {f.GetReference(): f for f in b.GetFootprints()}
def pad(ref, num):
    for p in FP[ref].Pads():
        if p.GetNumber() == str(num): return p
def xy(ref, num):
    q = pad(ref, num).GetPosition(); return ToMM(q.x), ToMM(q.y)
n = 0
def track(pts, ref, num, w, layer=pcbnew.F_Cu):
    global n
    net = pad(ref, num).GetNet()
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(w)); t.SetLayer(layer)
        t.SetNet(net); b.Add(t); n += 1

vin = xy('U1001', 3); gnd4 = xy('U1001', 4); sw = xy('U1001', 5); bst = xy('U1001', 6)
c4a, c4b = xy('C1004', 1), xy('C1004', 2)
c2a, c2b = xy('C1002', 1), xy('C1002', 2); c3a, c3b = xy('C1003', 1), xy('C1003', 2)
# input loop, 100 nF closest: VIN straight west into the bottom edge of C1004 pad 1, GND pin 4 into the top of pad 2
track([vin, (c4a[0], vin[1])], 'U1001', 3, 0.3)
track([(gnd4[0], gnd4[1] + 0.15), (c4b[0], gnd4[1] + 0.15)], 'U1001', 4, 0.3)
# 10 uF parallel: 12 V along the top, GND along the bottom
track([(c3a[0], c3a[1] + 0.3), (c2a[0], c3a[1] + 0.3)], 'C1003', 1, 0.6)
track([(c2a[0], c4a[1] - 0.12), (c4a[0], c4a[1] - 0.12)], 'C1002', 1, 0.5)
track([(c3b[0], c3b[1]), (c2b[0], c2b[1])], 'C1003', 2, 0.6)
track([(c2b[0], c4b[1] + 0.12), (c4b[0], c4b[1] + 0.12)], 'C1002', 2, 0.5)
# SW straight down into the inductor, BST capacitor beside the pins
l1 = xy('L1001', 1)
track([(sw[0], sw[1] + 0.3), (sw[0], l1[1])], 'U1001', 5, 0.6)       # starts 0.3 mm in, so its end cap clears BST
c6a, c6b = xy('C1006', 1), xy('C1006', 2)
track([sw, (c6b[0], sw[1])], 'U1001', 5, 0.25)
d = c6a[0] - (bst[0] + 0.56)
track([bst, (bst[0] + 0.56, bst[1]), (c6a[0], bst[1] - d)], 'U1001', 6, 0.25)           # the diagonal ends inside pad 1
# output: inductor pad 2 to the 22 uF pair, along to the ESP32 bulk capacitors and down to pin 1
l2 = xy('L1001', 2); c7, c8 = xy('C1007', 1), xy('C1008', 1); e1, e2 = xy('C1301', 1), xy('C1302', 1); p1 = xy('U1301', 1)
x0 = l2[0] + 1.4
track([l2, (x0, l2[1]), (x0 + (l2[1] - c7[1]), c7[1]), c8], 'L1001', 2, 0.8)
track([c8, (c8[0] + (e1[1] - c8[1]), e1[1]), e2], 'L1001', 2, 0.8)          # 45 degrees down into C1301 pad 1
track([(p1[0], e2[1]), p1], 'U1301', 1, 0.6)
def via(x, y, ref, num, big=None):
    global n
    if big is None: big = ref[:2] not in ('R1', 'J1')
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(0.6 if big else 0.45)); v.SetDrill(MM(0.3 if big else 0.2))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(pad(ref, num).GetNet()); b.Add(v); n += 1
# the input capacitors reach In1 (C_GND) and the In2 12 V pour through their own vias, one per pad, just outside
# the pad ends: the generic GND fanout skips pads that already carry a track
for ref in ('C1002', 'C1003'):
    (xa, ya), (xb, yb) = xy(ref, 1), xy(ref, 2)
    track([(xa, ya), (xa, ya - 1.6)], ref, 1, 0.6); via(xa, ya - 1.6, ref, 1)
    track([(xb, yb), (xb, yb + 1.6)], ref, 2, 0.6); via(xb, yb + 1.6, ref, 2)
# GND pin 1 of the buck (the other one, pin 4, has the input capacitor) gets its own via north west of the pin
g1 = xy('U1001', 1)
track([g1, (g1[0] - 0.31, g1[1]), (g1[0] - 0.86, g1[1] - 0.55)], 'U1001', 1, 0.2); via(g1[0] - 0.86, g1[1] - 0.55, 'U1001', 1, big=False)
# mux GND pins at the corners (8, 9, 25) join the exposed pad with a short straight stub instead of a via that
# would sit in front of the address pins
ep = pad('U1101', 33).GetBoundingBox()
el, et, er, eb = ToMM(ep.GetLeft()), ToMM(ep.GetTop()), ToMM(ep.GetRight()), ToMM(ep.GetBottom())
for num in (8, 9, 25):
    px, py = xy('U1101', num)
    if py < et: q = (px, et + 0.1)
    elif py > eb: q = (px, eb - 0.1)
    elif px > er: q = (er - 0.1, py)
    else: q = (el + 0.1, py)
    track([(px, py), q], 'U1101', num, 0.2)
# 100k pulldowns on the ribbon inputs: GND pad straight east to its via, the channel lines run in the gaps between them
for k in range(1406, 1414):
    x2, y2 = xy(f'R{k}', 2)
    track([(x2, y2), (x2 + 0.9, y2)], f'R{k}', 2, 0.3); via(x2 + 0.9, y2, f'R{k}', 2)
# USB-C: the receptacle has D+ on A6 and B6 and D- on A7 and B7, interleaved at 0.5 mm. D+ drops to B.Cu
# through a via under each of its pads and is joined there; D- runs on F.Cu between those two vias and is
# joined further back. 12 Mbit/s full speed does not mind the two vias.
dp1, dp2, dm1, dm2 = xy('J1202', 'A6'), xy('J1202', 'B6'), xy('J1202', 'A7'), xy('J1202', 'B7')
pb = ToMM(pad('J1202', 'A6').GetBoundingBox().GetBottom())
yv = pb + 0.15 + 0.225 + 0.1
for q, num in ((dp1, 'A6'), (dp2, 'B6')):
    track([q, (q[0], yv)], 'J1202', num, 0.2); via(q[0], yv, 'J1202', num)
track([(dp2[0], yv), (dp1[0], yv)], 'J1202', 'A6', 0.2, pcbnew.B_Cu)
yl = yv + 0.85
ca, (da, db) = 0.3, sorted((dm1, dm2))                            # joined with 45 degree corners
track([da, (da[0], yl - ca), (da[0] + ca, yl), (db[0] - ca, yl), (db[0], yl - ca), db], 'J1202', 'A7', 0.2)
# USB VBUS only feeds the test point T1201. Both VBUS pads (A4/B9 east, A9/B4 west) are joined: the west pad runs
# down past the CC2 resistor to T1201, the east pad down past the CC1 resistor and over on B.Cu below the
# resistor row, where D+ and D- are back on F.Cu.
vw, ve, tp = xy('J1202', 'A9'), xy('J1202', 'A4'), xy('T1201', 1)
yb = ToMM(pad('J1202', 'A9').GetBoundingBox().GetBottom())
yj = yb + 0.92                                          # 0.3 mm track midway between the pads and the resistor row
xw = vw[0] - 1.0; xe = ve[0] + 1.6; ybus = tp[1] - 1.8   # east branch 1.6 mm out, room for the GND via of R1207
track([vw, (vw[0], yj), (xw, yj + 1.0), (xw, tp[1])], 'J1202', 'A9', 0.3)
track([ve, (ve[0], yj), (xe, yj + (xe - ve[0])), (xe, ybus)], 'J1202', 'A4', 0.3)
via(xe, ybus, 'J1202', 'A4', big=False); via(xw, ybus, 'J1202', 'A9', big=False)
track([(xe, ybus), (xw, ybus)], 'J1202', 'A4', 0.3, pcbnew.B_Cu)
# USB ESD U1203 (turned 90 degrees, top row D- pin 6, VBUS pin 5, D+ pin 4): VBUS leaves the B.Cu bar straight
# down and comes up through a via between the two data pins, so D- and D+ can come straight down from the resistors
v5 = xy('U1203', 5); v5y = v5[1] - 0.95
track([(v5[0], ybus), (v5[0], v5y)], 'U1203', 5, 0.3, pcbnew.B_Cu); via(v5[0], v5y, 'U1203', 5, big=False)
track([(v5[0], v5y), v5], 'U1203', 5, 0.3)
# D- and D+ from the connector side of the series resistors down to U1203 as fixed copper: D- through the gap between
# R1202 and R1203, D+ through the gap between R1203 and R1207, then two parallel 45 degree runs that pass the VBUS via
# on its west (D-) and east (D+) side. The router kept boxing D+ in behind the VBUS via. Pins 6/1 and 4/3 are joined
# straight along each side of the package.
dm1, dp1, cc1 = xy('R1202', 1), xy('R1203', 1), xy('R1207', 1)
u6, u1, u4, u3 = xy('U1203', 6), xy('U1203', 1), xy('U1203', 4), xy('U1203', 3)
xg = (dm1[0] + dp1[0]) / 2; xd = (dp1[0] + cc1[0]) / 2
track([dm1, (xg, dm1[1] + (xg - dm1[0])), (xg, u6[1] - 1.21 - (u6[0] - xg)), (u6[0], u6[1] - 1.21), u6], 'U1203', 6, 0.2)
track([dp1, (xd, dp1[1]), (xd, u4[1] - 1.2 - (u4[0] - xd)), (u4[0], u4[1] - 1.2), u4], 'U1203', 4, 0.2)
track([u6, u1], 'U1203', 6, 0.2); track([u4, u3], 'U1203', 4, 0.2)
# RP2040 fanout under the body, as on the Pico: the ring between the pads and the exposed pad (1.4 mm wide)
# takes 0.45 mm vias, tented under the package.
#  - DVDD (pins 23, 45, 50) has one via per pin, joined on In2 by a short 0.3 mm track that also reaches the
#    pin 23 capacitor C1212. The 3V3 pour on In2 only gets a narrow slot, and B.Cu under the chip stays free.
#  - 3V3 pins 10, 22, 33, 42 to 44, 48 and 49 drop straight into the In2 pour, so their decoupling capacitors get
#    their own vias and no 3V3 track leaves the pad ring.
#  - UART TX and RX (pins 2, 3, west side) drop to B.Cu and cross under the chip towards the ESP32 in the east.
#  - GND pin 19 joins the exposed pad.
def rp(num): return xy('U1201', num)
ecx, ecy = rp(57)
def fan(pts, num, w=0.2, layer=pcbnew.F_Cu): track(pts, 'U1201', num, w, layer)
def rvia(x, y, num): via(x, y, 'U1201', num, big=False)
yn, ys = ecy - 2.3, ecy + 2.3                                      # north and south via rows, centre of the ring
for num in (50, 45):
    q = rp(num); fan([q, (q[0], yn)], num); rvia(q[0], yn, num)
d23 = rp(23); fan([d23, (d23[0], ys)], 23); rvia(d23[0], ys, 23)
for a, b_ in ((48, 49), (43, 44)):                                  # 3V3 pin pairs share one via under the outer pin
    qa, qb = rp(a), rp(b_)
    fan([qa, (qa[0], yn)], a); rvia(qa[0], yn, a)
    fan([qb, (qb[0], yn - 0.4), (qa[0], yn)], b_)
q42, q43 = rp(42), rp(43)
fan([q42, (q43[0] + 0.3, q42[1]), (q43[0], yn)], 42)
q22 = rp(22); fan([q22, (q22[0], ys + 0.4), (q22[0] - 0.4, ys)], 22); rvia(q22[0] - 0.4, ys, 22)
for num, x in ((10, ecx - 2.3), (33, ecx + 2.3)):
    q = rp(num); fan([q, (x, q[1])], num); rvia(x, q[1], num)
q19 = rp(19); fan([q19, (q19[0], ecy + 1.5)], 19)
q2 = rp(2); fan([q2, (ecx - 1.6, q2[1])], 2); rvia(ecx - 1.6, q2[1], 2)
q3 = rp(3); fan([q3, (ecx - 2.75, q3[1]), (ecx - 2.35, q3[1] + 0.4), (ecx - 2.35, q3[1] + 0.6)], 3)
rvia(ecx - 2.35, q3[1] + 0.6, 3)
# more signals that cross under the chip on B.Cu: ESP_EN (pin 18, south) and RUN (pin 26, south) would otherwise
# cut through the SWD and crystal lines, the LED line (GPIO25, pin 37, east) through the spare header lines
q18 = rp(18); fan([q18, (q18[0], ys + 0.3), (q18[0] - 0.3, ys)], 18); rvia(q18[0] - 0.3, ys, 18)
q26 = rp(26); fan([q26, (q26[0], ys + 0.2), (q26[0] - 0.2, ys)], 26); rvia(q26[0] - 0.2, ys, 26)
q37 = rp(37); fan([q37, (ecx + 2.3, q37[1])], 37); rvia(ecx + 2.3, q37[1], 37)
# RST and A0 to A3 (pins 4 to 8, west) to B.Cu through a staggered via row in front of the pins: each line runs
# west and turns 45 degrees up into its via, so the B.Cu lines leave on parallel diagonals towards the series
# resistors. A3, the lowest, turns down instead and its via sits in the gap beside the 5V3REF capacitor C1108.
for num, (xa, (dx, dy)) in {4: (-0.56, (-0.4, -0.4)), 5: (-1.06, (-0.55, -0.55)), 6: (-1.66, (-0.6, -0.6)),
                             7: (-2.26, (-0.35, -0.35)), 8: (-2.36, (-0.25, 0.25))}.items():
    q = rp(num); h = (q[0] + xa, q[1]); v = (h[0] + dx, h[1] + dy)
    fan([q, h, v], num); rvia(*v, num)
# SWCLK and SWDIO (pins 24, 25) both drop to B.Cu right below the pins, where pins 22 and 23 (now under the chip)
# leave room: two staggered vias, so neither blocks the other's exit and both pass the decoupling row below
q24 = rp(24); fan([q24, (q24[0], q24[1] + 0.56), (q24[0] - 0.55, q24[1] + 1.11)], 24); rvia(q24[0] - 0.55, q24[1] + 1.11, 24)
q25 = rp(25); fan([q25, (q25[0], q25[1] + 0.96), (q25[0] - 0.4, q25[1] + 1.36), (q25[0] - 0.4, q25[1] + 1.76)], 25)
rvia(q25[0] - 0.4, q25[1] + 1.76, 25)
# east side GPIO pins to the spare header and the motor header: short straight exits, so no via of another net
# settles in front of a pin
for num in (32, 34, 35, 36, 38, 39, 40, 41):
    q = rp(num); fan([q, (ecx + 4.6, q[1])], num)
# the lowest three (DIR, MOT_EN, SP20, pins 29 to 31) head south east to the motor header and the bottom header row:
# each runs out a little further than the one below and turns 45 degrees down into its via, so the three B.Cu
# lines leave in parallel
for num, xt in ((29, ecx + 4.3), (30, ecx + 4.95), (31, ecx + 5.6)):
    q = rp(num); fan([q, (xt, q[1]), (xt + 0.3, q[1] + 0.3)], num); rvia(xt + 0.3, q[1] + 0.3, num)
# DVDD on In2: pin 50 via, pin 45 via, down the east side of the exposed pad vias to pin 23, on to C1212
x50, x45, x23 = rp(50)[0], rp(45)[0], d23[0]
xt = ecx + 1.2
fan([(x50, yn), (x50 + 0.6, yn + 0.6), (xt, yn + 0.6)], 50, 0.3, pcbnew.In2_Cu)
fan([(x45, yn), (xt, yn + (x45 - xt)), (xt, ys - (xt - x23)), (x23, ys)], 45, 0.3, pcbnew.In2_Cu)
c12 = xy('C1212', 1); yc = c12[1] - 0.8
fan([(x23, ys), (x23 + (yc - ys), yc), (c12[0], yc)], 23, 0.3, pcbnew.In2_Cu)
rvia(c12[0], yc, 23); track([(c12[0], yc), c12], 'C1212', 1, 0.3)
# flash VCC: pin 8, its 100 nF C1213 and the QSPI_SS pull-up R1206 sit just west of the 3V3 pour on In2. C1213 pad 1
# and R1206 pad 1 face each other on the north side, one track runs on east of C1213 to a via inside the pour and
# down to pin 8
f8, c13, r6 = xy('U1202', 8), xy('C1213', 1), xy('R1206', 1)
xv3, yv3 = c13[0] + 1.0, f8[1] - 1.2
track([r6, (c13[0], r6[1])], 'C1213', 1, 0.25)                   # horizontal, ends inside the C1213 pad
track([c13, (xv3 - 0.2, c13[1]), (xv3, c13[1] + 0.2), (xv3, yv3), (f8[0], yv3 + (xv3 - f8[0])), f8], 'C1213', 1, 0.25)
via(xv3, yv3, 'C1213', 1, big=False)
# mux VDD (pin 31, south side) straight to its two capacitors on the east, under the empty pin 32 and above the
# ADC driver, before the test input lines can take the space below the mux
m31, c11, c12_ = xy('U1101', 31), xy('C1101', 1), xy('C1102', 1)
ym = m31[1] + 0.78
track([m31, (m31[0], ym - 0.3), (m31[0] + 0.3, ym), (c11[0] - (ym - c11[1]), ym), c11, c12_], 'U1101', 31, 0.3)
# QSPI_SS from flash pin 1 (south west corner) up the west side of the flash to the pull-up R1206 and on to the
# boot button resistor R1205
s1, r6s, r5s = xy('U1202', 1), xy('R1206', 2), xy('R1205', 1)
xs = s1[0] - 1.3
track([s1, (xs + 0.2, s1[1]), (xs, s1[1] - 0.2), (xs, r6s[1] + 0.65), (xs - 0.65, r6s[1]), r5s], 'U1202', 1, 0.2)
# mux test inputs (pins 1 to 6, east side): short straight exits for the same reason
for num in range(1, 7):
    q = xy('U1101', num); track([q, (q[0] + 0.9, q[1])], 'U1101', num, 0.2)
# REF6050 output with Kelvin sense: OUT_F (0.4 mm) and OUT_S (0.25 mm) run separately straight down into C1107 pad 1
# (route_ctrl keeps every other connection off OUT_S), GND_F 45 degrees into C1107 pad 2 with GND_S joining it, which reaches the ground plane through
# two vias of its own. REFIN of the ADS8860 straight down from the bottom of pad 1.
os_, of_, gf, gs = (xy('U1104', k) for k in (5, 6, 7, 8))
c7a, c7b = xy('C1107', 1), xy('C1107', 2)
yt = c7a[1] - 0.6
track([os_, (os_[0], yt)], 'U1104', 5, 0.25)
track([of_, (of_[0], yt)], 'U1104', 6, 0.4)
y1 = gf[1] + 0.6; d = c7b[0] - 0.3 - gf[0]
track([gf, (gf[0], y1), (gf[0] + d, y1 + d)], 'U1104', 7, 0.4)       # GND_F 45 degrees into pad 2
yj = y1 + (gs[0] - gf[0])
track([gs, (gs[0], yj)], 'U1104', 8, 0.4)                           # GND_S straight down onto that diagonal
for dy in (-0.6, 0.6): via(c7b[0], c7b[1] + dy, 'C1107', 2, big=False)
r1 = xy('U1103', 1)
track([(r1[0] + 0.2, c7a[1] + 0.9), (r1[0] + 0.2, r1[1])], 'U1103', 1, 0.3)
# REF6050 FILT (pin 4, north west corner) straight west into C1109
f4, c9 = xy('U1104', 4), xy('C1109', 1)
track([(f4[0], c9[1]), c9], 'U1104', 4, 0.25)                    # horizontal, starts inside the long pin 4 pad
# ADC DVDD (pin 10, north east) east to its capacitor C1106, before DIN and the REF capacitor box the pin in
d10, c6 = xy('U1103', 10), xy('C1106', 1)
track([d10, (d10[0] + 0.5, d10[1]), (d10[0] + 0.5 + (d10[1] - c6[1]), c6[1]), c6], 'U1103', 10, 0.25)
# ADC AVDD (pin 2) from C1105 just west of the ADC, under the REFIN pin
a2, c5 = xy('U1103', 2), xy('C1105', 1)
xk = a2[0] - 0.38
track([c5, (xk - (a2[1] - c5[1]), c5[1]), (xk, a2[1]), a2], 'U1103', 2, 0.25)
pcbnew.SaveBoard(OUT, b)
print(f'power stage copper: {n} segments', flush=True)
os._exit(0)
