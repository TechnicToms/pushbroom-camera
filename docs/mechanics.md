# Mechanics

Camera body, lens plates and focus. The parts are parametric OpenSCAD files in `mechanical/`, `mechanical/build.sh` writes the print files (`mechanical/print/*.stl`, not committed) and the renders in `docs/mechanics/`. Shared numbers live in `body_std.scad` (body, rail, board position) and `lens_plate_std.scad` (plate standard). Opening a part file in OpenSCAD shows every dimension as a named parameter at the top.

![assembly from behind](mechanics/assembly_back.png)

The assembly view (`mechanical/assembly.scad`, render only) shows the front wall, plate 1 with a dummy Helios, the rail and the focal plane board at infinity focus of the M42 lens. The bottom and left panels are drawn as a ghost.

## Focus concept

The lens plate is fixed in the front wall of the body, the focal plane carriage moves on a rail behind it. Decided 2026-12-04, instead of a lens moving on the rail in front of a fixed sensor.

- The front stays one sealed opening, so a short lens needs no bellows or telescoping shell.
- Lenses are changed by swapping plates from the outside.
- The lens, and with it the entrance pupil, stays at the same place for every lens, so the no-parallax pivot of the turntable stays just in front of the body.
- Only the ribbon cable to the controller moves with the carriage.

The carriage has to cover both lenses.

| Lens | Focal plane behind the wall face | Note |
| --- | --- | --- |
| M42, infinity | 33.5 mm | collar top 12 mm in front of the wall, flange distance 45.46 mm |
| M42, 1 m | the lens focuses with its own ring | the carriage stays at infinity |
| 180 mm Copal 1, infinity | about 168 mm | flange focal distance about 172 mm (check the data sheet of the lens bought), plate 4 mm |
| 180 mm Copal 1, 2 m | about 186 mm | extension f² / (u - f) = 17.8 mm |

So the board travels from z = -33.5 to about -186 mm, 152.5 mm in total.

## Body

The body is a box, not the wedge planned before. The carriage has to bring the 182 mm tall focal plane board within 33.5 mm of the front wall for the M42 lens, so the body needs its full height right behind the wall. A box also means the shell is flat panels, which can be cut from sheet instead of printed.

Coordinates, used in every part file. The origin lies on the optical axis in the outer face of the front wall (the back face of the lens plate). +z points to the scene, +y up along the pixel line, +x to the right seen from the front. The body lies in z < 0.

| Item | Value |
| --- | --- |
| Outer size | 112.5 wide (x from -65.5 to +47) x 194 tall x 240 deep |
| Board position | pixel line on the optical axis, channel 1 at the top, board x from -19.9 to +41.8 (the pixel line sits 10.9 mm off the board centre), y from -91 to +91 |
| Rail | 2020 aluminium extrusion along z on the -x side at mid height (centre x = -48), fixed with one M5 screw into its tapped end in front and back wall |
| Guide | MGN12 linear guide, 220 mm, on the +x face of the extrusion from z = -12 to -232, MGN12H block |
| Shell | flat panels, 3 mm, sliding over a 12 mm skirt on the front and back wall, M3 screws into heat-set inserts |

Why the rail sits where it does.

- It has to stay out of the board's footprint, since the board moves along it. Below or above the board it would make the body 30 mm taller, beside the narrow edge (the pixel line is 20 mm from it) it costs the least.
- The guide stays outside the 29 mm radius of the wall opening (closest point 30 mm from the axis). A lens rear cell that fits through the opening cannot hit it.
- The block rides beside the board edge with 5 mm left for the carriage arm, not behind the board. A block behind the board would need about 45 mm more rail. With the block centred 2 mm behind the focal plane, the 220 mm guide gives 174.6 mm of block travel, so the board reaches about -33 to -207 mm.
- At mid height the carriage holds the board at its centre, so the board's weight does not tilt it along the line.

The tolerances are loose because the pixels are large. Depth of focus is about ±2.8 mm with the 180 mm lens at f/5.6, so the board may tilt about 2 degrees over its 162.6 mm line before the line ends go soft.

## Lens plate standard

Every lens gets its own plate with the same outline and fixing, defined in `mechanical/lens_plate_std.scad`. Opened on its own the file shows the blank plate.

| Feature | Value |
| --- | --- |
| Outline | 80 x 80 mm, 4 mm corner radius |
| Thickness | 4 mm, black PA12 (MJF), opaque in the near infrared at this thickness |
| Fixing | 4 x M3 on a 72 mm square, into heat-set inserts in the front wall |
| Light trap | ridge on the back, 1.6 mm wide and 2.0 mm high on a 62 mm square (6 mm corner radius), runs in a 2.0 x 2.5 mm groove of the front wall |
| Opening behind the plate | at most 58 mm, set by the front wall inside the light trap |
| Axis | plate centre, the front wall puts it on the pixel line |
| Orientation | TOP engraved on the front, plate number and mount on the bottom edge |

