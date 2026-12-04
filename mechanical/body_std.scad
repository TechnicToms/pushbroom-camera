// Body standard of the pushbroom camera (docs/mechanics.md). Shared numbers of every body part.
//
// Coordinates: origin on the optical axis in the outer face of the front wall, which is also the back face of the
// lens plate. +z points to the scene, +y is up along the pixel line, +x is to the right seen from the front.
// The body lies in z < 0.
//
// The body is a box, not a wedge. The focal plane carriage has to come within 33.5 mm of the front wall (infinity
// focus of an M42 lens), so the full 182 mm tall focal plane board must fit right behind the wall.
//
// Units mm.

BODY_X    = [-65.5, 47];   // outer outline across the line (scan direction), asymmetric because of the rail on -x
BODY_Y    = [-97, 97];     // outer outline along the line
BODY_L    = 250;           // outer depth, front wall face to back wall face
BODY_R    = 1.5;           // outer edge radius of the walls

PANEL_T   = 3;             // flat shell panels (sides, top, bottom), they overlap the skirts of front and back wall
PANEL_CLR = 0.2;

FW_T      = 6;             // front wall thickness
SKIRT_L   = 12;            // skirt behind the wall, the panels slide over it
SKIRT_W   = 4;

// heat-set inserts (hole diameter, hole depth)
INS_M3    = [4.0, 7];
INS_M4    = [5.6, 10];

// rail: 2020 aluminium extrusion along z on the -x side at mid height, MGN12 linear guide on its +x face.
// The guide stays outside the 29 mm radius of the wall opening, so a lens rear cell that fits through the opening
// cannot hit it. The block rides beside the board edge, 5 mm from it, and sits BLOCK_DZ behind the focal plane, so the
// carriage flange stays behind the board. Focus range needed: z = -33.5 (M42 at infinity) to about -186 (180 mm lens
// at 2 m), the guide allows FOCUS_RANGE.
RAIL      = 20;
RAIL_C    = [-48, 0];      // centre of the extrusion
MGN_W     = 12;            // MGN12 rail width and height
MGN_H     = 8;
MGN_Z     = [-12, -242];   // guide from just behind the wall, 230 mm long (cut to length)
MGN_BLOCK = [27, 45.4, 13];// MGN12H block width, length, height above the rail foot
MGN_HOLES = [20, 20];      // MGN12H M3 holes, across (y) and along (z)
BLOCK_DZ  = 23;            // block centre behind the focal plane, puts the front block screws below the carriage plate
FOCUS_RANGE = [MGN_Z[0] - MGN_BLOCK[1] / 2 + BLOCK_DZ, MGN_Z[1] + MGN_BLOCK[1] / 2 + BLOCK_DZ];  // focal plane z
FOCUS_STOP  = -30;         // front stop of the focus drive, keeps the board behind the front wall skirt (z = -18)
FOCUS_ROD   = [-32, -28];  // Tr8x2 lead screw axis (x, y), parallel to the guide, nut on the carriage

// focal plane board (hardware/line-sensor). KiCad (u, v) maps to body (x, y) = (81.825 - v, 131.0 - u), the
// pixel line (centre between rows A and B) lies on the optical axis, channel 1 at the top, the board front faces +z.
BOARD_X     = [-19.925, 41.825];
BOARD_Y     = [-91, 91];
BOARD_T     = 1.6;
PD_H        = 0.85;   // photodiode package height, the focal plane is taken at the package top
BOARD_HOLES = [[-15.925, 87], [37.825, 87], [-15.925, -87], [37.825, -87]];  // M3
PIXEL_ROWS  = [1.725, -1.725];   // x of row A and row B
LINE_LEN    = 162.6;

// 2D outline of the body cross-section, shrunk by inset
module body_outline(inset = 0) {
    r = max(BODY_R - inset, 0.01);
    translate([BODY_X[0] + inset, BODY_Y[0] + inset])
        offset(r = r) offset(delta = -r)
            square([BODY_X[1] - BODY_X[0] - 2 * inset, BODY_Y[1] - BODY_Y[0] - 2 * inset]);
}

// Opened on its own, the file shows what its numbers describe: the body envelope (outer outline at the front, panel
// thickness as a ghost), the 2020 rail with the MGN12 guide, and the board at both ends of the focus range. A part
// file sets PART before including this one, so the preview stays out of its model.
if (is_undef(PART)) {
    color([0.5, 0.6, 0.7, 0.25]) translate([0, 0, -BODY_L]) linear_extrude(BODY_L)
        difference() { body_outline(); body_outline(PANEL_T); }
    color("Silver") translate([RAIL_C[0] - RAIL / 2, RAIL_C[1] - RAIL / 2, -BODY_L + 6]) cube([RAIL, RAIL, BODY_L - 17]);
    color("Gray") translate([RAIL_C[0] + RAIL / 2, -MGN_W / 2, MGN_Z[1]]) cube([MGN_H, MGN_W, MGN_Z[0] - MGN_Z[1]]);
    for (z = [-33.5, -186]) translate([0, 0, z - PD_H - BOARD_T]) {
        color("DarkGreen") translate([BOARD_X[0], BOARD_Y[0], 0])
            cube([BOARD_X[1] - BOARD_X[0], BOARD_Y[1] - BOARD_Y[0], BOARD_T]);
        color("Black") for (x = PIXEL_ROWS) translate([x - 0.6, -LINE_LEN / 2, BOARD_T]) cube([1.2, LINE_LEN, 0.85]);
    }
    color("Red") translate([0, 0, -BODY_L]) cylinder(d = 1, h = BODY_L + 20, $fn = 12);   // optical axis
}
