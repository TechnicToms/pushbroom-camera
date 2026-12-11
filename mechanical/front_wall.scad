// Front wall of the body. Carries the lens plate on its outer face (seat, light trap groove, four M3 inserts). The
// flat shell panels slide over the skirt behind the wall and are screwed into heat-set inserts. Two M4 inserts in the
// bottom take the turntable base, whose pivot lies in front of the wall.
// Build: mechanical/build.sh, description in docs/mechanics.md.

PART = "front_wall";  // keeps the plate standard's own preview out of this model
include <lens_plate_std.scad>
include <body_std.scad>

GROOVE_W   = 2.0;     // light trap groove for the plate ridge (1.6 wide, 2.0 high)
GROOVE_D   = 2.5;
PLATE_BOSS = [9, 4];  // diameter and extra depth behind the wall for the plate inserts
// The focus tube of plate 2 passes through the opening (56 mm thread in 58 mm). Below the groove the opening widens
// to 66 mm at the back face, so the beams to the line ends, which spread outwards behind the lens, pass when the lens
// is screwed out for close focus (sim/lens_trace.py checks it with these numbers).
BORE_FLARE = [3.5, 66];   // depth where the widening starts, diameter at the back face

module trap_ring(c, w) {
    difference() {
        offset(r = TRAP_R + w / 2) square(c - 2 * TRAP_R, center = true);
        offset(r = TRAP_R - w / 2) square(c - 2 * TRAP_R, center = true);
    }
}

module front_wall() {
    difference() {
        union() {
            translate([0, 0, -FW_T]) linear_extrude(FW_T) body_outline();
            skirt(-FW_T - SKIRT_L, -FW_T);
            for (sx = [-1, 1], sy = [-1, 1])
                translate([sx * HOLE_PITCH / 2, sy * HOLE_PITCH / 2, -FW_T - PLATE_BOSS[1]])
                    cylinder(d = PLATE_BOSS[0], h = PLATE_BOSS[1] + 0.01);
            // base block
            translate([BASE_X[0], BODY_Y[0] + SKIRT_O, -BASE_Z[0]])
                cube([BASE_X[1] - BASE_X[0], BASE_H, BASE_Z[0] - FW_T + 0.01]);
        }
        // light opening, 0.6 mm chamfer at the front, widening behind the groove
        translate([0, 0, -FW_T - 1]) cylinder(d = MAX_BORE, h = FW_T + 2);
        translate([0, 0, -0.6]) cylinder(d1 = MAX_BORE, d2 = MAX_BORE + 1.4, h = 0.61);
        translate([0, 0, -FW_T - 0.01]) cylinder(d1 = BORE_FLARE[1], d2 = MAX_BORE, h = FW_T - BORE_FLARE[0] + 0.01);
        // light trap groove
        translate([0, 0, -GROOVE_D]) linear_extrude(GROOVE_D + 1) trap_ring(TRAP_C, GROOVE_W);
        // plate inserts
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * HOLE_PITCH / 2, sy * HOLE_PITCH / 2, -INS_M3[1]]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
        // panel inserts, radial from the outside
        skirt_holes(-FW_T - SKIRT_L, -FW_T);
        // base inserts, from the bottom
        for (x = BASE_INS_X)
            translate([x, BODY_Y[0] + SKIRT_O - 1, BASE_INS_Z[0]]) rotate([-90, 0, 0])
                cylinder(d = INS_M4[0], h = INS_M4[1] + 1);
        // engraving, top edge of the front face
        translate([0, BODY_Y[1] - 6, -0.6]) linear_extrude(1)
            text("TOP", size = 4, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

front_wall();
