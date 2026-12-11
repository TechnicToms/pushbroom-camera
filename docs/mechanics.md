# Mechanics

Camera body, lens plate and focus. The parts are parametric OpenSCAD files in `mechanical/`, `mechanical/build.sh` writes the print files (`mechanical/print/*.stl`, not committed) and the renders in `docs/mechanics/`. Shared numbers live in `body_std.scad` (body, board position), `lens_plate_std.scad` (plate standard) and `diy_lens_std.scad` (lens and focus thread). Opening a part file in OpenSCAD shows every dimension as a named parameter at the top. The lens itself is described in `docs/optics.md`.

![assembly from behind](mechanics/assembly_back.png)

![assembly from the front, without panels](mechanics/assembly_front.png)

The assembly view (`mechanical/assembly.scad`, render only) shows every part with the stock parts, the lens at infinity focus. The bottom and left panels are drawn as a ghost. The board carries boxes for its tall parts (J1 with wires and J2 with the ribbon plug on the back, C1 on the front), the controller a box for its ribbon plug.

![cut through the axis, lens at infinity](mechanics/assembly_section.png)

![cut through the axis, lens screwed out to closest focus](mechanics/assembly_close.png)

## Focus concept

The focal plane board is fixed on four pillars of the back wall, the lens moves in a threaded tube in the front. Decided 2026-12-11 together with the DIY lens, replacing the carriage on an MGN12 guide with a lead screw.

- The carriage existed because one fixed lens plate had to serve two very different lenses, the M42 lens with the board 33.5 mm behind the wall and the 180 mm lens at about 168 mm. With one lens the board can be fixed.
- Gone are the 2020 extrusion, the guide, the lead screw with bearing, collars and knob, the carriage and the collision check. The body is 46 mm shorter and 18.5 mm narrower.
- Focus moves the lens 25 mm at most, 3 mm per turn, through a printed thread that also keeps the light out.
- The entrance pupil (the stop) moves with the focus, from 26.5 mm in front of the wall at infinity to 46.5 mm at closest focus. For the turntable pivot that matters only below about 10 m.

## Body

The body is a box. A box means the shell is flat panels, which can be cut from sheet instead of printed.

Coordinates, used in every part file. The origin lies on the optical axis in the outer face of the front wall (the back face of the lens plate). +z points to the scene, +y up along the pixel line, +x to the right seen from the front. The body lies in z < 0.

| Item | Value |
| --- | --- |
| Outer size | 94 wide (x from -47 to +47) x 194 tall x 204 deep |
| Focal plane | z = -167.4, the photodiode package tops (FP_Z in `body_std.scad`, from `sim/lens_trace.py`) |
| Board position | pixel line on the optical axis, channel 1 at the top, board x from -19.9 to +41.8 (the pixel line sits 10.9 mm off the board centre), y from -91 to +91 |
| Board mounting | four pillars on the back wall with M3 heat-set inserts, board back 28 mm in front of the wall for the ribbon plug |
| Lens | plate 2 with a threaded focus tube, see below and `docs/optics.md` |
| Controller | outside on the back wall, ribbon and 12 V wires through a hooded slot |
| Shell | four flat panels of 3 mm black PVC foam, sliding over a 12 mm skirt on the front and back wall, M3 screws into heat-set inserts |

The board position is set by the panels, which hold the two walls apart. Hand drilled panel holes put it within about 0.5 mm, the focus tube takes that up. The walls stay parallel to about 0.3 degrees, the board may tilt about 3 degrees over its line before the line ends leave the ±5.5 mm depth of focus at f/11.

The body length follows from the focal plane. BODY_L in `body_std.scad` is computed from FP_Z, the board thickness and BOARD_GAP, so a different lens means changing FP_Z and printing again.

## Lens plate standard

Every lens gets its own plate with the same outline and fixing, defined in `mechanical/lens_plate_std.scad`. Opened on its own the file shows the blank plate. The focal plane is fixed, so a plate also brings the focus mechanism of its lens.

| Feature | Value |
| --- | --- |
| Outline | 80 x 80 mm, 4 mm corner radius |
| Thickness | 4 mm, black PA12 (MJF), opaque in the near infrared at this thickness |
| Fixing | 4 x M3 on a 72 mm square, into heat-set inserts in the front wall |
| Light trap | ridge on the back, 1.6 mm wide and 2.0 mm high on a 62 mm square (6 mm corner radius), runs in a 2.0 x 2.5 mm groove of the front wall |
| Opening behind the plate | 58 mm at the plate, widening to 66 mm at the back face of the wall |
| Axis | plate centre, the front wall puts it on the pixel line |

Light that enters between plate and wall has to pass three right angles around the ridge. Paint or flock the inside of the body matte black anyway, dark frames with a lamp on show any leak.

`lens_plate_std.scad` also has the thread module used by plate 2 and the focus tube. It cuts ISO 60 degree threads, single or multi start, with a radial clearance for printing.

