// Back wall of the body. Inside: skirt for the panels, four pillars that carry the focal plane board at the focal
// plane, base block. Outside: the controller board on two standoffs and a hooded slot for the ribbon and the 12 V
// wires. Build: mechanical/build.sh, description in docs/mechanics.md.

PART = "back_wall";
include <body_std.scad>

Z_OUT     = -BODY_L;              // outer face
Z_IN      = -BODY_L + BW_T;       // inner face
PILLAR_D  = 9;                    // board pillars, M3 heat-set insert at the top
PILLAR_FOOT = [16, 4];            // cone foot on the wall, diameter and height

// controller board (hardware/line-sensor, KiCad u 49.95 to 140.05, v 104.7 to 150.8), mounted outside with its front
// facing out, ribbon header at the top, the ESP32 antenna edge flush with the +x side of the body.
// KiCad (u, v) maps to body (x, y) = (v - 103.8, CTRL_TOP - (u - 49.95)).
CTRL_TOP  = 75;
function ctrl(u, v) = [v - 103.8, CTRL_TOP - (u - 49.95)];
CTRL_SO   = 5;                    // standoff height
CTRL_HOLES = [ctrl(67.4, 108.75), ctrl(122.15, 147.25)];   // H5, H6, M3
CTRL_RESTS = [ctrl(54, 147), ctrl(136, 108.5)];           // pegs under the other two corners

SLOT      = [[4, 42], [83, 87]];  // ribbon (33 mm) and 12 V wires, x and y range, right behind J1 on the board
HOOD      = [[1, 45], [79, 92], 10];   // outer hood, open at the bottom, x, y range and depth
HOOD_T    = 2;

module back_wall() {
    difference() {
        union() {
            translate([0, 0, Z_OUT]) linear_extrude(BW_T) body_outline();
            skirt(Z_IN, Z_IN + SKIRT_L);
            // board pillars up to the board back, with a cone foot
            for (h = BOARD_HOLES) translate([h[0], h[1], Z_IN - 0.01]) {
                cylinder(d = PILLAR_D, h = Z_BOARD_BACK - Z_IN + 0.01);
                cylinder(d1 = PILLAR_FOOT[0], d2 = PILLAR_D, h = PILLAR_FOOT[1]);
            }
            // base block
            translate([BASE_X[0], BODY_Y[0] + SKIRT_O, Z_IN - 0.01]) cube([BASE_X[1] - BASE_X[0], BASE_H, BASE_Z[1]]);
            // controller standoffs and rest pegs
            for (h = CTRL_HOLES) translate([h[0], h[1], Z_OUT - CTRL_SO]) cylinder(d = 7, h = CTRL_SO + 0.01);
            for (h = CTRL_RESTS) translate([h[0], h[1], Z_OUT - CTRL_SO]) cylinder(d = 5, h = CTRL_SO + 0.01);
            // hood over the slot
            translate([HOOD[0][0], HOOD[1][0], Z_OUT - HOOD[2]]) cube([HOOD[0][1] - HOOD[0][0], HOOD[1][1] - HOOD[1][0], HOOD[2] + 0.01]);
        }
        // board inserts
        for (h = BOARD_HOLES) translate([h[0], h[1], Z_BOARD_BACK - INS_M3[1]]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // hood cavity, open at the bottom
        translate([HOOD[0][0] + HOOD_T, HOOD[1][0] - 1, Z_OUT - HOOD[2] + HOOD_T])
            cube([HOOD[0][1] - HOOD[0][0] - 2 * HOOD_T, HOOD[1][1] - HOOD[1][0] - HOOD_T + 1, HOOD[2] - HOOD_T + 0.02]);
        // slot through the wall
        translate([SLOT[0][0], SLOT[1][0], Z_OUT - 1]) cube([SLOT[0][1] - SLOT[0][0], SLOT[1][1] - SLOT[1][0], BW_T + 2]);
        skirt_holes(Z_IN, Z_IN + SKIRT_L);
        // base inserts from the bottom
        for (x = BASE_INS_X)
            translate([x, BODY_Y[0] + SKIRT_O - 1, BASE_INS_Z[1]]) rotate([-90, 0, 0]) cylinder(d = INS_M4[0], h = INS_M4[1] + 1);
        // controller inserts
        for (h = CTRL_HOLES) translate([h[0], h[1], Z_OUT - CTRL_SO - 1]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // label on the outer face (read from behind, so mirrored in x)
        translate([-22, -88, Z_OUT - 1]) mirror([1, 0, 0]) linear_extrude(1.6)
            text("PUSHBROOM 128 px", size = 3.2, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

back_wall();
