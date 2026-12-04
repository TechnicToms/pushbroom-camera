# Mechanics

Camera body, lens plates and focus. The parts are parametric OpenSCAD files in `mechanical/`, `mechanical/build.sh` writes the print files (`mechanical/print/*.stl`, not committed) and the renders in `docs/mechanics/`. Shared numbers live in `body_std.scad` (body, rail, board position) and `lens_plate_std.scad` (plate standard). Opening a part file in OpenSCAD shows every dimension as a named parameter at the top.

![assembly from behind](mechanics/assembly_back.png)

![assembly from the rear](mechanics/assembly_rear.png)

The assembly view (`mechanical/assembly.scad`, render only) shows every part drawn so far with the stock parts and a dummy Helios, the focal plane board at infinity focus of the M42 lens. The bottom and left panels are drawn as a ghost. The board carries boxes for its tall parts (J1 with wires and J2 with the ribbon plug on the back, C1 on the front), the controller a box for its ribbon plug.

`mechanical/check.scad` intersects the fixed parts (front and back wall, extrusion, guide, lead screw with bearing, washer, collars and knob, panels) with the moving group (carriage, mask, board, block, nut). `build.sh` runs it 0.05 mm short of the front stop (z = -30), at M42 infinity (-33.5), at the 180 mm lens focused to 2 m (-186) and 0.05 mm short of the rear stop (-192), and reports a collision with its location in `mechanical/print/check.stl`. All four are clear. At the stops themselves the nut touches the collars, and 0.5 mm past either stop the check reports the overlap, so it does see collisions.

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

So the focal plane travels from z = -33.5 to about -186 mm, 152.5 mm in total. Two collars on the lead screw stop the carriage at -30 (the board stays behind the skirt of the front wall) and -192 (the block stays 4 mm short of the end of the guide, running off it would spill its balls). The guide alone would allow -11.7 to -196.3 mm.

## Body

The body is a box, not the wedge planned before. The carriage has to bring the 182 mm tall focal plane board within 33.5 mm of the front wall for the M42 lens, so the body needs its full height right behind the wall. A box also means the shell is flat panels, which can be cut from sheet instead of printed.

Coordinates, used in every part file. The origin lies on the optical axis in the outer face of the front wall (the back face of the lens plate). +z points to the scene, +y up along the pixel line, +x to the right seen from the front. The body lies in z < 0.

| Item | Value |
| --- | --- |
| Outer size | 112.5 wide (x from -65.5 to +47) x 194 tall x 250 deep |
| Board position | pixel line on the optical axis, channel 1 at the top, board x from -19.9 to +41.8 (the pixel line sits 10.9 mm off the board centre), y from -91 to +91 |
| Rail | 2020 aluminium extrusion along z on the -x side at mid height (centre x = -48), fixed with one M5 screw into its tapped end in front and back wall |
| Guide | MGN12 linear guide, 230 mm, on the +x face of the extrusion from z = -12 to -242, MGN12H block 23 mm behind the focal plane |
| Focus drive | Tr8x2 lead screw (2 mm per turn) parallel to the guide at x = -32, y = -28, flange nut on the carriage, 608 bearing and knob in the back wall, stops at z = -30 and -192 |
| Controller | outside on the back wall, ribbon and 12 V wires through a hooded slot |
| Shell | four flat panels of 3 mm black PVC foam, sliding over a 12 mm skirt on the front and back wall, M3 screws into heat-set inserts |

Why the rail sits where it does.

- It has to stay out of the board's footprint, since the board moves along it. Below or above the board it would make the body 30 mm taller, beside the narrow edge (the pixel line is 20 mm from it) it costs the least.
- The guide stays outside the 29 mm radius of the wall opening (closest point 30 mm from the axis). A lens rear cell that fits through the opening cannot hit it.
- The block rides beside the board edge, 5 mm from it, not behind the board. A block behind the board would need about 45 mm more rail. Its centre sits 23 mm behind the focal plane, so the carriage flange stays behind the board and the front block screws come out below the carriage plate where a hex key reaches them. The 230 mm guide gives 184.6 mm of block travel.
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
- Base block in the bottom with two M4 heat-set inserts (20 mm apart, 13 mm behind the face) for the turntable base, only 20 mm deep so the slit mask vanes clear it at M42 infinity. The entrance pupil lies in front of the wall (roughly z = +15 for the Copal lens and +35 for the Helios, to be measured), so the base reaches forward under the lens and needs a hard point close to the front.
- TOP engraved on the outer face.

## Carriage

![carriage front](mechanics/carriage_front.png)
![carriage back](mechanics/carriage_back.png)

`mechanical/carriage.scad`, black PA12 (MJF). Local coordinates have z = 0 at the focal plane (the photodiode package top, 0.85 mm above the board front), so the part sits at the focus position in the body.

