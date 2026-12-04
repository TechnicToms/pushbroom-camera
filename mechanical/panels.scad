// Flat shell panels, 3 mm black PVC foam, cut by hand. Top and bottom span the full width, the sides sit between
// them. Each panel slides over the skirts of front and back wall and is screwed into their inserts. The bottom panel
// also has the clearance holes for the M4 base screws, which go through it into the base blocks of both walls.
//
// Page coordinates: each panel is seen from the outside with its front edge (front wall side) at the top.
// u from the left edge, v from the front edge, both in mm. panel_templates.py turns the PANELS echo into 1:1 paper
// templates, build.sh exports one DXF per panel (-D PANEL=n). Description in docs/mechanics.md.

PART = "panels";
include <body_std.scad>

PANEL = -1;              // -1 shows all four laid out flat, 0 to 3 exports one in page coordinates
HOLE  = [3.4, 4.5];      // clearance for M3 (panel screws) and M4 (base screws)

Z_SCREW = [-FW_T - SKIRT_L / 2, -BODY_L + BW_T + SKIRT_L / 2];   // panel screw rows at both skirts
Z_EDGE  = [-FW_T - PANEL_GAP, -BODY_L + BW_T + PANEL_GAP];       // front and back edge
X_EDGE  = [BODY_X[0] + PANEL_GAP, BODY_X[1] - PANEL_GAP];        // top and bottom, flush with the side panels
Y_EDGE  = [BODY_Y[0] + SKIRT_O, BODY_Y[1] - SKIRT_O];            // sides, between top and bottom panel

// seen from outside with the front up, page right is -x for the top, +x for the bottom, +y for the right side and
// -y for the left side
function screws(e, sgn) = [for (p = PANEL_SCREWS) if (p[0] == e) for (z = Z_SCREW) [sgn * p[1], z, HOLE[0]]];
function raw(i) =
    i == 0 ? ["top", [-X_EDGE[1], -X_EDGE[0]], screws(0, -1)] :
    i == 1 ? ["bottom", X_EDGE, concat(screws(1, 1), [for (x = BASE_INS_X, z = BASE_INS_Z) [x, z, HOLE[1]]])] :
    i == 2 ? ["right side (+x)", Y_EDGE, screws(2, 1)] :
             ["left side (-x, rail side)", [-Y_EDGE[1], -Y_EDGE[0]], screws(3, -1)];
// [name, width, length, [[u, v, diameter], ...]]
function panel(i) = let (r = raw(i))
    [r[0], r[1][1] - r[1][0], Z_EDGE[0] - Z_EDGE[1], [for (h = r[2]) [h[0] - r[1][0], Z_EDGE[0] - h[1], h[2]]]];
PANELS = [for (i = [0 : 3]) panel(i)];
echo(PANELS = PANELS);

// one panel in page coordinates (u to the right, v downwards from the front edge, so y = -v)
module panel2d(i) {
    p = PANELS[i];
    difference() {
        translate([0, -p[2]]) square([p[1], p[2]]);
        for (h = p[3]) translate([h[0], -h[1]]) circle(d = h[2], $fn = 48);
    }
}

if (PANEL >= 0) panel2d(PANEL);
else for (i = [0 : 3]) translate([[0, 125, 250, 450][i], 0]) panel2d(i);
