// Focus tube of the DIY lens and its small parts (docs/optics.md, numbers in diy_lens_std.scad).
//
// tube        external focus thread, lens seat with a lip at the rear end, front section with knurl, focus ticks
//             and the thread for the retainer
// lock_ring   on the focus thread in front of the collar, holds the focus and takes out the thread play
// stop8/11/16 stop tubes, one per f-number. A sleeve from the lens face to the front with the stop 25 mm in front
//             of the lens, so a stop tube also sets the stop distance and holds the lens down. A pocket in front of
//             the stop takes an optional 25 mm IR-cut glass disc, where the beams of all pixels are narrowest.
// retainer    threaded ring that presses the stop tube onto the lens
//
// Assembly: lock ring onto the tube from the rear, lens into the tube from the front (flat side to the front), stop
// tube on top, retainer in. Then screw the tube into plate 2 from the front. To change the f-number unscrew the
// retainer and swap the stop tube, the lens stays.
// PIECE selects the part for build.sh, "all" shows them side by side. Tube coordinates, z = 0 in the tube rear face.

PART = "lens_tube";
include <lens_plate_std.scad>
include <diy_lens_std.scad>

PIECE  = "all";
KNURL  = 48;
TICKS  = 12;          // focus ticks around the front section, 0.25 mm each, long one every turn (3 mm)
ST_OD  = LENS_BORE - 0.5;   // stop tube outer diameter
ST_ID  = 2 * CLEAR_R;       // and inner, its rim covers the lens edge like the lip
ST_TOP = RT_SEAT + 0.5;
STOP_T = 1.2;               // stop plate behind the stop plane, knife edge chamfered at 45 degrees towards the lens
FILTER = [25.4, 1.2];       // pocket in front of the stop for an optional 25 mm IR-cut glass disc, diameter and depth

module tube() {
    difference() {
        union() {
            iso_thread(FT_D, FT_P, FT_LEN + 0.01, -THREAD_CLR, lead = FT_LEAD);
            translate([0, 0, FRONT[0]]) cylinder(d = FRONT_OD, h = FRONT[1] - FRONT[0]);
        }
        // lens bore with the lip at the rear
        translate([0, 0, LIP_T]) cylinder(d = LENS_BORE, h = FRONT[1]);
        translate([0, 0, -1]) cylinder(r = CLEAR_R, h = LIP_T + 2);
        // retainer thread and entry chamfer
        translate([0, 0, RT_SEAT]) iso_thread(RT_D, RT_P, FRONT[1] - RT_SEAT + 1, THREAD_CLR);
        // knurl on the front part of the front section, ticks on the rear part
        for (i = [0 : KNURL - 1]) rotate([0, 0, i * 360 / KNURL])
            translate([FRONT_OD / 2 + 0.5, 0, FRONT[0] + 5]) cylinder(d = 2.4, h = 20, $fn = 12);
        for (i = [0 : TICKS - 1]) rotate([0, 0, 90 - i * 360 / TICKS])
            translate([FRONT_OD / 2 - 0.5, -0.35, FRONT[0] - 1]) cube([1, 0.7, i == 0 ? 4.5 : 2.5]);
    }
}

module lock_ring() {
    difference() {
        cylinder(d = LOCK[0], h = LOCK[1]);
        translate([0, 0, -1]) iso_thread(FT_D, FT_P, LOCK[1] + 2, THREAD_CLR, lead = FT_LEAD);
        for (i = [0 : KNURL - 1]) rotate([0, 0, i * 360 / KNURL])
            translate([LOCK[0] / 2 + 0.5, 0, -1]) cylinder(d = 2.4, h = LOCK[1] + 2, $fn = 12);
    }
}

module stop_tube(N) {
    a = LENS_F / N / 2;
    zs = STOP_Z - FLAT_Z;           // stop plane above the rim on the lens
    difference() {
        union() {
            difference() {
                cylinder(d = ST_OD, h = ST_TOP - FLAT_Z);
                translate([0, 0, -1]) cylinder(d = ST_ID, h = ST_TOP);
            }
            // stop plate, the aperture edge in the stop plane, the filter pocket in front of it
            translate([0, 0, zs - STOP_T]) cylinder(d = ST_ID + 0.1, h = STOP_T + FILTER[1]);
        }
        // aperture, sharp edge at the front face, 45 degree chamfer behind it
        translate([0, 0, zs - STOP_T - 0.01]) cylinder(r1 = a + STOP_T - 0.2, r2 = a, h = STOP_T - 0.2 + 0.01);
        translate([0, 0, zs - 0.21]) cylinder(r = a, h = 1);
        translate([0, 0, zs]) cylinder(d = FILTER[0], h = FILTER[1] + 1);
        // f-number engraved in the front face of the stop plate
        translate([0, (FILTER[0] / 2 + ST_ID / 2) / 2, zs + FILTER[1] - 0.4]) linear_extrude(1)
            text(str("f/", N), size = 3, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        // two notches on the rim to lift it out with tweezers
        for (s = [-1, 1]) translate([s * (ST_OD / 2 - 0.4), 0, ST_TOP - FLAT_Z - 1.5]) cube([1.2, 3, 4], center = true);
    }
}

module retainer() {
    h = FRONT[1] - RT_SEAT - 2;    // stays 0.5 mm below the tube front when tight
    difference() {
        iso_thread(RT_D, RT_P, h, -THREAD_CLR);
        translate([0, 0, -1]) cylinder(d = 49.6, h = h + 2);   // clear of the f/8 beam to the line end, 0.6 mm on the rim
        // two slots for a coin or a flat screwdriver
        for (a = [0, 180]) rotate([0, 0, a]) translate([RT_D / 2 - 2.5, -1, h - 1.5]) cube([4, 2, 2]);
    }
}

$fn = 96;
if (PIECE == "tube") tube();
if (PIECE == "lock_ring") lock_ring();
if (PIECE == "stop8") stop_tube(8);
if (PIECE == "stop11") stop_tube(11);
if (PIECE == "stop16") stop_tube(16);
if (PIECE == "retainer") retainer();
if (PIECE == "all") {
    tube();
    translate([75, 0, 0]) lock_ring();
    for (i = [0 : 2]) translate([150 + 60 * i, 0, 0]) stop_tube(STOPS[i]);
    translate([0, 75, 0]) retainer();
}