- Plate behind the board, 3 mm thick, 3 mm behind the board back (the only back-side parts are J1 and J2). Four standoff bosses on the board holes with M3 heat-set inserts, the board is screwed on from the front.
- Windows open to the board edge for J1 (the 12 V wires leave backwards) and J2 (ribbon plug).
- Ribs behind the plate, a spine along the narrow edge, a second rib along y at x = +21 and cross ribs at y = ±26 and ±70. The ribs stop 15 mm either side of the centre, so a hex key reaches the front block screws from the +x side.
- Flange on the block face (6 mm, four M3 x 6 screws with the heads sunk 3.2 mm into the flange, 3.2 mm of thread in the block, whose threads are only about 3.5 mm deep), two gussets to the plate. Below the block the flange only reaches down to the nut tab over the tab's own depth, so the front stop collar passes beside it.
- Tab for the Tr8 flange nut (10.5 mm body hole, four M3 inserts on the 16 mm circle, nut flange on the back face).

At mid height the flange holds the board at its centre. A board end 70 mm from the flange deflects about 0.07 mm under its own weight when the camera points up or down, so the line stays flat to well within the depth of focus.

## Slit mask

![assembly without the front wall](mechanics/assembly_carriage.png)

The lens throws a full 2D image onto the focal plane, the board uses only one line of it. Without a mask that light lands on shiny parts and white silkscreen and scatters around the box. `mechanical/slit_mask.scad` takes it on matte black PA12 instead.

- Plate 1.2 mm thick, 1.6 mm above the board front (the tallest parts in the array are the 1.1 mm SOT-23 followers), from the narrow board edge to x = +19.3, just before the first-level muxes, and over y = ±85.
- Slit 7 mm wide over both pixel rows (dies at x = ±1.7, the f/2 cone of the M42 adds about 0.6 mm per side at the mask), 165 mm long (line 162.6 mm).
- Vanes along the slit, 7 mm tall and leaning out at 20 degrees. The f/2 cone of the M42 spreads at 14 degrees, so they do not vignette, they only cut light from steep angles across the scan direction. End walls at y = ±82.5 close the trough. Rays to the last pixel come from the lens side and stay inside y = ±81.3, so the end walls cast no shadow on the line.
- Held at the two narrow-side board holes by tabs with 1.6 mm standoffs. The M3 x 10 screws go through mask and board into the carriage inserts. The far edge floats at least 0.5 mm above the parts.
- The mask covers JP1 (VDD_SW jumper), take it off to change the jumper. RV1 (VRST) and the test points stay free.

Fixed baffles between wall and board would block the carriage at the M42 position, so stray light control rides on the carriage. A black solder mask on the focal plane board would help further.

## Back wall

![back wall inside](mechanics/back_wall_front.png)
![back wall outside](mechanics/back_wall_back.png)

`mechanical/back_wall.scad`, 112.5 x 194 mm, 6 mm thick plus a 12 mm skirt towards the front, black PA12 (MJF).

- Skirt with nine M3 inserts for the panels, the same pattern as the front wall.
- Rail seat on the inner face, the extrusion end sits on the wall between two side walls and is held by an M5 x 12 cap screw from the outside (head on the outer face).
- Bearing pocket for the 608 from the outside (22.1 mm press fit, 7 mm deep), a 2 mm boss inside and a 17 mm lip, so the washer behind it touches only the inner ring.
- Base block with two M4 inserts at the bottom, a second hard point for the turntable base or a rear foot.
- Controller on two standoffs with M3 inserts at its holes H5 and H6, two pegs under the other corners, 5 mm off the wall. The ribbon header is at the top, the ESP32 antenna edge flush with the +x side of the body, so the antenna sees no metal (the extrusion and the lead screw are on the other side). The SMA connector sticks out 10 mm past the side.
- Slot of 38 x 4 mm above the controller for the ribbon and the 12 V wires of J1, which sits right in front of it on the board back. A hood on the outside, open at the bottom, makes outside light turn a corner on black walls before it reaches the slot. If dark frames show a leak, line the hood with flock or foam. Inside the cables hang in a service loop behind the carriage, which moves rarely (once per lens and focus).
- Focus dial around the knob, 50 ticks of 0.04 mm, long ticks every 0.2 mm, labels every quarter turn, readings growing clockwise seen from behind. Engraved "2 mm / turn" and "PUSHBROOM 128 px".

## Focus drive

![knob](mechanics/knob_back.png)

The Tr8x2 lead screw turns in the 608 bearing in the back wall and drives the brass flange nut on the carriage. It is held axially by the knob outside (hub ring on the inner ring of the bearing, M3 grub screw in a nut trap) and by a washer and a shaft collar inside. That collar is also the rear stop, the nut runs into it at z = -192. A second collar in front of the nut is the front stop. To set it, move the carriage until the focal plane sits 30 mm behind the wall face (the board front 30.85 mm), then clamp the collar against the front end of the nut, at z = -56.5. The single start thread with 2 mm lead is self-locking, so the carriage stays where it is set.

