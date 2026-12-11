// Lens plate 2: focus collar for the DIY lens (docs/optics.md). A collar on the front carries the internal focus
// thread (56 mm, 2 starts, 3 mm per turn) through collar and plate, the focus tube (lens_tube.scad) screws into it
// from the front and passes through into the opening of the front wall. A lock ring on the tube holds the focus.
// An index line on the collar reads the ticks on the tube.
// Build: mechanical/build.sh, plate standard in lens_plate_std.scad, description in docs/mechanics.md.

PART = "plate2";      // keeps the standard's own preview out of this model
include <lens_plate_std.scad>
include <diy_lens_std.scad>

module plate2() {
    difference() {
        union() {
            plate_blank();
            translate([0, 0, PLATE_T - 0.01]) cylinder(d = COLLAR_OD, h = COLLAR_TOP - PLATE_T + 0.01);
            // fillet ring at the collar foot
            translate([0, 0, PLATE_T - 0.01]) cylinder(d1 = COLLAR_OD + 4, d2 = COLLAR_OD, h = 2);
        }
        // internal focus thread through plate and collar, 1 mm entry chamfer at the top
        translate([0, 0, -1]) iso_thread(FT_D, FT_P, COLLAR_TOP + 2, THREAD_CLR, lead = FT_LEAD);
        translate([0, 0, COLLAR_TOP - 1]) cylinder(d1 = FT_D - 1.6 + 2 * THREAD_CLR, d2 = FT_D + 2 * THREAD_CLR + 2, h = 1.01);
        // index line down the collar side at the top (+y)
        translate([-0.4, COLLAR_OD / 2 - 0.6, COLLAR_TOP - 8]) cube([0.8, 2, 9]);
        // label along the bottom edge, below the collar
        translate([0, -PLATE_W / 2 + 3, PLATE_T - 0.6]) linear_extrude(1)
            text("2  DIY f175", size = 3, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

plate2();
