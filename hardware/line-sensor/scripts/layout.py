# Build and place line-sensor.kicad_pcb from the schematic netlist.
# Panel: focal plane board on top, controller below, both 4 layers.
import pcbnew, xml.etree.ElementTree as ET, sys, re, os
from pcbnew import VECTOR2I_MM as V, FromMM as MM, ToMM

NET, OUT = sys.argv[1], sys.argv[2]
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib', 'pushbroom.pretty')

# ---------------------------------------------------------------- build
def esc(n):
    if n.startswith(('Net-(', 'unconnected-(')):
        head, rest = n.split('(', 1)
        return head + '(' + rest.replace('/', '{slash}')
    return n

r = ET.parse(NET).getroot()
open(OUT, 'w').write('(kicad_pcb (version 20260206) (generator "pcbnew") (generator_version "10.0"))\n')
b = pcbnew.LoadBoard(OUT)
_cache = {}
def load_fp(name):
    if name not in _cache: _cache[name] = pcbnew.FootprintLoad(LIB, name)
    return pcbnew.Cast_to_FOOTPRINT(_cache[name].Duplicate(False))   # fresh UUIDs for footprint and pads
b.SetCopperLayerCount(4)
pinnet = {}
for n in r.iter('net'):
    ni = pcbnew.NETINFO_ITEM(b, esc(n.get('name'))); b.Add(ni)
    for x in n.iter('node'): pinnet[(x.get('ref'), x.get('pin'))] = ni
FP = {}
for c in r.iter('comp'):
    ref = c.get('ref'); name = c.findtext('footprint').split(':')[1]
    fp = load_fp(name)
    fp.SetFPID(pcbnew.LIB_ID('pushbroom', name))
    fp.SetReference(ref); fp.SetValue(c.findtext('value'))
    fp.SetPath(pcbnew.KIID_PATH(c.find('sheetpath').get('tstamps') + c.findtext('tstamps').split()[0]))
    props = {p.get('name'): p.get('value') for p in c.findall('property')}
    fp.SetSheetname(props.get('Sheetname', '')); fp.SetSheetfile(props.get('Sheetfile', ''))
    flds = {f.get('name'): (f.text or '') for f in c.iter('field')}
    fp.SetField('Datasheet', flds.get('Datasheet', '')); fp.SetField('Description', flds.get('Description', ''))
    fp.SetExcludedFromBOM('exclude_from_bom' in props)
    for p in fp.Pads():
        ni = pinnet.get((ref, p.GetNumber()))
        if ni: p.SetNet(ni)
    b.Add(fp); FP[ref] = fp

# ---------------------------------------------------------------- helpers
placed = set()
def crt(fp):
    bb = fp.GetCourtyard(pcbnew.F_CrtYd if not fp.IsFlipped() else pcbnew.B_CrtYd).BBox()
    return bb
