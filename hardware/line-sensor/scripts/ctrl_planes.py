# Controller rail pours on In2 (L3): C_12V_F along the north band (power entry, buck input, LDO inputs),
# C_3V3 under the digital and WiFi zones. The analog zone keeps C_GND on In2, so no digital supply lies
# under the mux, the ADC driver or the reference. In1 (L2) stays solid C_GND everywhere.
import pcbnew, sys, os
from pcbnew import FromMM as MM
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
OUT = sys.argv[1]
b = pcbnew.LoadBoard(OUT)

def pour(net, pts, name):
    z = pcbnew.ZONE(b); z.SetLayer(pcbnew.In2_Cu); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(1)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(MM(CX + x), MM(CY + y))
    z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)           # vias into the pour: solid
    z.SetZoneName(name); b.Add(z)

for z in [b.GetArea(i) for i in range(b.GetAreaCount())]:
    if z.GetZoneName() in ('C_12V_F controller', 'C_3V3 controller'): b.Remove(z)
V12 = '/Controller board/Controller power/C_12V_F'
pour(V12, [(21.0, 0.5), (89.5, 0.5), (89.5, 19.2), (66.2, 19.2), (66.2, 12.3), (21.0, 12.3)], 'C_12V_F controller')
pour('C_3V3', [(44.6, 12.8), (65.7, 12.8), (65.7, 19.7), (89.5, 19.7), (89.5, 45.5), (44.9, 45.5), (44.9, 37.6),
               (40.4, 37.6), (40.4, 28.9), (44.6, 28.9)], 'C_3V3 controller')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
print('controller pours: C_12V_F north band, C_3V3 digital and WiFi zone', flush=True)
os._exit(0)
