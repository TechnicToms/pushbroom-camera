// Assembly view of the body (render only, not printed). Shows the parts drawn so far with the rail, the focal plane
// board at infinity focus of the M42 lens and a dummy Helios 44-2. Board position follows FOCUS_Z.
// Build: mechanical/build.sh writes docs/mechanics/assembly_*.png.

PART = "assembly";    // keeps the standards' own previews out of this view
include <body_std.scad>
use <front_wall.scad>
use <plate1_m42.scad>

FOCUS_Z  = -33.5;      // focal plane, M42 at infinity (collar top z = 12 minus the 45.46 mm flange distance)
RAIL_END = -BODY_L + 6;
PANELS   = true;       // ghost of the bottom and left panels

$fn = 64;

// upright for the views, body y becomes the vertical
rotate([90, 0, 0]) {
color("SteelBlue") front_wall();
color("DimGray") plate1();

// dummy Helios 44-2, 58 mm f/2: mount, focus ring, front barrel
color([0.15, 0.15, 0.15]) translate([0, 0, 12]) {
    cylinder(d = 41, h = 6);
    translate([0, 0, 6]) cylinder(d = 60, h = 22);
    translate([0, 0, 28]) cylinder(d = 56, h = 20);
}

// 2020 extrusion and MGN12 guide on its +x face
color("Silver") translate([RAIL_C[0] - RAIL / 2, RAIL_C[1] - RAIL / 2, RAIL_END]) cube([RAIL, RAIL, -FW_T - 5 - RAIL_END]);
color("Gray") translate([RAIL_C[0] + RAIL / 2, -MGN_W / 2, MGN_Z[1]]) cube([MGN_H, MGN_W, MGN_Z[0] - MGN_Z[1]]);
// MGN12H block beside the board edge, centred 2 mm behind the focal plane
color("DarkSlateGray") translate([RAIL_C[0] + RAIL / 2 + 3, -MGN_BLOCK[0] / 2, FOCUS_Z - 2 - MGN_BLOCK[1] / 2])
    cube([MGN_BLOCK[2] - 3, MGN_BLOCK[0], MGN_BLOCK[1]]);

// focal plane board, front face 0.85 mm behind the focal plane (photodiode height), pixel rows dark
translate([0, 0, FOCUS_Z - 0.85 - BOARD_T]) {
    color("DarkGreen") translate([BOARD_X[0], BOARD_Y[0], 0]) cube([BOARD_X[1] - BOARD_X[0], BOARD_Y[1] - BOARD_Y[0], BOARD_T]);
    color("Black") for (x = PIXEL_ROWS) translate([x - 0.6, -LINE_LEN / 2, BOARD_T]) cube([1.2, LINE_LEN, 0.85]);
}

if (PANELS) color([0.3, 0.3, 0.3, 0.25]) {
    translate([BODY_X[0], BODY_Y[0], -BODY_L]) cube([BODY_X[1] - BODY_X[0], PANEL_T, BODY_L - FW_T]);
    translate([BODY_X[0], BODY_Y[0] + PANEL_T, -BODY_L]) cube([PANEL_T, BODY_Y[1] - BODY_Y[0] - 2 * PANEL_T, BODY_L - FW_T]);
}
}
