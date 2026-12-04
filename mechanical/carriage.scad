// Focal plane carriage. Holds the focal plane board on its four M3 holes and rides on the MGN12H block of the guide.
// A flange on the block face, a ribbed plate behind the board with windows for J1 (12 V wires out the back) and J2
// (ribbon plug), and a tab for the Tr8x2 lead screw nut of the focus drive.
// Local coordinates: x and y as the body, z = 0 at the focal plane (photodiode package top), so the part sits at
// z + FOCUS_Z in the body. Build: mechanical/build.sh, description in docs/mechanics.md.

PART = "carriage";
include <body_std.scad>

SO      = 3;          // standoff, board back to plate front (back side parts are only J1 and J2)
PL_T    = 3;          // plate
RIB     = [2.5, 9];   // ribs behind the plate, width and height
BOSS_D  = 7;
FL_T    = 6;          // flange on the block face
FL_Y    = [-40, 20];
FL_LOW  = -19;        // full height flange above this y
FL_LOW_Z = -28;       // below it, flange only up to this z (front collar reaches z = -26.5 at the front stop)
GAP_Y   = 15;         // ribs stop at |y| < GAP_Y, hex key path to the front block screws
WIN_J1  = [[3, 19], [79.5, 95]];      // window x and y ranges, open to the board edge
WIN_J2  = [[25, 45], [-23.5, 23.5]];
NUT     = [10.5, 16, 7];               // Tr8 flange nut: body hole, screw circle, tab thickness

Z_BB    = -(PD_H + BOARD_T);           // board back
Z_PF    = Z_BB - SO;                   // plate front
Z_PB    = Z_PF - PL_T;                 // plate back
X_FL    = RAIL_C[0] + RAIL / 2 + MGN_BLOCK[2];   // block face, -25
Z_BLK   = -BLOCK_DZ;                   // block centre
Z_FL    = [-TAB_DZ, Z_PF];                      // flange z range
Z_TAB   = [Z_FL[0], Z_FL[0] + NUT[2]];
PX      = [BOARD_X[0] + 0.3, BOARD_X[1] - 0.3];
PY      = [BOARD_Y[0] + 0.3, BOARD_Y[1] - 0.3];

module window(w) { translate([w[0][0], w[1][0], -100]) cube([w[0][1] - w[0][0], w[1][1] - w[1][0], 200]); }

module rib_y(x, y0, y1) { translate([x, y0, Z_PB - RIB[1]]) cube([RIB[0], y1 - y0, RIB[1] + 0.01]); }

module carriage() {
    difference() {
        union() {
            // plate behind the board
            translate([0, 0, Z_PB]) linear_extrude(PL_T)
                translate([PX[0], PY[0]]) offset(r = 2) offset(delta = -2) square([PX[1] - PX[0], PY[1] - PY[0]]);
            // standoff bosses, through the plate and 2 mm behind it
            for (h = BOARD_HOLES) translate([h[0], h[1], Z_PB - 2]) cylinder(d = BOSS_D, h = Z_BB - Z_PB + 2);
            // spine along the narrow edge and a second rib along y, both open at the block screws
            for (s = [-1, 1]) {
                rib_y(PX[0], s > 0 ? GAP_Y : -88, s > 0 ? 88 : -GAP_Y);
                rib_y(21, s > 0 ? GAP_Y : -88, s > 0 ? 88 : -GAP_Y);
            }
            // cross ribs
            for (y = [-70, -26, 26, 70]) translate([PX[0], y - RIB[0] / 2, Z_PB - RIB[1]]) cube([PX[1] - PX[0], RIB[0], RIB[1] + 0.01]);
            // flange on the block face. Below the block it only reaches down to the nut tab over the tab's own depth,
            // so the front stop collar on the lead screw passes beside it.
            translate([X_FL, FL_LOW, Z_FL[0]]) cube([FL_T, FL_Y[1] - FL_LOW, Z_FL[1] - Z_FL[0]]);
            translate([X_FL, FL_Y[0], Z_FL[0]]) cube([FL_T, FL_LOW - FL_Y[0] + 0.01, FL_LOW_Z - Z_FL[0]]);
            // gussets from the flange to the plate
            for (y = [-19, 16]) translate([0, y, 0]) rotate([90, 0, 0]) translate([0, 0, -3])
                linear_extrude(3) polygon([[X_FL + FL_T - 0.01, Z_PB + 0.01], [X_FL + FL_T + 14, Z_PB + 0.01], [X_FL + FL_T - 0.01, Z_FL[0] + 4]]);
            // lead screw nut tab
            translate([FOCUS_ROD[0] - 12, FL_Y[0], Z_TAB[0]]) cube([X_FL + FL_T - FOCUS_ROD[0] + 12, 23, NUT[2]]);
        }
        window(WIN_J1);
        window(WIN_J2);
        // board screws, M3 heat-set inserts from the board side
        for (h = BOARD_HOLES) translate([h[0], h[1], Z_BB - INS_M3[1]]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // block screws M3 x 6 (block threads are about 3.5 mm deep), heads sunk 3.2 mm into the flange from the +x side
        for (y = [-1, 1] * MGN_HOLES[0] / 2, z = [Z_BLK - MGN_HOLES[1] / 2, Z_BLK + MGN_HOLES[1] / 2])
            translate([X_FL - 1, y, z]) rotate([0, 90, 0]) {
                cylinder(d = 3.4, h = FL_T + 2);
                translate([0, 0, 1 + FL_T - 3.2]) cylinder(d = 6.5, h = 10);
            }
        // lead screw nut, body through the tab, flange screwed to the back face into M3 inserts
        translate([FOCUS_ROD[0], FOCUS_ROD[1], Z_TAB[0] - 1]) {
            cylinder(d = NUT[0], h = NUT[2] + 2);
            for (a = [45 : 90 : 315]) translate([NUT[1] / 2 * cos(a), NUT[1] / 2 * sin(a), 0])
                cylinder(d = INS_M3[0], h = min(INS_M3[1], NUT[2] - 0.8) + 1);
        }
    }
}

carriage();
