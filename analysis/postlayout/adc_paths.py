# Shortest copper path (along track centrelines) between two pads of a net, for the ADC input and reference.
# KiCad Python, argument: the board file.
import pcbnew, sys, heapq, math
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1])
def path(net, a, c):
    segs = [t for t in b.GetTracks() if t.GetNetname() == net]
    pads = {f.GetReference() + '.' + p.GetNumber(): p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net}
    nodes = {}; adj = {}
    def nid(x, y):
        k = (round(x, 3), round(y, 3)); nodes.setdefault(k, len(nodes)); return nodes[k]
    def link(i, j, w): adj.setdefault(i, []).append((j, w)); adj.setdefault(j, []).append((i, w))
    for t in segs:
        if t.GetClass() == 'PCB_VIA': continue
        s, e = t.GetStart(), t.GetEnd()
        link(nid(ToMM(s.x), ToMM(s.y)), nid(ToMM(e.x), ToMM(e.y)), ToMM(t.GetLength()))
    # pads connect to every track end inside them (distance from pad centre), vias join layers at the same point
    for name, p in pads.items():
        pi = nid(ToMM(p.GetPosition().x), ToMM(p.GetPosition().y))
        for (x, y), i in list(nodes.items()):
            if i != pi and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))):
                link(pi, i, math.hypot(x - ToMM(p.GetPosition().x), y - ToMM(p.GetPosition().y)))
    src = nid(ToMM(pads[a].GetPosition().x), ToMM(pads[a].GetPosition().y)); dst = nid(ToMM(pads[c].GetPosition().x), ToMM(pads[c].GetPosition().y))
    dist = {src: 0}; pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == dst: return d
        if d > dist.get(u, 1e9): continue
        for v, w in adj.get(u, []):
            if d + w < dist.get(v, 1e9): dist[v] = d + w; heapq.heappush(pq, (d + w, v))
    return None
REF = '/Controller board/ADC/REF_5V'
for a, c in (('U1104.5', 'C1107.1'), ('C1107.1', 'U1103.1'), ('U1104.5', 'U1103.1'), ('U1104.6', 'U1104.5')):
    print(REF.split('/')[-1], a, '->', c, path(REF, a, c))
print('AINP R1101.2 -> U1103.3', path('Net-(U1103-AINP)', 'R1101.2', 'U1103.3'), ' C1103.1 -> U1103.3', path('Net-(U1103-AINP)', 'C1103.1', 'U1103.3'))
print('C_3V3A C1105.1 -> U1103.2', path('C_3V3A', 'C1105.1', 'U1103.2'))
