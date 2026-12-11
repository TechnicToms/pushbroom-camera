// Numbers of the DIY lens (docs/optics.md), shared by plate2_diy.scad and lens_tube.scad.
// One stock plano-convex lens, flat side to the scene, aperture stop 25 mm in front of it. It sits at the rear end of
// a threaded focus tube that screws through plate 2, so nothing but the opening of plate and wall lies between lens
// and board (behind the lens the beams to the line ends spread outwards at about 22 degrees).
// The values for the lens and the stop are the ones sim/lens_trace.py uses. Change both together.
//
// Tube coordinates: z = 0 in the rear face of the tube, +z to the scene. In the body the tube rear face sits at
// z = TR, from TR_RANGE[0] (fully in) to TR_RANGE[1] (closest focus), TR_INF for infinity with the nominal lens.
// Units mm.

// lens, 2 inch N-BK7 plano-convex f = 175 mm (Thorlabs LA1399, Newport KPX196, Edmund 50 x 175 or a K9 copy).
// Measure the centre thickness of the lens bought, the lens seat follows from it.
LENS_D    = 50.8;
LENS_R    = 90.1;     // convex radius
LENS_CT   = 6.7;      // centre thickness
LENS_F    = 175;
CLEAR_R   = 24.4;     // lip and stop tube cover the outer 0.5 mm
LIP_T     = 1.2;      // lip under the convex face, it touches the lens at CLEAR_R
LENS_BORE = 51.3;
function sag(r) = LENS_R - sqrt(LENS_R * LENS_R - r * r);
FLAT_Z    = LENS_CT - sag(CLEAR_R) + LIP_T;   // flat face above the tube rear face, 4.53
STOP_D    = 25;       // stop in front of the flat face
STOP_Z    = FLAT_Z + STOP_D;                   // 29.53
STOPS     = [8, 11, 16];                       // f-numbers, stop diameter LENS_F / N

// focus thread, 2 starts of 1.5 mm pitch, 3 mm per turn. Printed both ways with THREAD_CLR each, so 0.4 mm of radial
// play in total. The lock ring takes it out.
FT_D      = 56;
FT_P      = 1.5;
FT_LEAD   = 3;
THREAD_CLR = 0.2;
FT_LEN    = 46;       // thread on the tube, from its rear face
COLLAR_TOP = 30;      // body z of the collar top, the plate front face is at 4
COLLAR_OD = 64;
LOCK      = [66, 6];  // lock ring outer diameter and height
TR_INF    = -3;       // body z of the tube rear face at infinity, nominal lens
TR_RANGE  = [-8, 17]; // 5 mm in (a lens up to 2.9 % shorter), 20 mm out (focus down to about 1.7 m)

// front section of the tube with the thread for the retainer ring, which presses the stop tube onto the lens
FRONT     = [FT_LEN, 58];   // tube z range
FRONT_OD  = 62;
RT_D      = 54;       // retainer thread, 1 mm pitch
RT_P      = 1;
RT_SEAT   = 50;       // bore step, the stop tube rim stands 0.5 mm above it
