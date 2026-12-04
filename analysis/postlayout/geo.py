# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "shapely"]
# ///
# geometry helpers shared by the analysis scripts
import json
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
G = json.load(open('geom.json'))
def P(pl):
    gs = []
    for pts, holes in pl:
        if len(pts) < 3: continue
        g = Polygon(pts, [h for h in holes if len(h) >= 3])
        if not g.is_valid: g = g.buffer(0)
        gs.append(g)
    return unary_union(gs) if gs else Polygon()
def layer_items(layer):
    """list of (net, kind, geometry, info) on one copper layer"""
    items = []
    for ref, num, net, k, pl in G['pads']:
        if k == layer: items.append((net, 'pad', P(pl), (ref, num)))
    for t in G['tracks']:
        if t[0] == 'seg' and t[2] == layer:
            _, net, _, x1, y1, x2, y2, w = t
            items.append((net, 'seg', LineString([(x1, y1), (x2, y2)]).buffer(w / 2, quad_segs=8) if (x1, y1) != (x2, y2) else Point(x1, y1).buffer(w / 2), (w, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)))
        elif t[0] == 'via' and t[2] == layer:
            _, net, _, x, y, d, dr = t
            items.append((net, 'via', Point(x, y).buffer(d / 2, quad_segs=8), (d,)))
    for name, net, k, pl in G['zones']:
        if k == layer: items.append((net, 'zone', P(pl), (name,)))
    return items
