// Assembly of the body (render only, not printed). Shows the parts drawn so far with the stock parts (extrusion,
// guide, block, lead screw, board) and a dummy Helios 44-2, the focal plane at FOCUS_Z.
// The modules fixed_parts() and moving_parts() are also used by check.scad for the collision check.
// Build: mechanical/build.sh writes docs/mechanics/assembly_*.png and runs the check.

PART = "assembly";    // keeps the standards' own previews out of this view
include <body_std.scad>
use <front_wall.scad>
use <plate1_m42.scad>
use <carriage.scad>
use <slit_mask.scad>

FOCUS_Z  = -33.5;      // focal plane, M42 at infinity (collar top z = 12 minus the 45.46 mm flange distance)
PANELS   = true;       // ghost of the bottom and left panels
FRONT    = true;       // front wall, plate and lens, off to look at the carriage from the front
RAIL_Z   = [-FW_T - 5, -BODY_L + FW_T];   // extrusion between the rail seats (back wall assumed 6 mm thick)

$fn = 48;

module lens_dummy() translate([0, 0, 12]) {   // Helios 44-2: mount, focus ring, front barrel
    cylinder(d = 41, h = 6);
    translate([0, 0, 6]) cylinder(d = 60, h = 22);
    translate([0, 0, 28]) cylinder(d = 56, h = 20);
}
module extrusion() translate([RAIL_C[0] - RAIL / 2, RAIL_C[1] - RAIL / 2, RAIL_Z[1]]) cube([RAIL, RAIL, RAIL_Z[0] - RAIL_Z[1]]);
module guide() translate([RAIL_C[0] + RAIL / 2, -MGN_W / 2, MGN_Z[1]]) cube([MGN_H, MGN_W, MGN_Z[0] - MGN_Z[1]]);
module lead_screw() translate([FOCUS_ROD[0], FOCUS_ROD[1], RAIL_Z[1]]) cylinder(d = 8, h = RAIL_Z[1] > -45 ? 1 : -45 - RAIL_Z[1]);
// the block wraps the guide, drawn here only above the guide so the check does not flag the contact
module block(f) translate([RAIL_C[0] + RAIL / 2 + MGN_H + 0.5, -MGN_BLOCK[0] / 2, f - BLOCK_DZ - MGN_BLOCK[1] / 2])
    cube([MGN_BLOCK[2] - MGN_H - 0.5, MGN_BLOCK[0], MGN_BLOCK[1]]);
// board with the envelopes of its tall parts: J2 with the ribbon plug and J1 with wires on the back, C1 on the front
module board(f) translate([0, 0, f - PD_H - BOARD_T]) {
    translate([BOARD_X[0], BOARD_Y[0], 0]) cube([BOARD_X[1] - BOARD_X[0], BOARD_Y[1] - BOARD_Y[0], BOARD_T]);
    translate([27.7, -20.8, -20]) cube([41.3 - 27.7, 41.6, 20]);
    translate([4.4, 82.2, -25]) cube([17.5 - 4.4, 90.5 - 82.2, 25]);
    translate([34.1, 73.3, BOARD_T]) cube([41.2 - 34.1, 82.8 - 73.3, 5.8]);
}
module panels() difference() {
    translate([0, 0, -BODY_L]) linear_extrude(BODY_L - FW_T) body_outline();
    translate([0, 0, -BODY_L - 1]) linear_extrude(BODY_L + 2) body_outline(PANEL_T);
}
module back_wall_dummy() translate([0, 0, -BODY_L]) linear_extrude(FW_T) body_outline();
module nut(f) translate([FOCUS_ROD[0], FOCUS_ROD[1], f - BLOCK_DZ - MGN_HOLES[1] / 2 - 5 - 3.5]) {
    difference() { union() { cylinder(d = 22, h = 3.5); cylinder(d = 10.2, h = 15); } translate([0, 0, -1]) cylinder(d = 8.2, h = 17); }
}

module fixed_parts() { front_wall(); extrusion(); guide(); lead_screw(); panels(); back_wall_dummy(); }
module moving_parts(f) {
    translate([0, 0, f]) { carriage(); slit_mask(); }
    block(f); board(f); nut(f);
}

if (is_undef(CHECK)) rotate([90, 0, 0]) {   // upright for the views, body y becomes the vertical
    if (FRONT) {
        color("SteelBlue") front_wall();
        color("DimGray") plate1();
        color([0.15, 0.15, 0.15]) lens_dummy();
    }
    color("Silver") extrusion();
    color("Gray") guide();
    color("Goldenrod") lead_screw();
    color("DarkSlateGray") block(FOCUS_Z);
    color("Goldenrod") nut(FOCUS_Z);
    color("DarkGreen") board(FOCUS_Z);
    color("Black") for (x = PIXEL_ROWS) translate([x - 0.6, -LINE_LEN / 2, FOCUS_Z - PD_H]) cube([1.2, LINE_LEN, PD_H]);
    translate([0, 0, FOCUS_Z]) { color("CadetBlue") carriage(); color([0.12, 0.12, 0.12]) slit_mask(); }
    if (PANELS) color([0.3, 0.3, 0.3, 0.25]) {
        translate([BODY_X[0], BODY_Y[0], -BODY_L]) cube([BODY_X[1] - BODY_X[0], PANEL_T, BODY_L - FW_T]);
        translate([BODY_X[0], BODY_Y[0] + PANEL_T, -BODY_L]) cube([PANEL_T, BODY_Y[1] - BODY_Y[0] - 2 * PANEL_T, BODY_L - FW_T]);
    }
}
