// Slit mask over the board front. The lens throws a full 2D image onto the focal plane, the board uses only one line
// of it. The mask, black and matte, takes the rest instead of the shiny parts and white silkscreen, which would
// scatter it around the box. A 7 mm slit over both pixel rows, vanes leaning out at 20 degrees (the f/8 cone across
// the line spreads at 3.6 degrees, the 22 degree tilt of the beams to the line ends runs along the vanes) and end
// walls make it a stiff trough. Held by the two narrow-side board holes, the screws go on into the inserts of the
// back wall pillars.
// Local coordinates z = 0 at the focal plane, the part sits at FP_Z in the body. Build: mechanical/build.sh,
// docs/mechanics.md.

PART = "slit_mask";
include <body_std.scad>

LIFT    = 1.6;        // underside above the board front, parts in the array are at most 1.1 mm tall
MT      = 1.2;        // plate thickness
MX      = [-19.6, 19.3];   // stops before the first-level muxes (x = 20.8)
MY      = 85;         // half length, clear of D1, D2 and F1 at the top end
SLIT    = [7, 82.5];  // width, half length (line ends at 81.3)
VANE    = [7, 20, 1.3];   // height above the plate, lean, thickness
TAB_X   = [-19.6, -12.2];

Z_BF    = -PD_H;
Z0      = Z_BF + LIFT;
Z1      = Z0 + MT;

function vx(z) = SLIT[0] / 2 + tan(VANE[1]) * (z - Z0);   // inner face of a vane

module slit_mask() {
    top = Z1 + VANE[0];
    difference() {
        union() {
            translate([MX[0], -MY, Z0]) cube([MX[1] - MX[0], 2 * MY, MT]);
            // vanes along the slit
            for (m = [0, 1]) mirror([m, 0, 0]) rotate([90, 0, 0]) translate([0, 0, -MY])
                linear_extrude(2 * MY) polygon([[vx(Z0), Z0], [vx(Z0) + VANE[2], Z0], [vx(top) + VANE[2], top], [vx(top), top]]);
            // end walls across the trough
            for (s = [-1, 1]) translate([-vx(top) - VANE[2], s > 0 ? SLIT[1] : -SLIT[1] - MT, Z0])
                cube([2 * (vx(top) + VANE[2]), MT, top - Z0]);
            // tabs and standoffs at the narrow-side holes
            for (h = [BOARD_HOLES[0], BOARD_HOLES[2]]) {
                translate([TAB_X[0], h[1] > 0 ? MY - 1 : -BOARD_Y[1] + 0.3, Z0]) cube([TAB_X[1] - TAB_X[0], BOARD_Y[1] - 0.3 - MY + 1, MT]);
                translate([h[0], h[1], Z_BF]) cylinder(d = 7, h = Z1 - Z_BF);
            }
        }
        translate([-SLIT[0] / 2, -SLIT[1], Z0 - 1]) cube([SLIT[0], 2 * SLIT[1], MT + 2]);
        for (h = [BOARD_HOLES[0], BOARD_HOLES[2]]) translate([h[0], h[1], Z_BF - 1]) cylinder(d = 3.4, h = 10);
    }
}

slit_mask();
