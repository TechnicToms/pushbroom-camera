# Take the new routes from a Freerouting session into the real board (existing routes stay untouched).
import pcbnew, sys, os, math
from pcbnew import ToMM
job, ses, real = sys.argv[1], sys.argv[2], sys.argv[3]
jb = pcbnew.LoadBoard(job)
key = lambda t: (t.GetClass(), t.GetLayer(), t.GetNetname(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
before = {key(t) for t in jb.GetTracks()}
ok = pcbnew.ImportSpecctraSES(jb, ses)
after = list(jb.GetTracks())
new = [t for t in after if key(t) not in before]
lost = before - {key(t) for t in after}
print('import', ok, 'tracks before', len(before), 'after', len(after), 'new', len(new), 'lost', len(lost), flush=True)
# replace 90 degree corners of the new segments by 45 degree chamfers (Tom's routing rule)
segs = [[t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer(), t.GetNetname(), t.GetWidth()]
        for t in new if t.GetClass() != 'PCB_VIA']
from collections import defaultdict
ends = defaultdict(list)
for i, s in enumerate(segs):
    ends[(s[0], s[1], s[4])].append((i, 0)); ends[(s[2], s[3], s[4])].append((i, 1))
extra = []; nch = 0
CH = pcbnew.FromMM(0.3)
for (x, y, L), lst in ends.items():
    if len(lst) != 2: continue
    (i, ei), (j, ej) = lst
    a, c = segs[i], segs[j]
    if a[5] != c[5]: continue
    def away(s, e):            # direction from the corner along the segment
        ox, oy = (s[2], s[3]) if e == 0 else (s[0], s[1])
        return ox - x, oy - y
    u1, u2 = away(a, ei), away(c, ej)
    l1, l2 = math.hypot(*u1), math.hypot(*u2)
    if l1 == 0 or l2 == 0: continue
    if abs(u1[0] * u2[0] + u1[1] * u2[1]) > 1e-3 * l1 * l2: continue        # not a right angle
    if not ((u1[0] == 0 or u1[1] == 0) and (u2[0] == 0 or u2[1] == 0)): continue
    ch = int(min(CH, l1 / 2, l2 / 2))
    p1 = (int(x + u1[0] / l1 * ch), int(y + u1[1] / l1 * ch)); p2 = (int(x + u2[0] / l2 * ch), int(y + u2[1] / l2 * ch))
    if ei == 0: a[0], a[1] = p1
    else: a[2], a[3] = p1
    if ej == 0: c[0], c[1] = p2
    else: c[2], c[3] = p2
    extra.append([p1[0], p1[1], p2[0], p2[1], L, a[5], min(a[6], c[6])]); nch += 1
segs += extra
print('chamfered corners', nch, flush=True)
rb = pcbnew.LoadBoard(real)
angles = {}
for t in new:
    if t.GetClass() == 'PCB_VIA':
        v = pcbnew.PCB_VIA(rb); v.SetPosition(t.GetPosition()); v.SetWidth(t.GetWidth(pcbnew.F_Cu)); v.SetDrill(t.GetDrill())
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(rb.FindNet(t.GetNetname())); rb.Add(v)
for s in segs:
    if s[0] == s[2] and s[1] == s[3]: continue
    n = pcbnew.PCB_TRACK(rb); n.SetStart(pcbnew.VECTOR2I(s[0], s[1])); n.SetEnd(pcbnew.VECTOR2I(s[2], s[3])); n.SetWidth(s[6])
    n.SetLayer(s[4]); n.SetNet(rb.FindNet(s[5])); rb.Add(n)
    a = round(math.degrees(math.atan2(s[3] - s[1], s[2] - s[0]))) % 180
    angles[a] = angles.get(a, 0) + 1
print('segment angles', dict(sorted(angles.items())), flush=True)
pcbnew.SaveBoard(real, rb)
os._exit(0)
