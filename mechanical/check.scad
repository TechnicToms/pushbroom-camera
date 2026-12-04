// Collision check: intersection of the fixed parts with the moving carriage group at focal plane F.
// Empty means no collision. Run by build.sh for the focus stop and both ends of the focus range.

CHECK = true;
PART = "check";
include <body_std.scad>
use <assembly.scad>

F = -33.5;
intersection() { fixed_parts(); moving_parts(F); }
