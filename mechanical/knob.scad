// Focus knob on the lead screw, outside the back wall. 40 mm with a knurled rim and a pointer that reads the dial on
// the wall (0.04 mm per tick, 2 mm per turn). An M3 grub screw in a nut trap clamps it to the Tr8 thread, the hub
// ring presses on the inner ring of the 608 bearing. Local z = 0 at the bearing face (outer face of the back wall),
// the knob extends to -z. Build: mechanical/build.sh, description in docs/mechanics.md.

PART = "knob";
include <body_std.scad>

KNOB  = [40, 13];     // diameter, height
HUB   = [11, 1];      // ring on the bearing inner ring
BORE  = 8.3;
KNURL = 36;

module knob() {
    difference() {
        union() {
            translate([0, 0, -HUB[1] - 0.01]) cylinder(d = HUB[0], h = HUB[1] + 0.02);
            translate([0, 0, -HUB[1] - KNOB[1]]) difference() {
                cylinder(d = KNOB[0], h = KNOB[1]);
                for (i = [0 : KNURL - 1]) rotate([0, 0, i * 360 / KNURL + 5]) translate([KNOB[0] / 2 + 0.4, 0, 3])
                    cylinder(d = 2.4, h = KNOB[1], $fn = 12);
            }
            // pointer on the rim, towards the dial on the wall
            translate([KNOB[0] / 2 - 1, -0.8, -HUB[1] - 2]) cube([4.5, 1.6, 2]);
        }
        translate([0, 0, -50]) cylinder(d = BORE, h = 60);
        // grub screw and nut trap, opposite the pointer
        translate([0, 0, -HUB[1] - KNOB[1] / 2]) rotate([0, -90, 0]) {
            cylinder(d = 3.4, h = KNOB[0]);
            translate([0, 0, 7]) rotate([0, 0, 30]) cylinder(d = 5.5 / cos(30) + 0.3, h = 2.8, $fn = 6);
            translate([-3.2, -(5.5 + 0.3) / 2, 7]) cube([10, 5.8, 2.8]);
        }
        // arrow on the face
        translate([KNOB[0] / 2 - 9, 0, -HUB[1] - KNOB[1] - 1]) linear_extrude(1.6) polygon([[0, -2.5], [0, 2.5], [6, 0]]);
    }
}

knob();
