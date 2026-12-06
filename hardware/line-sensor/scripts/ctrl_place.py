# Controller board placement. Local coordinates in mm from the top left corner of the controller,
# x to the east, y to the south. Zones: analog left, digital middle, power and WiFi right.
import pcbnew
from pcbnew import VECTOR2I_MM as V, ToMM

W, H = 90.0, 46.0
PLACED = set()          # references placed by place_controller


def place_controller(b, FP, CX, CY):
    def place(ref, x, y, rot=0):
        fp = FP[ref]; fp.SetOrientationDegrees(rot); fp.SetPosition(V(CX + x, CY + y)); PLACED.add(ref)

    def pad(ref, num):
        for p in FP[ref].Pads():
            if p.GetNumber() == str(num):
                q = p.GetPosition(); return ToMM(q.x) - CX, ToMM(q.y) - CY
        raise KeyError((ref, num))

    ROT = {'W': 0, 'S': 90, 'E': 180, 'N': 270}          # direction of pad 1 from the part centre

    def two(ref, x, y, p1):
        """2-pad part (0603, 1206, ...) centred at x, y with pad 1 towards p1 (N, S, E, W)"""
        place(ref, x, y, ROT[p1])

    # ------------------------------------------------------------ analog zone (west)
    # ribbon header, rotated so the digital pins (17..22) lie north and the channel column faces east
    place('J1401', 7.2, 23.0, 180)
    chy = [pad('J1401', 2 * k - 1)[1] for k in range(1, 9)]          # CH1..CH8 pin y
    for k in range(8):                                                # 100k pulldowns beside the pins
        two(f'R{1406 + k}', 15.6, chy[k], 'W')
    # top level mux: channel inputs west (S1 = CH8 at the top, see adc sheet), address north,
    # D and VDD south, test inputs east
    MX, MY = 28.6, (chy[0] + chy[7]) / 2 - 1.27
    place('U1101', MX, MY, 180)
    two('C1101', 32.6, 31.7, 'N'); two('C1102', 34.2, 31.7, 'N')     # VDD (pin 31, south east)
    place('U1102', MX + 1.2, MY + 5.55, 270)                           # IN+ straight below D
    two('C1104', MX + 2.15, MY + 9.2, 'N')                             # V+ (pin 5)
    two('R1101', 33.6, 34.0, 'W')
    two('C1103', 35.9, 34.78, 'N')
    place('U1103', 38.7, 34.0, 0)                                      # AINP (pin 3) on the RC line
    place('C1107', 39.4, 30.55, 0)                                     # 47 uF, pad 1 just above REFIN
    two('C1106', 42.6, 31.9, 'S')                                      # DVDD (pin 10)
    # REF6050 rotated so its south row (OUT_S, OUT_F, GND_F, GND_S) ends 0.2 mm above C1107: OUT pins over pad 1,
    # GND pins next to pad 2. VIN and FILT on the north row towards the 5V3_REF LDO.
    place('U1104', 38.6, 25.6, 270)
    two('C1109', 36.0, 24.0, 'N')                                      # FILT (pin 4, north west), west of the REF
    two('C1108', 41.95, 23.8, 'W')                                     # VIN (pins 1 to 3)
    two('R1102', 32.6, 24.2, 'N'); two('R1103', 34.2, 24.2, 'S'); two('C1110', 34.2, 21.0, 'S')
    # 3.3 V analog LDO below the ADC
    two('C1105', 35.8, 31.7, 'S')                                      # ADC AVDD (pin 2), 1.7 mm of track
    place('U1005', 39.6, 38.6, 180)
    two('C1023', 34.6, 39.6, 'N')
    two('C1022', 42.6, 38.6, 'N')
    # test inputs on the south edge
    place('J1102', 25.4, 42.5, 270)
    place('J1101', 40.2, H - 2.1, 270)
    two('R1104', 35.0, 43.4, 'N')
    # 4.7k series resistors of the spare inputs (docs/protection.md) in the block west of the ADC driver,
    # between the pulldown column and U1102 (R1104 for the SMA input sits at the SMA)
    for r, (x, y) in zip(('R1105', 'R1106', 'R1107', 'R1108', 'R1109'),
                         ((26.0, 36.0), (26.0, 38.3), (22.6, 36.0), (22.6, 38.3), (19.2, 36.0))):
        two(r, x, y, 'W')
    # analog LDOs along the north edge, IN on the east side, OUT on the west side
    def ldo(u, cin, cnr, cff, cout, r1, r2, x, y=2.6):
        place(u, x, y, 0)
        two(cin, x + 5.3, y, 'N'); two(cout, x - 4.45, y, 'N')    # room for the EN-IN strap vias
        two(cff, x - 2.55, y + 3.4, 'N'); two(r1, x - 0.85, y + 3.4, 'N')
        two(r2, x + 0.85, y + 3.4, 'S'); two(cnr, x + 2.55, y + 3.4, 'N')
    ldo('U1004', 'C1018', 'C1021', 'C1019', 'C1020', 'R1007', 'R1008', 26.55)     # C_10V5 for the mux
    ldo('U1003', 'C1014', 'C1017', 'C1015', 'C1016', 'R1005', 'R1006', 38.7)     # C_5V3REF
    ldo('U1002', 'C1010', 'C1013', 'C1011', 'C1012', 'R1003', 'R1004', 50.85)     # C_5VA

    # ------------------------------------------------------------ digital zone (middle)
    RX, RY = 51.0, 26.5
    place('U1201', RX, RY, 0)
    place('U1202', 46.6, 17.2, 90)                                     # flash: SS, SD1, SD2 row faces the RP2040
    place('Y1201', 48.4, 35.0, 0)
    place('J1202', 63.0, 3.675, 180)                                   # USB-C, opening at the north edge
    place('J1203', 63.0, 29.6, 180)                                    # GPIO header beside the GPIO side
    place('J1402', 63.0, 42.6, 270)
    place('J1201', 53.6, 41.5, 0)
    place('S1201', 47.2, 43.6, 0)
    place('S1202', 37.4, 12.6, 0)
    for k, r in enumerate(['R1401', 'R1402', 'R1403', 'R1404', 'R1405']):
        two(r, 40.6, 15.3 + 1.55 * k, 'E')              # pad 1 (RP2040 side) east, ribbon side west
    # decoupling at the pins
    two('C1202', 45.8, 22.2, 'S')        # pin 1
    two('C1209', 45.6, 31.6, 'N')        # pin 10
    two('R1204', 51.4, 33.3, 'S')        # XOUT
    two('C1208', 52.98, 32.3, 'N')        # pin 22
    two('C1212', 54.56, 32.3, 'N')        # pin 23
    two('C1206', 56.14, 32.3, 'N')        # pin 33
    two('C1214', 45.2, 35.4, 'N')
    two('C1215', 53.2, 35.45, 'N')
    two('C1207', 56.0, 22.2, 'S')        # pin 42
    two('C1203', 53.8, 20.0, 'S')        # pin 43
    two('C1201', 55.4, 18.6, 'S')        # pin 44
    two('C1210', 57.6, 19.6, 'S')        # pin 45
    two('C1204', 51.25, 20.5, 'S')       # pin 48 (3V3 via under the chip), clear of the QSPI lines
    two('C1205', 51.25, 17.4, 'S')       # pin 49
    two('C1211', 53.8, 15.8, 'S')        # DVDD, fed from pin 45 east of the USB lines
    two('C1213', 44.3, 12.3, 'N')        # flash VCC (pin 8, north west corner), 3V3 pad north beside R1206
    two('R1201', 49.3, 39.6, 'N')
    two('R1202', 62.2, 11.0, 'N')
    two('R1203', 63.8, 11.0, 'N')
    two('R1207', 65.4, 11.0, 'N')
    two('R1208', 60.6, 11.0, 'N')
    two('R1205', 41.2, 12.2, 'S')        # QSPI_SS to the boot button
    two('R1206', 42.75, 12.2, 'N')       # QSPI_SS pull-up
    place('U1203', 65.3, 16.6, 90)        # USB ESD below the USB series resistors and clear of the VBUS bar, D- (6, 1) west column, D+ (4, 3) east
    two('R1209', 60.2, 19.4, 'N')         # status LED in the strip above the GPIO header
    two('D1201', 61.8, 19.4, 'N')
    two('F1201', 64.6, 19.7, 'W')         # PTC in the 3V3 pin of the GPIO header
    # turntable 1k series resistors and the MOT_EN pull-up east of the GPIO header
    two('R1414', 70.45, 33.4, 'W'); two('R1415', 73.55, 33.4, 'W')
    two('R1416', 70.45, 34.95, 'W'); two('R1417', 73.55, 34.95, 'W')

    # ------------------------------------------------------------ power entry and buck (north east)
    place('J1001', 83.4, 4.6, 0)
    place('D1001', 81.8, 11.2, 180)
    place('F1001', 87.4, 13.0, 270)
    place('C1001', 72.2, 5.0, 90)
    place('D1002', 72.2, 12.0, 0)
    place('U1001', 76.6, 17.0, 0)
    two('C1004', 74.45, 17.5, 'N')                                    # 100 nF right at VIN / GND
    two('C1002', 72.4, 17.5, 'N'); two('C1003', 70.0, 17.5, 'N')
    place('L1001', 77.6, 21.6, 270)                                   # SW pad north
    two('C1006', 79.0, 17.0, 'N')                                     # BST to SW
    two('C1005', 81.4, 17.4, 'N')                                     # SS
    two('R1002', 75.6, 14.7, 'E'); two('R1001', 79.4, 14.7, 'E')
    two('C1007', 81.25, 22.4, 'N'); two('C1008', 83.65, 22.4, 'N'); two('C1009', 83.6, 18.4, 'N')

    # ------------------------------------------------------------ WiFi (south east), antenna over the east edge
    place('U1301', W - 7.2, H - 10.3, 270)
    two('C1301', 86.05, 22.4, 'S'); two('C1302', 88.45, 22.4, 'S')     # 3V3 pads towards pin 1
    two('C1303', 85.6, 18.4, 'N')
    two('R1301', 74.2, 27.6, 'S'); two('C1304', 72.6, 27.6, 'N')
    two('R1303', 72.6, 30.8, 'S'); two('R1304', 74.2, 30.8, 'S'); two('R1302', 70.2, 30.8, 'N')

    # ------------------------------------------------------------ test points, mounting holes
    place('T1004', 26.55, 9.2); place('T1003', 38.7, 9.2); place('T1002', 50.85, 9.2); place('T1005', 46.3, 39.1)
    place('T1001', 72.4, 22.6); place('T1006', 17.6, 9.7); place('T1007', 72.2, 37.2); place('T1201', 60.0, 14.8)
    return W, H
