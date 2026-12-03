# Outline, mouse-bite tabs, mounting holes, planes, antenna keep-out on the placed board.
import pcbnew, sys, os
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)
LIBK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib', 'pushbroom.pretty')

def seg(x1, y1, x2, y2, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2)); s.SetLayer(layer); s.SetWidth(MM(w)); b.Add(s)
def poly(pts, layer=pcbnew.Edge_Cuts):
    for i in range(len(pts)):
        seg(*pts[i], *pts[(i + 1) % len(pts)], layer=layer)

# tabs between focal plane board (bottom edge) and controller (top edge)
FB = FY + FH            # focal bottom edge
CT = CY                 # controller top edge
TABW = 5.0
# tab centres where no MLCC and no connector sits at the controller's north edge: over the ribbon header,
# over the mounting hole H5 and over the 12 V terminal J1001 (between its mounting pads)
tabs = [CX + 7.0, CX + 17.4, CX + 83.4]
L = [(t - TABW / 2, t + TABW / 2) for t in tabs]
outer = [(FX, FY), (FX + FW, FY), (FX + FW, FB), (L[2][1], FB), (L[2][1], CT), (CX + CW, CT), (CX + CW, CY + CHt),
         (CX, CY + CHt), (CX, CT), (L[0][0], CT), (L[0][0], FB), (FX, FB)]
poly(outer)
for a, c in ((L[0][1], L[1][0]), (L[1][1], L[2][0])):                  # slots between the tabs
    poly([(a, FB), (c, FB), (c, CT), (a, CT)])

# mouse bites: 0.5 mm NPTH holes, 0.8 mm pitch, centred 0.15 mm inside each board edge
def npth_fp(ref, holes, dia):
    fp = pcbnew.FOOTPRINT(b); fp.SetReference(ref); fp.SetValue('mouse bites')
    fp.SetBoardOnly(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetPosition(V(*holes[0]))
    for (x, y) in holes:
        p = pcbnew.PAD(fp); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(MM(dia), MM(dia))); p.SetDrillSize(pcbnew.VECTOR2I(MM(dia), MM(dia)))
        p.SetLayerSet(pcbnew.LSET.AllCuMask()); p.SetPosition(V(x, y)); fp.Add(p)
    b.Add(fp)
for i, (a, c) in enumerate(L):
    xs = [a + 0.6 + k * 0.8 for k in range(int((c - a - 1.2) / 0.8) + 1)]
    npth_fp(f'MB{i + 1}', [(x, FB - 0.15) for x in xs] + [(x, CT + 0.15) for x in xs], 0.5)

# mounting holes M3, isolated (chassis bonding to be decided)
holes = [(FX + 4, FY + 4), (FX + FW - 4, FY + 4), (FX + 4, FB - 4), (FX + FW - 4, FB - 4),
         (CX + 17.4, CY + 4.0), (CX + 72.15, CY + 42.5)]      # controller: beside the LDO bank, beside the ESP32
for i, (x, y) in enumerate(holes):
    fp = pcbnew.FootprintLoad(LIBK, 'MountingHole_3.2mm_M3')
    fp.SetReference(f'H{i + 1}'); fp.SetBoardOnly(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
    fp.SetPosition(V(x, y)); b.Add(fp)

# planes. focal board GND (In1 solid, outer layers flooded), controller C_GND the same.
# In2 of the focal board carries 5V_PIX under the whole pixel array (quiet, stiff, no series R)
def zone(net, layer, rect, prio=0, name=''):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
    x1, y1, x2, y2 = rect
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)): ol.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.3))
    z.SetIsFilled(False); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)     # no floating slivers
    if name: z.SetZoneName(name)
    b.Add(z); return z
F = (FX, FY, FX + FW, FB); C = (CX, CY, CX + CW, CY + CHt)
for lay in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
    zone('GND', lay, F, 0, 'GND focal'); zone('C_GND', lay, C, 0, 'C_GND controller')
zone('5V_PIX', pcbnew.In2_Cu, (X0 - 2.0, YA - 10.0, X0 + 127 * 1.27 + 2.0, YB + 10.0), 1, '5V_PIX under the pixel array')

# antenna keep-out: no copper on any layer and no parts under the PCB antenna of the ESP32-C3 module
esp = [f for f in b.GetFootprints() if f.GetReference() == 'U1301'][0]
cb = esp.GetCourtyard(pcbnew.F_CrtYd).BBox()
padx = max(ToMM(p.GetBoundingBox().GetRight()) for p in esp.Pads() if p.GetNumber() not in ('',))
ka = pcbnew.ZONE(b); ka.SetIsRuleArea(True); ka.SetZoneName('ESP32 antenna keep-out')
ka.SetLayerSet(pcbnew.LSET.AllCuMask())
ka.SetDoNotAllowTracks(True); ka.SetDoNotAllowVias(True); ka.SetDoNotAllowPads(True); ka.SetDoNotAllowZoneFills(True); ka.SetDoNotAllowFootprints(False)
fab = [g.GetBoundingBox() for g in esp.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab]
x1 = padx + 0.5; x2 = CX + CW; y1 = max(CY, min(ToMM(g.GetTop()) for g in fab) - 2.0); y2 = max(ToMM(g.GetBottom()) for g in fab) + 2.0
ol = ka.Outline(); ol.NewOutline()
for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)): ol.Append(MM(x), MM(y))
b.Add(ka)
print(f'antenna keep-out x {x1:.2f}..{x2:.2f} (board edge {CX + CW}), courtyard right {ToMM(cb.GetRight()):.2f}')

# design rules for JLCPCB 4 layer (0.09 mm min trace/space, 0.2 mm min via drill); we stay coarser
ds = b.GetDesignSettings()
# (project file holds the final rules, see netclasses.py)
ds.m_TrackMinWidth = MM(0.1); ds.m_MinClearance = MM(0.1); ds.m_ViasMinSize = MM(0.45); ds.m_MinThroughDrill = MM(0.2)
ds.m_ViasMinAnnularWidth = MM(0.1); ds.m_CopperEdgeClearance = MM(0.3); ds.m_HoleClearance = MM(0.15); ds.m_HoleToHoleMin = MM(0.2)
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print('ok')
