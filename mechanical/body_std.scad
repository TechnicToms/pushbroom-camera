// Body standard of the pushbroom camera (docs/mechanics.md). Shared numbers of every body part.
//
// Coordinates: origin on the optical axis in the outer face of the front wall, which is also the back face of the
// lens plate. +z points to the scene, +y is up along the pixel line, +x is to the right seen from the front.
// The body lies in z < 0.
//
// The focal plane board is fixed on four pillars of the back wall, focus moves the lens (DIY lens in a threaded tube
// in plate 2, docs/optics.md). The board position comes from the ray trace sim/lens_trace.py.
//
// Units mm.

BODY_X    = [-47, 47];     // outer outline across the line (scan direction)
BODY_Y    = [-97, 97];     // outer outline along the line
BODY_R    = 1.5;           // outer edge radius of the walls

PANEL_T   = 3;             // flat shell panels (sides, top, bottom), they overlap the skirts of front and back wall
PANEL_CLR = 0.2;

FW_T      = 6;             // front wall thickness
BW_T      = 6;             // back wall thickness
SKIRT_L   = 12;            // skirt on the inner side of front and back wall, the panels slide over it
SKIRT_W   = 4;
SKIRT_O   = PANEL_T + PANEL_CLR;   // inset of the skirt outer face
// panel screw positions, [edge, position along the edge]. Edges: 0 top, 1 bottom, 2 right (+x), 3 left (-x).
// The top pair stays left of the cable slot in the back wall, the side pairs stay clear of the ribbon plug at y = 0.
PANEL_SCREWS = [[0, -30], [0, -5], [1, -30], [1, 25], [2, -60], [2, 60], [3, -60], [3, 60]];
BASE_X    = [-16, 16];     // base blocks in the bottom of both walls, two M4 inserts each
BASE_H    = 14;
BASE_Z    = [20, 18];      // block depth, front wall (behind its outer face) and back wall (in front of its inner face)
BASE_INS_X = [BASE_X[0] + 6, BASE_X[1] - 6];
PANEL_GAP = 0.2;           // panel length clearance at each wall

// heat-set inserts (hole diameter, hole depth)
INS_M3    = [4.0, 7];
INS_M4    = [5.6, 10];

// focal plane board (hardware/line-sensor). KiCad (u, v) maps to body (x, y) = (81.825 - v, 131.0 - u), the
// pixel line (centre between rows A and B) lies on the optical axis, channel 1 at the top, the board front faces +z.
BOARD_X     = [-19.925, 41.825];
BOARD_Y     = [-91, 91];
BOARD_T     = 1.6;
PD_H        = 0.85;   // photodiode package height, the focal plane is taken at the package top
BOARD_HOLES = [[-15.925, 87], [37.825, 87], [-15.925, -87], [37.825, -87]];  // M3
PIXEL_ROWS  = [1.725, -1.725];   // x of row A and row B
LINE_LEN    = 162.6;

// Focal plane, fixed. sim/lens_trace.py puts the best flat focus of the DIY lens at f/11 168.9 mm behind the flat
// lens face, with the focus tube at its infinity position (tube rear face at z = -3, lens_tube.scad) that is z = -167.4.
FP_Z        = -167.4;
BOARD_GAP   = 28;     // board back to back wall inner face, room for the ribbon plug on J2 (20 mm) and its bend
Z_BOARD_BACK = FP_Z - PD_H - BOARD_T;
BODY_L      = round(-(Z_BOARD_BACK - BOARD_GAP) + BW_T);   // outer depth, front wall face to back wall face (204)
BASE_INS_Z  = [-(FW_T + BASE_Z[0]) / 2, -BODY_L + BW_T + BASE_Z[1] / 2];   // z of the M4 inserts, front and back

// 2D outline of the body cross-section, shrunk by inset
module body_outline(inset = 0) {
    r = max(BODY_R - inset, 0.01);
    translate([BODY_X[0] + inset, BODY_Y[0] + inset])
        offset(r = r) offset(delta = -r)
            square([BODY_X[1] - BODY_X[0] - 2 * inset, BODY_Y[1] - BODY_Y[0] - 2 * inset]);
}

// local frame on the skirt outer face of an edge, local +z points into the body
module on_edge(e, s, z) {
    if (e == 0) translate([s, BODY_Y[1] - SKIRT_O, z]) rotate([90, 0, 0]) children();
    if (e == 1) translate([s, BODY_Y[0] + SKIRT_O, z]) rotate([-90, 0, 0]) children();
    if (e == 2) translate([BODY_X[1] - SKIRT_O, s, z]) rotate([0, -90, 0]) children();
    if (e == 3) translate([BODY_X[0] + SKIRT_O, s, z]) rotate([0, 90, 0]) children();
}

// skirt from z0 to z1 with the bosses of the panel inserts, and the matching insert holes
module skirt(z0, z1) {
    translate([0, 0, z0 - 0.01]) linear_extrude(z1 - z0 + 0.02) difference() { body_outline(SKIRT_O); body_outline(SKIRT_O + SKIRT_W); }
    for (p = PANEL_SCREWS) on_edge(p[0], p[1], (z0 + z1) / 2) cylinder(d = 9, h = INS_M3[1] + 0.5);
}
module skirt_holes(z0, z1) {
    for (p = PANEL_SCREWS) on_edge(p[0], p[1], (z0 + z1) / 2) translate([0, 0, -1]) cylinder(d = INS_M3[0], h = INS_M3[1] + 1);
}

// Opened on its own, the file shows what its numbers describe: the body envelope (outer outline at the front, panel
// thickness as a ghost) and the board at the focal plane. A part file sets PART before including this one, so the
// preview stays out of its model.
if (is_undef(PART)) {
    echo(BODY_L = BODY_L, Z_BOARD_BACK = Z_BOARD_BACK);
    color([0.5, 0.6, 0.7, 0.25]) translate([0, 0, -BODY_L]) linear_extrude(BODY_L)
        difference() { body_outline(); body_outline(PANEL_T); }
    translate([0, 0, Z_BOARD_BACK]) {
        color("DarkGreen") translate([BOARD_X[0], BOARD_Y[0], 0])
            cube([BOARD_X[1] - BOARD_X[0], BOARD_Y[1] - BOARD_Y[0], BOARD_T]);
        color("Black") for (x = PIXEL_ROWS) translate([x - 0.6, -LINE_LEN / 2, BOARD_T]) cube([1.2, LINE_LEN, PD_H]);
    }
    color("Red") translate([0, 0, -BODY_L]) cylinder(d = 1, h = BODY_L + 20, $fn = 12);   // optical axis
}
