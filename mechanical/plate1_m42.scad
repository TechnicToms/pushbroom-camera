// Lens plate 1: M42 x 1 screw mount for the first light lens. The lens screws directly into the collar on the front
// and focuses with its own ring, the carriage puts the board at the 45.46 mm flange distance (z = -33.5 in body
// coordinates). The collar is slotted, an M3 pinch screw clamps it, which holds the lens with its scales on top and
// takes up slack of the printed thread.
// Build: mechanical/build.sh, plate standard in lens_plate_std.scad, description in docs/mechanics.md.

PART = "plate1";      // keeps the standard's own preview out of this model
include <lens_plate_std.scad>

M42_D     = 42;       // M42 x 1
M42_P     = 1;
THREAD_CLR = 0.25;    // radial clearance of the printed internal thread, for MJF PA12 (±0.2 to 0.3 mm)
COLLAR_OD = 52;
COLLAR_H  = 8;        // above the front face, 12 mm of thread in total
SLOT_W    = 1.5;
LUG_X     = [24, 34]; // pinch lug, radial extent
LUG_Y     = 6;        // half width across the slot
SCREW_X   = 30;
NUT_AF    = 5.5;      // M3 nut
NUT_DEPTH = 2.6;

TOP = PLATE_T + COLLAR_H;

module plate1() {
    difference() {
        union() {
            plate_blank();
            translate([0, 0, PLATE_T - 0.01]) cylinder(d = COLLAR_OD, h = COLLAR_H + 0.01);
            translate([LUG_X[0], -LUG_Y, PLATE_T - 0.01]) cube([LUG_X[1] - LUG_X[0], 2 * LUG_Y, COLLAR_H + 0.01]);
        }
        // M42 x 1 internal thread through plate and collar, 1 mm entry chamfer at the top
        translate([0, 0, -TRAP_H - 1]) iso_thread(M42_D, M42_P, TOP + TRAP_H + 2, THREAD_CLR);
        translate([0, 0, TOP - 1]) cylinder(d1 = M42_D - 1.08 + 2 * THREAD_CLR, d2 = M42_D + 2 * THREAD_CLR + 2, h = 1.01);
        // slot through collar wall and lug, not into the plate
        translate([M42_D / 2 - 2, -SLOT_W / 2, PLATE_T]) cube([LUG_X[1] - M42_D / 2 + 3, SLOT_W, COLLAR_H + 1]);
        // pinch screw across the slot, nut trap on the -y side
        translate([SCREW_X, 0, PLATE_T + COLLAR_H / 2]) rotate([90, 0, 0]) {
            cylinder(d = 3.3, h = 2 * LUG_Y + 2, center = true);
            translate([0, 0, LUG_Y - NUT_DEPTH]) rotate([0, 0, 30]) cylinder(d = NUT_AF / cos(30) + 0.3, h = NUT_DEPTH + 1, $fn = 6);
        }
        plate_label("1  M42x1");
        translate([0, PLATE_W / 2 - 6, PLATE_T - 0.6]) linear_extrude(1)
            text("TOP", size = 4, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

plate1();
