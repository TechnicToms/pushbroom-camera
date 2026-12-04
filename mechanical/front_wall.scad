// Front wall of the body. Carries the lens plate on its outer face (seat, light trap groove, four M3 inserts) and the
// front end of the rail on its back face. The flat shell panels slide over the skirt behind the wall and are screwed
// into heat-set inserts. Two M4 inserts in the bottom take the turntable base, whose pivot lies in front of the wall.
// Build: mechanical/build.sh, description in docs/mechanics.md.

PART = "front_wall";  // keeps the plate standard's own preview out of this model
include <lens_plate_std.scad>
include <body_std.scad>

GROOVE_W   = 2.0;     // light trap groove for the plate ridge (1.6 wide, 2.0 high)
GROOVE_D   = 2.5;
PLATE_BOSS = [9, 4];  // diameter and extra depth behind the wall for the plate inserts

RAIL_PAD   = 5;       // wall thickened under the rail end, the extrusion end face sits at z = -(FW_T + RAIL_PAD)
RAIL_SEAT  = 3;       // U-shaped seat around the extrusion end, stops it from turning
RAIL_CB    = [9.5, 5.5];  // counterbore of the M5 rail screw in the front face (under the plate edge)

BASE_X     = [-16, 16];   // base block in the bottom, two M4 inserts for the turntable base
BASE_H     = 14;
BASE_Z     = 24;          // depth behind the front face, stays clear of the board (z = -33.5 at the closest)

SKIRT_O    = PANEL_T + PANEL_CLR;           // inset of the skirt outer face
Z_SKIRT    = -FW_T - SKIRT_L / 2;           // height of the panel screws
// panel screw positions, [edge, position along the edge]. Edges: 0 top, 1 bottom, 2 right (+x), 3 left (-x)
PANEL_SCREWS = [[0, -30], [0, 25], [1, -30], [1, 25], [2, -60], [2, 0], [2, 60], [3, -55], [3, 55]];

// local frame on the skirt outer face of an edge, local +z points into the body
module on_edge(e, s, z) {
    if (e == 0) translate([s, BODY_Y[1] - SKIRT_O, z]) rotate([90, 0, 0]) children();
    if (e == 1) translate([s, BODY_Y[0] + SKIRT_O, z]) rotate([-90, 0, 0]) children();
    if (e == 2) translate([BODY_X[1] - SKIRT_O, s, z]) rotate([0, -90, 0]) children();
    if (e == 3) translate([BODY_X[0] + SKIRT_O, s, z]) rotate([0, 90, 0]) children();
}

module trap_ring(c, w) {
    difference() {
        offset(r = TRAP_R + w / 2) square(c - 2 * TRAP_R, center = true);
        offset(r = TRAP_R - w / 2) square(c - 2 * TRAP_R, center = true);
    }
}

module front_wall() {
    z_rail = -FW_T - RAIL_PAD;
    rx = [RAIL_C[0] - RAIL / 2, RAIL_C[0] + RAIL / 2];
    difference() {
        union() {
            translate([0, 0, -FW_T]) linear_extrude(FW_T) body_outline();
            translate([0, 0, -FW_T - SKIRT_L]) linear_extrude(SKIRT_L + 0.01)
                difference() { body_outline(SKIRT_O); body_outline(SKIRT_O + SKIRT_W); }
            for (p = PANEL_SCREWS) on_edge(p[0], p[1], Z_SKIRT) cylinder(d = 9, h = INS_M3[1] + 0.5);
            for (sx = [-1, 1], sy = [-1, 1])
                translate([sx * HOLE_PITCH / 2, sy * HOLE_PITCH / 2, -FW_T - PLATE_BOSS[1]])
                    cylinder(d = PLATE_BOSS[0], h = PLATE_BOSS[1] + 0.01);
            // rail pad from the skirt to the extrusion, then the U seat
            translate([BODY_X[0] + SKIRT_O + 1, -RAIL / 2 - RAIL_SEAT, z_rail])
                cube([rx[1] - BODY_X[0] - SKIRT_O - 1, RAIL + 2 * RAIL_SEAT, RAIL_PAD + 0.01]);
            for (sy = [-1, 1])
                translate([BODY_X[0] + SKIRT_O + 1, sy > 0 ? RAIL / 2 + 0.2 : -RAIL / 2 - 0.2 - RAIL_SEAT, z_rail - RAIL_SEAT])
                    cube([rx[1] - BODY_X[0] - SKIRT_O - 1, RAIL_SEAT, RAIL_SEAT + 0.01]);
            // base block
            translate([BASE_X[0], BODY_Y[0] + SKIRT_O, -BASE_Z])
                cube([BASE_X[1] - BASE_X[0], BASE_H, BASE_Z - FW_T + 0.01]);
        }
        // light opening, 0.6 mm chamfer at the front
        translate([0, 0, -FW_T - 1]) cylinder(d = MAX_BORE, h = FW_T + 2);
        translate([0, 0, -0.6]) cylinder(d1 = MAX_BORE, d2 = MAX_BORE + 1.4, h = 0.61);
        // light trap groove
        translate([0, 0, -GROOVE_D]) linear_extrude(GROOVE_D + 1) trap_ring(TRAP_C, GROOVE_W);
        // plate inserts
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * HOLE_PITCH / 2, sy * HOLE_PITCH / 2, -INS_M3[1]]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // rail screw M5 from the front, counterbored
        translate([RAIL_C[0], RAIL_C[1], z_rail - 1]) cylinder(d = 5.5, h = FW_T + RAIL_PAD + 2);
        translate([RAIL_C[0], RAIL_C[1], -RAIL_CB[1]]) cylinder(d = RAIL_CB[0], h = RAIL_CB[1] + 1);
        // panel inserts, radial from the outside
        for (p = PANEL_SCREWS) on_edge(p[0], p[1], Z_SKIRT) translate([0, 0, -1]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // base inserts, from the bottom
        for (x = [BASE_X[0] + 6, BASE_X[1] - 6])
            translate([x, BODY_Y[0] + SKIRT_O - 1, -(FW_T + BASE_Z) / 2]) rotate([-90, 0, 0])
                cylinder(d = INS_M4[0], h = INS_M4[1] + 1);
        // engraving, top edge of the front face
        translate([0, BODY_Y[1] - 6, -0.6]) linear_extrude(1)
            text("TOP", size = 4, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

front_wall();
