# Optics

The camera uses a lens made from one stock plano-convex lens, a printed tube and a printed stop. Decided 2026-12-11, instead of a used 180 mm large format lens (about 60 to 200 EUR) and the M42 lens for first light. The ray trace is `sim/lens_trace.py`, the parts are `mechanical/plate2_diy.scad` and `mechanical/lens_tube.scad` (numbers in `mechanical/diy_lens_std.scad`), the body is described in `docs/mechanics.md`.

![lens layout](../sim/lens_layout.svg)

## Why one lens is enough

The pixels are 1.27 mm apart. A camera lens is corrected for spots of a few µm, here a spot of up to about 0.8 mm still keeps the pixels apart. The limit of a single lens over a wide field is astigmatism, not spherical aberration or colour. With the stop at the lens, astigmatism alone blurs the line ends over two pixels (2.2 mm at f/8). Moving the stop in front of the lens, with the flat side of the lens to the scene, cancels most of it. This is the landscape lens of the early 19th century (Wollaston 1812), which covered about 50 degrees at f/11 to f/16 well enough for large plates.

## Design

| Item | Value |
| --- | --- |
| Lens | 2 inch (50.8 mm) N-BK7 plano-convex, f = 175 mm, R = 90.1 mm, centre thickness about 6.7 mm (Thorlabs LA1399, Newport KPX196, Edmund 50 x 175, or a K9 copy) |
| Orientation | flat side to the scene |
| Stop | 25 mm in front of the flat face, f/11 (15.9 mm), interchangeable f/8 (21.9 mm) and f/16 (10.9 mm) |
| Clear aperture | 48.8 mm, the lip of the tube and the stop tube cover the outer 1 mm |
| Focal plane | 168.9 mm behind the flat face, the best flat focus at f/11 (1.0 mm closer at f/8, 0.4 mm further at f/16) |
| Focus | the tube moves the lens 5 mm in and 20 mm out from the nominal infinity position, 3 mm per turn |

The focal length is 174.3 mm at 588 nm from the radius (the catalogue says 175). Stock 2 inch lenses come at 150, 175 and 200 mm, not at 180. 175 mm keeps the body short and the line FOV a little wider.

The stop distance is a compromise. Further out, the line ends get sharper (25 mm gives 0.84 mm at the line end at f/11, 30 mm 0.71 mm) but the beams to the line ends move outwards on the lens and behind it, so the 2 inch lens and the opening of plate and wall start to cut them at close focus. 25 mm keeps f/8 at infinity free everywhere.

## Image quality

Spot size as rms diameter (F, d and C lines), board at the f/11 focus. Position along the line from the axis, the line end is at 81.3 mm.

![spot size along the line](../sim/plots/lens_spots.svg)

| Stop | axis | 20 mm | 40 mm | 50 mm | 70 mm | line end |
| --- | --- | --- | --- | --- | --- | --- |
| f/8 | 0.88 | 0.77 | 0.46 | 0.36 | 0.83 | 1.27 |
| f/11 | 0.70 | 0.61 | 0.38 | 0.26 | 0.53 | 0.84 |
| f/16 | 0.50 | 0.45 | 0.29 | 0.20 | 0.36 | 0.57 |

- The flat board sits between the curved sagittal and tangential image surfaces, so the spot is smallest around 50 mm off axis and grows towards the axis and the line ends. Refocusing for f/8 brings its worst spot to 1.17 mm.
- Colour costs little. Without the IR-cut filter the focus moves 2.7 mm between 588 and 900 nm (the photodiode peak), which adds about 0.05 mm to the spot at f/11.
- Barrel distortion is -10.8 % against f tan θ at the line end. That brings the lens close to an f-θ lens, the angle per pixel stays almost constant along the line (0.417° on the axis, 0.412° at the line end, 1.4 % apart). The pointing calibration per pixel takes the rest.
- Relative illumination at the line end is about cos⁴(27.6°) = 0.62, taken out by the flat field.
- The uncoated lens reflects about 8 % at its two faces. Ghosts and flare are stronger than with a coated camera lens. The tube front works as a short hood, against the sun use a larger hood or a hand.

## Field and resolution

