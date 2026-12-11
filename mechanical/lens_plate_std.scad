// Lens plate standard of the pushbroom camera body (docs/mechanics.md).
// Every lens sits on its own plate. The plate closes the opening in the front wall of the body and carries the
// lens on its optical axis. The focal plane is fixed, so a plate also brings the focus mechanism of its lens.
//
// Coordinates: plate centre = optical axis = origin, z = 0 is the back face (inside the body), the front face is at
// z = PLATE_T, the lens side is +z. +y is up on the camera.
//
// Units mm.

PLATE_W     = 80;      // square plate
PLATE_T     = 4;       // thickness, opaque in the near infrared as black PA12 at this thickness
PLATE_R     = 4;       // corner radius
HOLE_PITCH  = 72;      // M3 screws on a 72 mm square, into heat-set inserts in the front wall
HOLE_D      = 3.4;     // M3 clearance
TRAP_C      = 62;      // light trap ridge on the back, centre line of a 62 mm square
TRAP_W      = 1.6;     // ridge width, the front wall groove is 2.0 wide and 2.5 deep
TRAP_H      = 2.0;     // ridge height
TRAP_R      = 6;       // ridge corner radius (centre line)
MAX_BORE    = 58;      // largest opening behind the plate that the front wall allows

$fn = 96;

// the common part of every plate: outline, screw holes, light trap ridge
module plate_blank() {
    difference() {
        linear_extrude(PLATE_T)
            offset(r = PLATE_R) square(PLATE_W - 2 * PLATE_R, center = true);
        for (sx = [-1, 1], sy = [-1, 1])
            translate([sx * HOLE_PITCH / 2, sy * HOLE_PITCH / 2, -1]) cylinder(d = HOLE_D, h = PLATE_T + 2);
    }
    // ridge: light has to pass three right angles between plate and wall
    translate([0, 0, -TRAP_H]) linear_extrude(TRAP_H + 0.01)
        difference() {
            offset(r = TRAP_R + TRAP_W / 2) square(TRAP_C - 2 * TRAP_R, center = true);
            offset(r = TRAP_R - TRAP_W / 2) square(TRAP_C - 2 * TRAP_R, center = true);
        }
}

// engraved label on the front face, bottom edge
module plate_label(txt) {
    translate([0, -PLATE_W / 2 + 6, PLATE_T - 0.6])
        linear_extrude(1) text(txt, size = 4, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
}

// ISO metric thread, as the solid of the screw. Subtract it to cut an internal thread.
// The helical thread is invariant under the screw motion, so the exact solid is the planar cross-section extruded
// with a twist of 360 degrees per lead. Right hand. clr widens it radially (clearance of a printed nut), a negative
// clr shrinks a printed screw. lead = k * p gives a k-start thread with pitch p.
module iso_thread(d, p, h, clr = 0, n = 120, lead = undef) {
    L = is_undef(lead) ? p : lead;
    rmaj = d / 2 + clr;
    rmin = d / 2 - 0.5413 * p + clr;            // nut minor diameter d - 1.0825 p
    // axial profile over one pitch: tooth centred at p/2, flat p/8 at the major and p/4 at the minor diameter
    function prof(u) = let (a = abs(u - p / 2))
        a <= p / 16 ? rmaj : a >= 3 * p / 8 ? rmin
                           : rmaj - (a - p / 16) / (3 * p / 8 - p / 16) * (rmaj - rmin);
    function m(x) = x - p * floor(x / p);
    pts = [for (i = [0 : n - 1]) let (th = 360 * i / n, r = prof(m(-L * th / 360))) [r * cos(th), r * sin(th)]];
    linear_extrude(height = h, twist = -360 * h / L, slices = ceil(h / L * 72), convexity = 10) polygon(pts);
}

// Opened on its own, the file shows the blank plate with the largest opening. A part file sets PART before
// including this one, so the preview stays out of its model.
if (is_undef(PART))
    difference() {
        plate_blank();
        translate([0, 0, -TRAP_H - 1]) cylinder(d = MAX_BORE, h = PLATE_T + TRAP_H + 2);
        plate_label("STD");
    }