Light that enters between plate and wall has to pass three right angles around the ridge. Paint or flock the inside of the body matte black anyway, dark frames with a lamp on show any leak.

## Plate 1, M42 x 1

For the first light lens, an M42 standard lens such as the Helios 44-2 (58 mm f/2).

![plate 1 front](mechanics/plate1_m42_front.png)
![plate 1 back](mechanics/plate1_m42_back.png)

- M42 x 1 internal thread, ISO 60 degree profile, 12 mm long through a collar on the front and the plate. Printed with 0.25 mm radial clearance for MJF tolerances (`THREAD_CLR`). The model matches the ISO radii to 0.02 mm.
- The lens screws in directly and focuses with its own ring. The carriage sets the board once to the flange distance (45.46 mm behind the collar top, z = -33.5), focusing on a far object.
- The collar is slotted on one side and clamped by an M3 x 12 screw with a nut in a hex trap. The clamp holds the lens with its scales on top and takes up slack if the printed thread comes out loose. If it comes out tight, the slot lets the collar open a little.
- No focusing helicoid. It was planned when the lens had to focus without a rail. With the plate in the front wall a 25 mm helicoid would put infinity focus 8.5 mm behind the wall face, where the board cannot go.
- Buy only lenses with an M42 x 1 thread. T2 is M42 x 0.75 and M39 is smaller, neither fits.

The M42 lens covers only the centre of the line. Its image circle of about 43 mm reaches ±21.6 mm from the axis, and the axis sits between channel 4 (pixels 49 to 64) and channel 5 (pixels 65 to 80). So the first populated channel for the M42 tests is channel 4 or 5, not channel 1, which lies 61 to 81 mm off axis and would stay dark. With both populated the M42 gives 32 pixels. Nothing else changes, the top level mux reads every channel.

## Front wall

![front wall front](mechanics/front_wall_front.png)
![front wall back](mechanics/front_wall_back.png)

`mechanical/front_wall.scad`, 112.5 x 194 mm, 6 mm thick plus a 12 mm skirt, printed in black PA12 (MJF).

- Plate seat on the outer face, 58 mm opening with a 0.6 mm chamfer, light trap groove 2.0 x 2.5 mm, four M3 heat-set inserts on the 72 mm square in bosses that give 7 mm of hole depth.
- Rail seat on the back face at x = -48. The extrusion end sits on a pad (end face at z = -11) between two side walls that stop it from turning, held by one M5 x 20 cap screw from the front in a counterbore (head below the surface, beside the plate).
- Skirt behind the wall, inset by the panel thickness, with nine radial M3 heat-set inserts for the panels (two top, two bottom, three on the right, two on the left beside the rail).
- Base block in the bottom with two M4 heat-set inserts (20 mm apart, 15 mm behind the face) for the turntable base. The entrance pupil lies in front of the wall (roughly z = +15 for the Copal lens and +35 for the Helios, to be measured), so the base reaches forward under the lens and needs a hard point close to the front.
- TOP engraved on the outer face.

## Parts to buy (mechanics so far)

| Part | Qty | Note |
| --- | --- | --- |
| M42 lens, Helios 44-2 or similar | 1 | M42 x 1, check the aperture blades are dry, A/M switch to M |
| 2020 aluminium extrusion | 1 | about 220 mm, length set by the back wall, both ends tapped M5 (most shops cut and tap) |
| MGN12 linear guide, 220 mm, with one MGN12H block | 1 | rail cut to length, keep the block on the rail or the balls fall out |
| M3 T-nuts for 2020, M3 x 8 screws | 9 | guide on the extrusion, 25 mm hole pitch, count the holes of the rail bought |
| M5 x 20 cap screw | 2 | rail into front and back wall |
| M3 heat-set inserts, 5.7 mm long, for a 4.0 mm hole | 13 | plate (4) and panels (9) on the front wall, more for the back wall |
| M4 heat-set inserts, for a 5.6 mm hole | 2 | base block |
| M3 x 10 screws | 13 | plate and panels |
| M3 x 12 screw and M3 nut | 1 | plate 1 pinch screw |

Some MJF services also press in heat-set inserts on order.

## Next parts

1. Focal plane carriage. Arm on the MGN12H block, frame behind the board on its four M3 holes (174 x 53.75 mm), cut-outs for J1 and J2 on the back of the board, a black slit mask over the two pixel rows (about 6 to 8 mm wide) as field stop, and a hood towards the lens. Fixed baffles between wall and board would block the carriage at the M42 position, so stray light control rides on the carriage.
2. Focus drive and clamp. A lead screw or a thumb screw with a clamp on the extrusion, about 175 mm of travel.
3. Back wall with the rail seat, cable pass-throughs with a light trap (ribbon, 12 V) and access to the focus drive.
4. Panels, cut from 3 mm black sheet (PVC foam, ABS or aluminium) or printed.
5. Turntable base on the M4 inserts, pivot under the entrance pupil.
6. Plate 2 for the final lens (Copal 1 hole of 41.6 mm for a large format lens, or a thread adapter for an enlarger lens).