| | f = 175 mm DIY | before, 180 mm large format |
| --- | --- | --- |
| Line FOV | 55.2° | 48.6° |
| IFOV | 0.417° (7.29 mrad) on the axis | 0.404° (7.06 mrad) |
| 360° panorama | about 128 x 863 px | 128 x 891 px |
| Turntable step per line | 18.5 microsteps | 18 microsteps |

## Light

The stop takes the f-number. f/11 collects (5.6 / 11)² = 0.26 of the light of the f/5.6 lens planned before, so the indoor signal of about 250 pA per pixel at f/5.6 becomes about 65 pA at f/11 and 125 pA at f/8 (300 lx scene). 65 pA gives about 0.26 V on 5 pF in 20 ms. Integration time is a firmware setting, so indoors the camera integrates longer or uses f/8. Outdoors there is plenty of light. The dark current of the TEMD7000X01 (data sheet 1 nA typical at 10 V, docs/ordering.md) matters more now, it has to be measured on the first channel.

## Focus and depth of focus

The lens moves, the board is fixed. The tube rear face sits at z = -3 for infinity with the nominal lens and travels from -8 to +17.

- 5 mm in takes a lens up to 2.9 % shorter than nominal at infinity (catalogue tolerance about ±1 %, cheap copies may be worse).
- 20 mm out focuses down to about 1.7 m.
- One turn is 3 mm. Twelve ticks on the tube read 0.25 mm against the index line on the collar. A lock ring on the tube holds the focus and takes out the play of the printed thread.

Depth of focus with a blur circle of 0.5 mm is ±5.5 mm at f/11 and ±4 mm at f/8. The hyperfocal distance is f² / (N c) = 5.5 m at f/11, so focused there everything from 2.8 m to infinity stays within 0.5 mm. In mode 1 of the firmware (live line) the focus figure peaks broadly, focus at f/8 and then change the stop.

## Stop and filter

Each f-number is its own printed stop tube, a sleeve that runs from the lens face to the front of the tube with the stop plate inside, 25 mm in front of the lens. The sleeve sets the stop distance and holds the lens down, a threaded retainer ring presses it in. Changing the f-number means unscrewing the retainer and swapping the stop tube, the lens stays in the tube. The stop edge is a 0.2 mm land with a 45 degree chamfer towards the lens, so the beams at up to 27.6 degrees see the full diameter.

The UV/IR-cut filter moved from a screw-in filter in front of the lens to the stop. A 52 mm filter on the front of the tube would cut the line ends. There the beams to the line ends reach 26 mm (f/11) to 29 mm (f/8) from the axis, the filter is clear to about 23.5 mm. At the stop the beams of all pixels share one small disc. The stop plate has a pocket in front of the stop for an optional 25 mm round IR-cut glass, up to 1.2 mm thick. Absorbing glass (blue-green, KG3 or BG40 type, sold as camera IR-cut filters) is better than an interference filter, whose cut-off shifts to shorter wavelengths at 27 degrees. Bench tests run without it.

## What to check on the lens bought

- Focal length. Hold the lens with the flat side to the sun and focus the spot on paper, the distance from the curved face to the spot is the focal length. A lens more than 2.9 % shorter than 175 mm cannot reach infinity, change FP_Z in `mechanical/body_std.scad` before printing (the body gets shorter, the pillars keep their length). A longer one screws out further, each mm of extra focal length costs about 1 mm of close focus travel.
- Centre thickness and edge thickness with a caliper. The lens seat follows from the centre thickness and the radius (LENS_CT and LENS_R in `diy_lens_std.scad`), the stop tube length takes up small differences, the retainer has 2 mm of thread to spare.
- Fit the lens into the tube before the first exposure. It should drop in without force (51.3 mm bore for a 50.8 mm lens).

## Alternatives looked at

- A stock positive meniscus of the same focal length, bent for the stop in front, is about twice as sharp at f/8 (0.4 mm over the whole line in the trace) and costs about 40 to 70 EUR. The tube takes it if its seat is adapted.
- A used 180 mm large format lens (Sironar-N, Nikkor-W, Fujinon-W, Symmar-S) at f/5.6 gives 4 times the light and sharp spots everywhere. With the board fixed at 167.4 mm behind the wall, a Copal 1 lens (flange focal distance about 172 mm) would need its own plate with a short focusing helicoid, a later upgrade.
- The M42 standard lens planned for first light needs the board 33.5 mm behind the wall, which the fixed board does not allow. The DIY lens covers the whole line from the start.
