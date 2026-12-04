// Back wall of the body. Inside: skirt for the panels, rail seat, bearing boss of the lead screw, base block.
// Outside: the controller board on two standoffs, a hooded slot for the ribbon and the 12 V wires, the focus dial
// around the knob. Build: mechanical/build.sh, description in docs/mechanics.md.

PART = "back_wall";
include <body_std.scad>

Z_OUT     = -BODY_L;              // outer face
Z_IN      = -BODY_L + BW_T;       // inner face
RAIL_SEAT = 3;                    // U seat around the extrusion end, the end face sits on the inner face
BRG_BOSS  = [26, 2];              // bearing boss diameter and height inside, 8 mm in total for the 7 mm bearing
BRG_FIT   = 22.1;                 // press fit of the 608 in PA12
LIP_D     = 17;                   // hole behind the bearing, the washer touches only the inner ring
BASE_Z    = 18;

// controller board (hardware/line-sensor, KiCad u 49.95 to 140.05, v 104.7 to 150.8), mounted outside with its front
// facing out, ribbon header at the top, the ESP32 antenna edge flush with the +x side of the body.
// KiCad (u, v) maps to body (x, y) = (v - 103.8, CTRL_TOP - (u - 49.95)).
CTRL_TOP  = 75;
function ctrl(u, v) = [v - 103.8, CTRL_TOP - (u - 49.95)];
CTRL_SO   = 5;                    // standoff height
CTRL_HOLES = [ctrl(67.4, 108.75), ctrl(122.15, 147.25)];   // H5, H6, M3
CTRL_RESTS = [ctrl(54, 147), ctrl(136, 108.5)];           // pegs under the other two corners

SLOT      = [[4, 42], [83, 87]];  // ribbon (33 mm) and 12 V wires, x and y range
HOOD      = [[1, 45], [79, 92], 10];   // outer hood, open at the bottom, x, y range and depth
HOOD_T    = 2;

DIAL_R    = [21, 24, 26];         // tick ring around the knob (knob 40 mm), short and long ticks

module back_wall() {
    rx = [RAIL_C[0] - RAIL / 2, RAIL_C[0] + RAIL / 2];
    difference() {
        union() {
            translate([0, 0, Z_OUT]) linear_extrude(BW_T) body_outline();
            skirt(Z_IN, Z_IN + SKIRT_L);
            // U seat for the extrusion end
            for (sy = [-1, 1])
                translate([BODY_X[0] + SKIRT_O + 1, sy > 0 ? RAIL / 2 + 0.2 : -RAIL / 2 - 0.2 - RAIL_SEAT, Z_IN - 0.01])
                    cube([rx[1] - BODY_X[0] - SKIRT_O - 1, RAIL_SEAT, RAIL_SEAT + 0.01]);
            // bearing boss
            translate([FOCUS_ROD[0], FOCUS_ROD[1], Z_IN - 0.01]) cylinder(d = BRG_BOSS[0], h = BRG_BOSS[1] + 0.01);
            // base block
            translate([BASE_X[0], BODY_Y[0] + SKIRT_O, Z_IN - 0.01]) cube([BASE_X[1] - BASE_X[0], BASE_H, BASE_Z]);
            // controller standoffs and rest pegs
            for (h = CTRL_HOLES) translate([h[0], h[1], Z_OUT - CTRL_SO]) cylinder(d = 7, h = CTRL_SO + 0.01);
            for (h = CTRL_RESTS) translate([h[0], h[1], Z_OUT - CTRL_SO]) cylinder(d = 5, h = CTRL_SO + 0.01);
            // hood over the slot
            translate([HOOD[0][0], HOOD[1][0], Z_OUT - HOOD[2]]) cube([HOOD[0][1] - HOOD[0][0], HOOD[1][1] - HOOD[1][0], HOOD[2] + 0.01]);
        }
        // hood cavity, open at the bottom
        translate([HOOD[0][0] + HOOD_T, HOOD[1][0] - 1, Z_OUT - HOOD[2] + HOOD_T])
            cube([HOOD[0][1] - HOOD[0][0] - 2 * HOOD_T, HOOD[1][1] - HOOD[1][0] - HOOD_T + 1, HOOD[2] - HOOD_T + 0.02]);
        // slot through the wall
        translate([SLOT[0][0], SLOT[1][0], Z_OUT - 1]) cube([SLOT[0][1] - SLOT[0][0], SLOT[1][1] - SLOT[1][0], BW_T + 2]);
        // rail screw M5 x 12 from the outside, cap head on the outer face
        translate([RAIL_C[0], RAIL_C[1], Z_OUT - 1]) cylinder(d = 5.5, h = BW_T + 2);
        // bearing pocket from the outside, lip on the inside
        translate([FOCUS_ROD[0], FOCUS_ROD[1], Z_OUT - 1]) {
            cylinder(d = BRG_FIT, h = BRG[2] + 1);
            cylinder(d = LIP_D, h = BW_T + BRG_BOSS[1] + 2);
        }
        skirt_holes(Z_IN, Z_IN + SKIRT_L);
        // base inserts from the bottom
        for (x = [BASE_X[0] + 6, BASE_X[1] - 6])
            translate([x, BODY_Y[0] + SKIRT_O - 1, Z_IN + BASE_Z / 2]) rotate([-90, 0, 0]) cylinder(d = INS_M4[0], h = INS_M4[1] + 1);
        // controller inserts
        for (h = CTRL_HOLES) translate([h[0], h[1], Z_OUT - CTRL_SO - 1]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // focus dial, 50 ticks of 0.04 mm (2 mm per turn), long ticks every 0.2 mm, labels every quarter turn
        translate([FOCUS_ROD[0], FOCUS_ROD[1], Z_OUT - 1]) {
            for (i = [0 : 49]) rotate([0, 0, 90 - i * 7.2])
                translate([DIAL_R[0], -0.35, 0]) cube([(i % 5 == 0 ? DIAL_R[2] : DIAL_R[1]) - DIAL_R[0], 0.7, 1.6]);
            // seen from behind a clockwise turn moves the carriage back (right-hand thread, the nut travels), so the
            // readings grow clockwise, which is towards -x from the top
            for (q = [[0, "0"], [1, ".5"], [2, "1"], [3, "1.5"]]) let (a = 90 + q[0] * 90)
                translate([(DIAL_R[2] + 3.5) * cos(a), (DIAL_R[2] + 3.5) * sin(a), 0]) mirror([1, 0, 0])
                    linear_extrude(1.6) text(q[1], size = 3.2, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        }
        // labels on the outer face (read from behind, so mirrored in x)
        translate([-32, -75, Z_OUT - 1]) mirror([1, 0, 0]) linear_extrude(1.6)
            text("2 mm / turn", size = 3.5, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        translate([-10, -88, Z_OUT - 1]) mirror([1, 0, 0]) linear_extrude(1.6)
            text("PUSHBROOM 128 px", size = 4, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

back_wall();