## Plate 2 and the focus tube

![plate 2](mechanics/plate2_diy_front.png)
![focus tube, lock ring, stop tubes and retainer](mechanics/lens_tube.png)

Plate 2 (`mechanical/plate2_diy.scad`) carries a collar of 64 mm outer diameter, 26 mm tall. An internal thread of 56 mm, two starts of 1.5 mm pitch (3 mm per turn), runs through collar and plate. The focus tube (`mechanical/lens_tube.scad`) screws into it from the front and passes through into the opening of the front wall.

- **Focus tube.** External 56 mm thread over 46 mm, lens seat at the rear end with a lip that touches the convex face at 48.8 mm diameter, front section of 62 mm with a knurl, twelve focus ticks (0.25 mm each, a long one per turn) and the thread for the retainer. The lens has to sit at the rear end, because behind the lens the beams to the line ends spread outwards at about 22 degrees and any tube behind it would cut them.
- **Lock ring.** On the tube thread in front of the collar. Tightened against the collar it holds the focus and takes out the 0.4 mm radial play of the printed threads.
- **Stop tubes.** One per f-number (8, 11, 16), a sleeve from the lens face to the front with the stop plate inside, 25 mm in front of the lens. A pocket in front of the stop takes an optional 25 mm IR-cut glass disc. The f-number is engraved on the stop plate.
- **Retainer.** Threaded ring (54 x 1 mm) that presses the stop tube onto the lens. Two slots take a coin.
- The threads are printed with 0.2 mm radial clearance on each part (`THREAD_CLR`). If they come out tight, run the tube in and out a few times, if loose, the lock ring still holds.

Assembly: lock ring onto the tube from the rear, lens into the tube from the front (flat side to the front), stop tube on top, retainer in. Then screw the tube into plate 2 from the front, screw plate 2 onto the front wall. To change the f-number unscrew the retainer and swap the stop tube, the lens stays in the tube.

Focus travel, tube rear face in body z: -3 at infinity with the nominal lens, -8 fully in (for a lens up to 2.9 % shorter), +17 fully out (about 1.7 m). At closest focus the openings of plate and wall cut 16 % of the f/8 beam to the line ends, 3.5 % at f/11, none at f/16. At infinity nothing is cut at any stop (`sim/lens_trace.py`).

## Front wall

![front wall front](mechanics/front_wall_front.png)
![front wall back](mechanics/front_wall_back.png)

`mechanical/front_wall.scad`, 94 x 194 mm, 6 mm thick plus a 12 mm skirt, printed in black PA12 (MJF).

- Plate seat on the outer face, 58 mm opening with a 0.6 mm chamfer, light trap groove 2.0 x 2.5 mm, four M3 heat-set inserts on the 72 mm square in bosses that give 7 mm of hole depth.
- Below the groove the opening widens to 66 mm at the back face, so the beams to the line ends pass when the lens is screwed out.
- Skirt behind the wall, inset by the panel thickness, with eight radial M3 heat-set inserts for the panels (two on each side).
- Base block in the bottom with two M4 heat-set inserts (20 mm apart, 13 mm behind the face) for the turntable base. The entrance pupil lies 26.5 to 46.5 mm in front of the wall, so the base reaches forward under the lens and needs a hard point close to the front.
- TOP engraved on the outer face.

## Slit mask

![slit mask](mechanics/slit_mask_front.png)

The lens throws a full 2D image onto the focal plane, the board uses only one line of it. Without a mask that light lands on shiny parts and white silkscreen and scatters around the box. `mechanical/slit_mask.scad` takes it on matte black PA12 instead.

- Plate 1.2 mm thick, 1.6 mm above the board front (the tallest parts in the array are the 1.1 mm SOT-23 followers), from the narrow board edge to x = +19.3, just before the first-level muxes, and over y = ±85.
- Slit 7 mm wide over both pixel rows (dies at x = ±1.7), 165 mm long (line 162.6 mm).
- Vanes along the slit, 7 mm tall and leaning out at 20 degrees. Across the line the f/8 cone spreads at 3.6 degrees, the tilt of the beams to the line ends (up to 22 degrees) runs along the vanes, so they do not vignette. They cut light from steep angles across the scan direction. End walls at y = ±82.5 close the trough. Rays to the last pixel come from the lens side and stay inside y = ±81.3, so the end walls cast no shadow on the line.
- Held at the two narrow-side board holes by tabs with 1.6 mm standoffs. The M3 x 10 screws go through mask and board into the inserts of the pillars. The far edge floats at least 0.5 mm above the parts.
- The mask covers JP1 (VDD_SW jumper), take it off to change the jumper. RV1 (VRST) and the test points stay free.

A black solder mask on the focal plane board would help further.

## Back wall

![back wall inside](mechanics/back_wall_front.png)
![back wall outside](mechanics/back_wall_back.png)