def pad_vec(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            d = p.GetPosition() - fp.GetPosition(); return ToMM(d.x), ToMM(d.y)
def place(ref, x, y, rot=0, bottom=False):
    fp = FP[ref]
    fp.SetOrientationDegrees(rot); fp.SetPosition(V(x, y))
    if bottom and not fp.IsFlipped(): fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    placed.add(ref)
def place_facing(ref, x, y, pad, direction):
    """rotate so that pad points in direction ('N','S','E','W') from the footprint centre"""
    want = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[direction]
    best = None
    for rot in (0, 90, 180, 270):
        place(ref, 0, 0, rot); dx, dy = pad_vec(FP[ref], pad)
        score = dx * want[0] + dy * want[1]
        if best is None or score > best[0]: best = (score, rot)
    place(ref, x, y, best[1])
def size(ref, rot):
    fp = FP[ref]; fp.SetOrientationDegrees(rot); fp.SetPosition(V(0, 0))
    bb = crt(fp); return ToMM(bb.GetWidth()), ToMM(bb.GetHeight()), ToMM(bb.GetCenter().x), ToMM(bb.GetCenter().y)
def place_box(ref, rot, x1, y1):
    w, h, ox, oy = size(ref, rot); place(ref, x1 + w / 2 - ox, y1 + h / 2 - oy, rot); return w, h
def pack(items, x1, y1, x2, y2, gap=0.3, name=''):
    """shelf packing of (ref, rot) into a rectangle, in order"""
    cx, cy, shelf = x1, y1, 0
    for ref, rot in items:
        w, h, ox, oy = size(ref, rot)
        if cx + w > x2 + 1e-6:
            cx, cy, shelf = x1, cy + shelf + gap, 0
        place(ref, cx + w / 2 - ox, cy + h / 2 - oy, rot)
        cx += w + gap; shelf = max(shelf, h)
    if cy + shelf > y2 + 1e-6: print(f'  pack {name}: overflow by {cy + shelf - y2:.2f} mm')

# ---------------------------------------------------------------- focal plane board
FX, FY, FW = 40.0, 40.0, 182.0
PITCH, CH_W = 2.54, 20.32
X0 = FX + (FW - 127 * 1.27) / 2            # first pixel column
# Pixel cell, one group = 4 pixels of one row and one ADG1212. Template in row A coordinates:
# u along the line from the first column of the group, v outward from the diode row (north for row A).
# Row B is the point reflection of row A about the group centre, so both rows route identically.
CELL = {
    'D': [(r * PITCH, 0.0) for r in range(4)],
    'Q': [(0.0, 3.77), (2.54, 7.82), (5.08, 3.77), (7.62, 7.82)],      # two bands, SOT-23 is wider than the pitch
    'R': [(0.0, 7.82), (-0.4, 12.48), (5.08, 7.82), (7.6, 12.48)],
    'U': (3.81, 12.48),          # ADG1212, VDD pin away from the diodes, S1/S4 face the diodes
    'C': (3.81, 16.4),           # its 100 nF, beyond the VDD via
}
GROUP_SPAN = 3 * PITCH
OUTER = 17.2                     # outermost courtyard of the cell, from the diode row
MUXBAND = 8.2                    # In2 address bus taps, muxes and their capacitors
STRIP = 14.4                     # north strip: J2 on the bottom in the middle, power and buffer blocks beside it
NORTH_EDGE = OUTER + 0.3 + MUXBAND + STRIP
YA = FY + NORTH_EDGE
YB = YA + 3.45                   # row B body; dies 3.81 mm apart (0.18 mm die offset each)
FH = NORTH_EDGE + 3.45 + OUTER + 1.0

def cell_xy(row, xg, u, v):
    """template (u, v) -> board (x, y) for a group whose first column is at xg"""
    if row == 'A': return xg + u, YA - v
    return xg + GROUP_SPAN - u, YB + v

# role of the 4 positions in a group: row A position p has role p, row B position p has role 3 - p
for c in range(1, 9):
    xc = X0 + (c - 1) * CH_W
    for row, first, ufirst in (('A', 1, 1), ('B', 9, 3)):
        out, inn = ('N', 'S') if row == 'A' else ('S', 'N')
        for g in range(2):
            xg = xc + (0 if row == 'A' else 1.27) + g * 4 * PITCH
            for pos in range(4):
                k = first + g * 4 + pos
                role = pos if row == 'A' else 3 - pos
                place_facing(f'D{c}{k:02d}', *cell_xy(row, xg, *CELL['D'][role]), '1', out)   # cathode outward
                place_facing(f'Q{c}{k:02d}', *cell_xy(row, xg, *CELL['Q'][role]), '3', inn)   # gate towards the diode
                place_facing(f'R{c}{k:02d}', *cell_xy(row, xg, *CELL['R'][role]), '1', inn)   # PIX end inward
            u = ufirst + g
            place_facing(f'U{c}{u:02d}', *cell_xy(row, xg, *CELL['U']), '11', out)
            place_facing(f'C{c}{u:02d}', *cell_xy(row, xg, *CELL['C']), '1', 'W' if row == 'A' else 'E')
    ym = YA - 22.2                # south pads 2.1 mm clear of the switch capacitors for the In2 address bus taps
    place(f'U{c}05', xc + 8.89, ym, 0)
    place(f'C{c}05', xc + 8.89 - 5.0, ym - 2.8, 180)   # 100 nF above the left fan, 10V5_SW pad towards the mux
    place(f'C{c}06', xc + 8.89 + 5.0, ym - 2.8, 0)     # 1 uF above the right fan

# blocks in the gaps of the mux band (between channels), 10.5 x 7.8 mm each
# north strip, top side: power and buffer blocks left and right of J2 (J2 sits on the bottom in the middle,
# no through-vias may come up under its pads)
STRIP_Y2 = YA - (OUTER + 0.3 + MUXBAND) - 0.3
STRIP_Y1 = FY + 0.6
J2_X1, J2_X2 = FX + FW / 2 - 21.5, FX + FW / 2 + 21.5
LDO = lambda u, cin, cnr, cff, cout, r1, r2, tp: [(u, 0), (cin, 90), (cout, 90), (cnr, 90), (cff, 90), (r1, 90), (r2, 90), (tp, 0)]
left = [('C1 block', [('C1', 0), ('TP1', 0), ('TP6', 0)], 11.0),
        ('U1 5V_PIX', LDO('U1', 'C10', 'C12', 'C11', 'C13', 'R16', 'R17', 'TP2'), 11.0),
        ('U3 10V5_SW', LDO('U3', 'C18', 'C20', 'C19', 'C21', 'R20', 'R21', 'TP4'), 11.0),
        ('VRST', [('RV1', 0), ('U4', 0), ('R3', 90), ('R4', 90), ('R5', 90), ('C3', 90), ('C4', 90), ('C2', 90), ('TP5', 0)], 12.0),
        ('U901 buffers 1-4', [('U901', 0), ('R901', 90), ('R902', 90), ('R903', 90), ('R904', 90), ('C911', 90), ('C912', 90)], 11.0)]
right = [('U902 buffers 5-8', [('U902', 0), ('R905', 90), ('R906', 90), ('R907', 90), ('R908', 90), ('C921', 90), ('C922', 90)], 11.0),
         ('U2 5V_A', LDO('U2', 'C14', 'C16', 'C15', 'C17', 'R18', 'R19', 'TP3'), 11.0),
         ('ribbon R', [(f'R{n}', 90) for n in range(6, 16)], 16.0)]
x = J2_X1 - 0.5
for name, items, w in reversed(left):
    pack(items, x - w, STRIP_Y1, x, STRIP_Y2, name=name); x -= w + 1.2      # 1.2 mm between blocks for the routes
x = J2_X2 + 0.5
for name, items, w in right:
    pack(items, x, STRIP_Y1, x + w, STRIP_Y2, name=name); x += w + 1.2
# end strips: input protection left, ribbon resistors right
pack([('D1', 90), ('F1', 90), ('D2', 90)], FX + 1.0, FY + 9.0, X0 - 2.2, FY + FH - 9.0, name='left strip')
pack([('TP7', 0)], X0 + 127 * 1.27 + 2.2, FY + 9.0, FX + FW - 1.0, FY + FH - 9.0, name='right strip')
# bottom side: 12 V terminal and ribbon header, cable leaves to the back of the camera
place('J1', FX + 4.6, FY + FH / 2, 90, bottom=True)
place('JP1', X0 - 3.6, YB + 4.0, 90)          # next to the west link of the VDD_SW plane (In2)
place('J2', FX + FW / 2, (STRIP_Y1 + STRIP_Y2) / 2, 90, bottom=True)

# ---------------------------------------------------------------- controller board
# connection-aware placement in ctrl_place.py (analog west, digital middle, power and WiFi east)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ctrl_place
CX, CY = FX + 10.0, FY + FH + 3.0
CW, CHt = ctrl_place.place_controller(b, FP, CX, CY)
placed |= ctrl_place.PLACED

# no silkscreen references in the pixel channels: 600 labels on the sensor face, and white ink next
# to the photodiodes scatters light. References stay on the fab layer.
for ref, fp in FP.items():
    if '/CH' in fp.GetSheetname() or fp.GetSheetname().startswith('CH'):
        fp.Reference().SetVisible(False)
missing = sorted(set(FP) - placed)
print('not placed:', missing)
print(f'focal board {FW} x {FH:.2f} mm, controller {CW} x {CHt} mm')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'geom.py'), 'w').write(
    f'FX,FY,FW,FH={FX},{FY},{FW},{FH}\nCX,CY,CW,CHt={CX},{CY},{CW},{CHt}\nYA,YB,X0={YA},{YB},{X0}\n')
b.BuildConnectivity()
pcbnew.SaveBoard(OUT, b)