- Seen from behind, turning the knob clockwise moves the carriage back, away from the lens (focus closer, or a longer lens).
- One tick is 0.04 mm. The depth of focus is ±2.8 mm with the 180 mm lens at f/5.6 and about ±1 mm with the Helios at f/2, so a quarter turn is already fine enough for focusing.
- From stop to stop is 81 turns. Count turns from the front stop and note them per lens, for example the Helios at infinity is 1.75 turns (3.5 mm) from the stop.
- `knob.scad`, 40 mm, knurled, with a pointer on the rim that reads the dial on the wall and an arrow on its face.

## Panels

![panels](mechanics/panels/panels_overview.svg)

Four flat panels of 3 mm black PVC foam (Forex or similar), cut by hand with a knife. Laser cutters refuse PVC because it releases chlorine, so `mechanical/panels.scad` and `panel_templates.py` make 1:1 A4 paper templates instead (`docs/mechanics/panels/panel_*.svg`), and `build.sh` also writes a DXF per panel to `mechanical/print/` for anyone with a CNC router.

| Panel | Size (mm) | Holes |
| --- | --- | --- |
| top | 112.1 x 237.6 | 4 x M3 |
| bottom | 112.1 x 237.6 | 4 x M3, 4 x M4 for the base screws into the base blocks of both walls |
| right side (+x) | 187.6 x 237.6 | 6 x M3 |
| left side (-x, rail side) | 187.6 x 237.6 | 4 x M3 |

- Top and bottom span the full width, the sides sit between them. All four slide over the skirts and end 0.2 mm short of the wall plates.
- The M3 holes sit 5.8 mm from the panel ends, on the centre line of the skirts.
- Print the templates at 100 % and check the 100 mm bar, glue them onto the outside face (the template shows the outside), cut on the line and drill at the crosses (3.4 mm for M3, 4.5 mm for M4).
- One 500 x 500 mm sheet is enough (two sides and one top or bottom in one 238 mm strip, the fourth panel in the next).
- The four long corners where the panels meet are butt joints. Cover them with 10 x 10 mm black aluminium or PVC angle, glued on the outside, or with black aluminium tape. Dark frames with a lamp next to the body show any leak.
- The right side panel comes off for access to the board, the carriage and RV1 (VRST).
- Check the black foam against near infrared before cutting all four. Hold a cut-off over a bright lamp and look through it with a phone camera, which sees some near infrared. If it glows, line the panels inside with black aluminium tape.

## Parts to buy (mechanics so far)

| Part | Qty | Note |
| --- | --- | --- |
| M42 lens, Helios 44-2 or similar | 1 | M42 x 1, check the aperture blades are dry, A/M switch to M |
| 2020 aluminium extrusion | 1 | 233 mm (z = -11 to -244), both ends tapped M5 (most shops cut and tap) |
| MGN12 linear guide, 230 mm, with one MGN12H block | 1 | rail cut to length, keep the block on the rail or the balls fall out |
| Tr8x2 lead screw (single start, 2 mm lead) with brass flange nut | 1 | 250 mm, cut to 221 mm (z = -45 to -266) |
| 608ZZ ball bearing (8 x 22 x 7) | 1 | lead screw in the back wall |
| 8 mm shaft collar with set screw (16 mm outer diameter, 8 mm long) | 2 | front and rear stop |
| M8 washer, 16 mm outer diameter, 1.5 mm | 1 | between rear collar and bearing inner ring |
| M3 x 6 grub screw and M3 nut | 1 | knob |
| M3 T-nuts for 2020, M3 x 8 screws | 9 | guide on the extrusion, 25 mm hole pitch, count the holes of the rail bought |
| M5 x 20 cap screw | 1 | rail into the front wall |
| M5 x 12 cap screw | 1 | rail into the back wall |
| M3 heat-set inserts, 5.7 mm long, for a 4.0 mm hole | 32 | front wall: plate (4) and panels (9), carriage: board (4) and nut (4), back wall: panels (9) and controller (2) |
| M4 heat-set inserts, for a 5.6 mm hole | 4 | base blocks of both walls |
| 3 mm black PVC foam sheet | 1 | 500 x 500 mm is enough for all four panels |
| 10 x 10 mm black angle (aluminium or PVC), or black aluminium tape | 1 m | the four long corners of the box |
| M3 x 10 screws | 6 | plate (4), mask through the board (2) |
| M3 x 6 screws | 4 | block, longer ones hit the bottom of its threads |
| M3 x 8 screws | 26 | panels (18), board wide-side holes (2), lead screw nut (4), controller (2). Longer panel screws would bottom out in the 7 mm insert holes |
| M3 x 12 screw and M3 nut | 1 | plate 1 pinch screw |

Some MJF services also press in heat-set inserts on order.

## Next parts

1. Turntable base on the M4 inserts of both walls, pivot under the entrance pupil.
2. Plate 2 for the final lens (Copal 1 hole of 41.6 mm for a large format lens, or a thread adapter for an enlarger lens).
