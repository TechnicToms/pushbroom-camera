// Assembly of the body (render only, not printed). Shows the printed parts with the stock parts (board, controller,
// lens) and the focus tube at TR (body z of the tube rear face, TR_INF is infinity focus).
// Build: mechanical/build.sh writes docs/mechanics/assembly_*.png.

PART = "assembly";    // keeps the standards' own previews out of this view
include <body_std.scad>
include <lens_plate_std.scad>
include <diy_lens_std.scad>
use <front_wall.scad>
use <plate2_diy.scad>
use <lens_tube.scad>
use <slit_mask.scad>
use <back_wall.scad>

TR       = TR_INF;     // focus tube position
PANELS   = true;       // ghost of the bottom and left panels
FRONT    = true;       // front wall, plate and lens
SECTION  = false;      // cut along the y-z plane through the axis, the -x half stays

$fn = 64;

// plano-convex lens, flat face up, tube coordinates
module lens_glass() translate([0, 0, FLAT_Z]) rotate_extrude($fn = 96)
    polygon(concat([[0, 0], [LENS_D / 2, 0]],
                   [for (i = [0 : 20]) let (r = LENS_D / 2 * (1 - i / 20)) [r, -LENS_CT + sag(r)]]));
module focus_unit() translate([0, 0, TR]) {
    color([0.2, 0.2, 0.2]) tube();
    color([0.3, 0.3, 0.3]) translate([0, 0, COLLAR_TOP - TR]) lock_ring();
    color([0.25, 0.25, 0.25]) translate([0, 0, FLAT_Z]) stop_tube(11);
    color([0.25, 0.25, 0.25]) translate([0, 0, RT_SEAT + 0.5]) retainer();
    color([0.6, 0.8, 0.95, 0.6]) lens_glass();
}
// controller board on its standoffs outside the back wall, with the ribbon header and plug
module controller() translate([0, 0, -BODY_L - 5]) {
    translate([0.9, -15.1, -1.6]) cube([46.1, 90.1, 1.6]);
    translate([3.1, 60.95, -1.6 - 18]) cube([44.8 - 3.1, 74.55 - 60.95, 18]);
}
// board with the envelopes of its tall parts: J2 with the ribbon plug and J1 with wires on the back, C1 on the front
module board() translate([0, 0, Z_BOARD_BACK]) {
    color("DarkGreen") {
        translate([BOARD_X[0], BOARD_Y[0], 0]) cube([BOARD_X[1] - BOARD_X[0], BOARD_Y[1] - BOARD_Y[0], BOARD_T]);
        translate([27.7, -20.8, -20]) cube([41.3 - 27.7, 41.6, 20]);
        translate([4.4, 82.2, -25]) cube([17.5 - 4.4, 90.5 - 82.2, 25]);
        translate([34.1, 73.3, BOARD_T]) cube([41.2 - 34.1, 82.8 - 73.3, 5.8]);
    }
    color("Black") for (x = PIXEL_ROWS) translate([x - 0.6, -LINE_LEN / 2, BOARD_T]) cube([1.2, LINE_LEN, PD_H]);
}

module scene() {
    if (FRONT) {
        color("SteelBlue") front_wall();
        color("DimGray") plate2();
        focus_unit();
    }
    color("SteelBlue") back_wall();
    color("DarkGreen") controller();
    board();
    color([0.12, 0.12, 0.12]) translate([0, 0, FP_Z]) slit_mask();
    if (PANELS) color([0.3, 0.3, 0.3, 0.25]) {
        translate([BODY_X[0], BODY_Y[0], -BODY_L + BW_T]) cube([BODY_X[1] - BODY_X[0], PANEL_T, BODY_L - FW_T - BW_T]);
        translate([BODY_X[0], BODY_Y[0] + PANEL_T, -BODY_L + BW_T]) cube([PANEL_T, BODY_Y[1] - BODY_Y[0] - 2 * PANEL_T, BODY_L - FW_T - BW_T]);
    }
}

rotate([90, 0, 0])    // upright for the views, body y becomes the vertical
    if (SECTION) intersection() { scene(); translate([-200, -200, -400]) cube([200, 400, 600]); }
    else scene();
