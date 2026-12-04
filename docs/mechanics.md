# Mechanics

Camera body, lens plates and focus. The parts are parametric OpenSCAD files in `mechanical/`, `mechanical/build.sh` writes the print files (`mechanical/print/*.stl`, not committed) and the renders in `docs/mechanics/`.

## Focus concept

The lens plate is fixed in the front wall of the body, the focal plane carriage moves on the aluminium rail behind it. Decided 2026-12-04, instead of a lens moving on the rail in front of a fixed sensor.

- The front stays one sealed opening, so a short lens (an M42 test lens sits about 45 mm in front of the focal plane) needs no bellows or telescoping shell.
- Lenses are changed by swapping plates from the outside.
- The lens, and with it the entrance pupil, stays at the same place for every lens, so the no-parallax pivot of the turntable stays under the front of the body.
- Only the ribbon cable to the controller moves with the carriage.

The body length follows from the longest lens plus focus travel. About 220 mm covers lenses up to 180 mm focal length. The pixel line sits 10.9 mm below the centre of the focal plane board (y = 81.8 mm against a board centre at 70.9 mm in board coordinates), so the carriage holds the board 10.9 mm higher than a centred board would be, and the optical axis meets the pixel line, not the board centre.

## Lens plate standard

Every lens gets its own plate with the same outline and fixing, defined in `mechanical/lens_plate_std.scad`.

| Feature | Value |
| --- | --- |
| Outline | 80 x 80 mm, 4 mm corner radius |
| Thickness | 4 mm, black PA12 (MJF), opaque in the near infrared at this thickness |
| Fixing | 4 x M3 on a 72 mm square, into heat-set inserts in the front wall |
| Light trap | ridge on the back, 1.6 mm wide and 2.0 mm high on a 62 mm square (6 mm corner radius), runs in a 2.0 x 2.5 mm groove of the front wall |
| Opening behind the plate | at most 58 mm, set by the front wall inside the light trap |
| Axis | plate centre, the body puts it on the pixel line |
| Orientation | TOP engraved on the front, plate number and mount on the bottom edge |

Light that enters between plate and wall has to pass three right angles around the ridge. Paint or flock the inside of the body matte black anyway, dark frames with a lamp on show any leak.

The plates are about 80 mm wide while the body was planned 55 mm wide at the front, so the front end of the body widens to about 84 mm. A Copal 1 shutter is about 60 mm across and needs that room.

## Plate 1, M42 x 1

For the first light lens (an M42 standard lens such as the Helios 44-2, 58 mm f/2) on an M42 focusing helicoid.

![plate 1 front](mechanics/plate1_m42_front.png)
![plate 1 back](mechanics/plate1_m42_back.png)

- M42 x 1 internal thread, ISO 60 degree profile, 12 mm long through a collar on the front and the plate. Printed with 0.25 mm radial clearance for MJF tolerances (`THREAD_CLR`). The model matches the ISO radii to 0.02 mm.
- The collar is slotted on one side and clamped by an M3 x 12 screw with a nut in a hex trap. The clamp holds the helicoid at any rotation (scale on top) and takes up slack if the printed thread comes out loose. If it comes out tight, the slot lets the collar open a little.
- The helicoid screws in with its rear male thread. Infinity focus needs the lens flange 45.46 mm in front of the focal plane, the helicoid adds its own length, and the carriage sets the rest.
- Mind the look-alikes when buying the helicoid. It has to be M42 x 1 on both ends. T2 is M42 x 0.75 and does not fit.

Parts to buy with plate 1: one M3 x 12 screw and M3 nut, four M3 screws for the front wall, an M42 x 1 helicoid (25 to 55 mm type), the M42 lens.

## Next parts

1. Front wall of the body with the plate seat, groove and heat-set inserts.
2. Focal plane carriage on the rail, holding the board on its four M3 holes (174 x 53.75 mm), with cut-outs for J1 and J2 on the back of the board, and a black slit mask over the two pixel rows (about 6 to 8 mm wide) as field stop.
3. Rail and focus clamp, body shell in printable parts, baffles.
4. Turntable base with the pivot under the lens.
5. Plate 2 for the final lens (Copal 1 hole of 41.6 mm for a large format lens, or a thread adapter for an enlarger lens).
