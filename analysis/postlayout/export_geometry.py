# Export the copper geometry of the focal plane board (pads, tracks, vias, zone fills, all four layers, in mm)
# to geom.json for the extraction. Needs KiCad's Python (pcbnew); on the Mac
#   /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
#       export_geometry.py <board.kicad_pcb> [out dir]
import pcbnew, json, time, sys, os
from pcbnew import ToMM
t0 = time.time()
b = pcbnew.LoadBoard(sys.argv[1])
OUTD = sys.argv[2] if len(sys.argv) > 2 else '.'
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
print('filled', round(time.time() - t0), 's', flush=True)
ME = pcbnew.FromMM(0.002)
def polys(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i); pts = [(ToMM(o.CPoint(k).x), ToMM(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hh = sps.Hole(i, h); holes.append([(ToMM(hh.CPoint(k).x), ToMM(hh.CPoint(k).y)) for k in range(hh.PointCount())])
        out.append((pts, holes))
    return out
def shape(item, layer):
    s = pcbnew.SHAPE_POLY_SET(); item.TransformShapeToPolygon(s, layer, 0, ME, pcbnew.ERROR_INSIDE); return polys(s)
LAYS = {'F': pcbnew.F_Cu, 'I1': pcbnew.In1_Cu, 'I2': pcbnew.In2_Cu, 'B': pcbnew.B_Cu}
out = {'pads': [], 'tracks': [], 'zones': [], 'fps': []}
Y0, Y1 = 40.0, 102.0                                   # focal plane board only
for f in b.GetFootprints():
    y = ToMM(f.GetPosition().y)
    if not (Y0 < y < Y1): continue
    out['fps'].append((f.GetReference(), f.GetSheetname(), f.GetFPIDAsString(), ToMM(f.GetPosition().x), y, f.GetOrientationDegrees()))
    for p in f.Pads():
        for k, L in LAYS.items():
            if p.IsOnLayer(L):
                out['pads'].append((f.GetReference(), p.GetNumber(), p.GetNetname(), k, shape(p, L)))
for t in b.GetTracks():
    y = ToMM(t.GetPosition().y)
    if not (Y0 < y < Y1): continue
    if t.GetClass() == 'PCB_VIA':
        for k, L in LAYS.items():
            out['tracks'].append(('via', t.GetNetname(), k, ToMM(t.GetPosition().x), y, ToMM(t.GetWidth(L)), ToMM(t.GetDrillValue())))
    else:
        out['tracks'].append(('seg', t.GetNetname(), [k for k, L in LAYS.items() if L == t.GetLayer()][0],
                              ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), ToMM(t.GetWidth())))
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for k, L in LAYS.items():
        if z.IsOnLayer(L):
            pl = polys(z.GetFilledPolysList(L))
            pl = [p for p in pl if any(Y0 < yy < Y1 for _, yy in p[0])]
            if pl: out['zones'].append((z.GetZoneName(), z.GetNetname(), k, pl))
json.dump(out, open(os.path.join(OUTD, 'geom.json'), 'w'))
print('pads', len(out['pads']), 'tracks', len(out['tracks']), 'zones', len(out['zones']), round(time.time() - t0), 's')