`mechanical/back_wall.scad`, 94 x 194 mm, 6 mm thick plus a 12 mm skirt towards the front, black PA12 (MJF).

- Four pillars of 9 mm diameter with a cone foot carry the board at the focal plane, 28 mm in front of the wall. M3 heat-set inserts at the top, the board is screwed on from the front (M3 x 8 at the wide side, the slit mask screws at the narrow side).
- Skirt with eight M3 inserts for the panels, the same pattern as the front wall.
- Base block with two M4 inserts at the bottom, a second hard point for the turntable base or a rear foot.
- Controller on two standoffs with M3 inserts at its holes H5 and H6, two pegs under the other corners, 5 mm off the wall. The ribbon header is at the top, the ESP32 antenna edge flush with the +x side of the body, so the antenna sees no metal. The SMA connector sticks out 10 mm past the side.
- Slot of 38 x 4 mm above the controller for the ribbon and the 12 V wires of J1, which sits right in front of it on the board back. The ribbon runs from the J2 plug up to the slot inside the 28 mm gap. A hood on the outside, open at the bottom, makes outside light turn a corner on black walls before it reaches the slot. If dark frames show a leak, line the hood with flock or foam.
- Engraved "PUSHBROOM 128 px".

## Panels

![panels](mechanics/panels/panels_overview.svg)

Four flat panels of 3 mm black PVC foam (Forex or similar), cut by hand with a knife. Laser cutters refuse PVC because it releases chlorine, so `mechanical/panels.scad` and `panel_templates.py` make 1:1 A4 paper templates instead (`docs/mechanics/panels/panel_*.svg`), and `build.sh` also writes a DXF per panel to `mechanical/print/` for anyone with a CNC router.

| Panel | Size (mm) | Holes |
| --- | --- | --- |
| top | 93.6 x 191.6 | 4 x M3 |
| bottom | 93.6 x 191.6 | 4 x M3, 4 x M4 for the base screws into the base blocks of both walls |
| right side (+x) | 187.6 x 191.6 | 4 x M3 |
| left side (-x) | 187.6 x 191.6 | 4 x M3 |

- Top and bottom span the full width, the sides sit between them. All four slide over the skirts and end 0.2 mm short of the wall plates.
- The M3 holes sit 5.8 mm from the panel ends, on the centre line of the skirts. The top pair stays left of the cable slot, the side pairs stay clear of the ribbon plug.
- Print the templates at 100 % and check the 100 mm bar, glue them onto the outside face (the template shows the outside), cut on the line and drill at the crosses (3.4 mm for M3, 4.5 mm for M4).
- One 500 x 500 mm sheet is enough (both sides and the top in one 192 mm strip, the bottom in the next).
- The four long corners where the panels meet are butt joints. Cover them with 10 x 10 mm black aluminium or PVC angle, glued on the outside, or with black aluminium tape. Dark frames with a lamp next to the body show any leak.
- The right side panel comes off for access to the board and RV1 (VRST).
- Check the black foam against near infrared before cutting all four. Hold a cut-off over a bright lamp and look through it with a phone camera, which sees some near infrared. If it glows, line the panels inside with black aluminium tape.

## Parts to buy (mechanics)

| Part | Qty | Note |
| --- | --- | --- |
| Plano-convex lens, 2 inch (50.8 mm), f = 175 mm, N-BK7 or K9 | 1 | Thorlabs LA1399, Newport KPX196, Edmund 50 x 175 or a K9 copy. Uncoated is fine. Check focal length and thickness (docs/optics.md) |
| IR-cut glass disc, 25 mm round, at most 1.2 mm thick | 1 | optional, absorbing blue-green glass (KG3, BG40 type), for colour-correct grey images. Bench tests run without it |
| M3 heat-set inserts, 5.7 mm long, for a 4.0 mm hole | 26 | front wall: plate (4) and panels (8), back wall: panels (8), board pillars (4) and controller (2) |
| M4 heat-set inserts, for a 5.6 mm hole | 4 | base blocks of both walls |
| 3 mm black PVC foam sheet | 1 | 500 x 500 mm is enough for all four panels |
| 10 x 10 mm black angle (aluminium or PVC), or black aluminium tape | 1 m | the four long corners of the box |
| M3 x 10 screws | 6 | plate (4), mask through the board (2) |
| M3 x 8 screws | 20 | panels (16), board wide-side holes (2), controller (2). Longer panel screws would bottom out in the 7 mm insert holes |

Printed parts (black PA12, MJF): front wall, back wall, plate 2, slit mask, focus tube, lock ring, three stop tubes, retainer. Some MJF services also press in heat-set inserts on order.

## Next parts

1. Turntable base on the M4 inserts of both walls, pivot under the entrance pupil.
2. Plate 3 for a large format 180 mm lens later (Copal 1 hole of 41.6 mm on a short helicoid, docs/optics.md).
