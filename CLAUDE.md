# Pushbroom Camera

Hobby electronics project. A self-built pushbroom (line-scan) camera made from my own discrete pixels, inspired by orbital line-scan cameras like LROC NAC. The goal is to actually design the circuits myself, not to wire up finished modules.

## About me

I'm Tom, an electrical engineer (B.Sc./M.Sc. Paderborn) doing a PhD in planetary science image analysis. I have done PCB design, CST EM simulation, Class-E amplifiers and lab measurements before, so skip beginner explanations. Analog image sensor design is new to me.

## Architecture (planned)

Overview drawing of the whole system and the readout sequence in `docs/system-architecture.svg`.

- **Focal plane.** 128 Vishay TEMD7000X01 photodiodes (0805) at 1.27 mm effective pitch, so the line is 162.6 mm long. The 0805 packages do not fit one row at that pitch, so they sit in two staggered sub-rows. Each sub-row has 2.54 mm pitch, the second is offset by 1.27 mm along the line and 3.81 mm in scan direction (3 lines), re-interleaved in software. Check the sub-row spacing against the datasheet land pattern.
- **Optics.** 180 mm f/5.6 large format lens in a Copal 1 shutter (Sironar-N MC, Nikkor-W, Fujinon-W or Symmar-S MC, image circle about 250 mm at f/22, used about as cheap as a 5x7 enlarger lens and mounted through a 41.6 mm hole). A 180 mm 5x7 enlarger lens (Componon-S, Rodagon) works as well. Lenses made for 4x5 enlarging only cover about 155 mm, too little for the 162.6 mm line. Avoid the Apo-Sironar Digital (150 mm circle). First light uses a cheap M42 standard lens screwed directly into lens plate 1. Its 43 mm image circle covers only the middle of the line, so the first populated channel is channel 4 or 5 (the axis lies between them), not channel 1. With 180 mm the IFOV is 7.06 mrad (0.404°), line FOV 48.6°, depth of focus about ±2.8 mm, hyperfocal distance about 11.6 m. Screw-in UV/IR-cut filter in front.
- **Body.** A box of 112.5 x 194 x 240 mm (outer, wide x tall x deep), not the wedge planned before, because with the fixed lens plate the 182 mm tall focal plane board has to come within 33.5 mm of the front wall for the M42 lens. The lens sits on a swappable plate fixed in the front wall (80 x 80 mm plate standard, one plate per lens mount). The focal plane carriage moves on an MGN12 guide on a 2020 extrusion along the -x side at mid height, the board travels from 33 to 207 mm behind the wall (M42 at infinity to the 180 mm lens at 2 m). Flat 3 mm panels over skirts of front and back wall make the light-tight shell. Fixed baffles would block the carriage, so stray light control (slit mask, hood) rides on the carriage. Coordinates, rail and part list in `docs/mechanics.md`, parts as OpenSCAD files in `mechanical/` (`body_std.scad` holds the shared numbers), overview drawing in `docs/optics-layout.svg`.
- **Pixel.** 3T active pixel. Photodiode (anode to ground, cathode on the sense node), reset switch from a 3.5 V reset level to the sense node, source follower. With a single row the select transistor is replaced by an analog multiplexer.
- **Reset switch.** ADG1212 (quad SPST, ADG1211 family, on with logic high, 3 V logic inputs), chosen for its 1.2 pF off capacitance. Charge injection (0 to 0.3 pC) is negligible after CDS. Off leakage ±20 pA typ, ±100 pA max at 25 °C, still to be measured at the real pixel voltages. Specified at 12 V single supply (5 V to 16.5 V allowed), it runs from the regulated 10V5_SW rail together with the MUX36S16, with a jumper to also test 5 V. 32 ICs for 128 pixels, all switches share one reset line. The TMUX1112 (7 pF off capacitance, about 3x less swing) was the comparison candidate, dropped together with the 2-pixel test board.
- **Source follower.** SST4117 n-JFET (Linear Systems, SOT-23) with a 220k load. 100k forward-biases the gate of a low-IDSS part right after reset. A constant-current load of about 10 µA is the planned improvement.
- **Readout chain.** Two-level analog mux. Both levels use the TI MUX36S16 (16:1, WQFN-32 5 x 5 mm, runs from the 12 V rail, 235 Ω on-resistance, 16.2 pF output capacitance when on, 1 to 10 pA leakage typ, 0.12 pC charge injection, 3.3 V logic compatible), 9 in total. First level 8 x on the focal plane board, each followed by a channel buffer. Second level 1 x on the controller, 8 inputs for the channels and 8 for test signals. All first-level muxes share the address A0 to A3, so they switch only 16 times per scan. Simulated in `sim/readout_first_level.cir` and `sim/readout_adc.cir` (drawing `sim/readout_chain.svg`, plots in `sim/plots/`). With the PIX line capacitance of the routed layout (worst pixel, 9.1 pF) the first-level output settles to 1/2 LSB in 4.6 µs rising and 17.5 µs falling (the JFET nearly turns off, then conducts again near the final value). An ADC slot of 3 µs covers top mux, driver, kickback filter and sampling. With 1.5x margin one address step takes 62 µs, a scan of 128 pixels 1.0 ms, reset plus signal scan 1.99 ms per line, 4.4 % of the 45 ms line time. So the 220k load stays, the 10 µA current sink is only needed against the supply crosstalk described under Power. Channel buffers are TI OPA4323 (quad, 2 on the focal plane board, zero-crossover rail-to-rail input so the 0.4 to 4.0 V signal never crosses an input-stage transition, 20 MHz, 1 pF input capacitance, ±0.5 pA bias, 50 to 100 Ω series resistor at each output for the cable). ADC driver is a TI OPA320 (zero-crossover, 20 MHz, settles to 16 bit in 0.5 µs). Both on 5 V, so they cannot overdrive the ADC input. Chain noise about 43 µV rms (ADC 40 µV, op-amps about 16 µV in the RC bandwidth). Then correlated double sampling (CDS, done digitally), 16-bit SAR ADC, microcontroller. A programmable gain stage is a later addition. About 10 µs settling per pixel gives about 1.3 ms readout per line. Focal plane board (about 175 x 40 mm, 4 layers for guarding) and readout board are separate.
- **Scanning.** Turntable first, rotating the whole camera. Lazy susan bearing, NEMA17 with TMC2209, GT2 belt 20T to 100T (1:5), 16x microstepping gives 16000 microsteps per revolution. One line is 0.404°, almost exactly 18 microsteps, resampled in software. Rotate about the lens entrance pupil (no-parallax point), always approach from the same direction. Stop and stare at about 45 ms per line, so a 360° panorama (about 128 x 891 px) takes about 40 s.
- **Scanning upgrade.** Rotating 45° front-surface mirror (about 40 x 60 mm) in front of the lens, camera fixed. Mirror steps are half the IFOV (0.202°, about 9 microsteps), the range is about ±30°, and the low mass allows about 15 ms per line. Image comes out mirrored.
- **EMI.** Stepper driver and motor wiring away from the focal plane board, separate supply return, quiet chopper mode or reduced current during exposure. Compare dark frames with the motor powered and unpowered.

## First board set (planned)

The 2-pixel test board was dropped in favour of building the 128-pixel line directly. The first populated 16-pixel channel takes over its role as the measurement board.

- **Panel.** Focal plane board and controller board on one panel, the controller snaps off along a breakaway line (mouse bites). The two are connected by pin headers or a ribbon cable, never by traces across the tabs, so both still work after snapping.
- **Focal plane board.** 128 pixels as 8 channels of 16, drawn once as a KiCad hierarchical sheet and instanced 8 times. Each channel has 16 pixels (TEMD7000X01, SST4117, 220k load), 4 ADG1212, one 16:1 first-level mux and a channel buffer that drives the cable. Guard rings around every sense node driven from the follower output, adjustable VRST, 1k series resistor in the reset line. 12 V input from the lab supply, rails 5V_PIX, 5V_A and 10V5_SW (see Power), jumper to run the ADG1212 from 5 V for comparison. About 175 x 40 mm, 4 layers. Header with reset line and channel outputs, so bench instruments can also drive it without the controller.
- **Controller board.** RP2040 bare chip (QSPI flash, 12 MHz crystal, USB for programming and data), PIO generates the reset, mux addressing and CDS sample timing. 16:1 top-level mux, inputs 1 to 8 for the channels, the others for GND (offset), a precision divider from VREF (gain check), an SMA or header input (chain test with a known signal) and spares. ADC is the TI ADS8860 (16 bit, 1 MSPS, single-ended 0 to VREF, 59 pF sampling capacitor, 290 ns minimum acquisition, AVDD and DVDD 3.3 V, about 40 µV rms noise at VREF 5 V). Reference REF6050 (5 V, integrated buffer, input window 5.3 to 5.5 V so it gets its own 5.36 V rail with 352k 0.1 %, 47 µF at the REF pin), so the 4.0 V pixel output after reset fits the range. Own driver op-amp on 5 V plus RC kickback filter (C_FLT at least 20 x 59 pF, so 1 nF C0G, R about 100 to 200 Ω), simulated before layout. ESP32-C3-WROOM-02 module (instead of the MINI-1, KiCad has symbol and footprint) as WiFi coprocessor on UART, antenna at the outer board edge, data rate is only about 13 kB/s for 128 px at 50 lines/s. Buck converter 12 V to 3.3 V sized for about 1 A because of the roughly 350 mA transmit peaks, bulk capacitor at the module. Firmware transmits only between exposures, compare dark frames with WiFi on and off.
- **Power.** Full values in `docs/power-design.md`. The JFET gate-drain capacitance (about 1.5 pF) couples the drain supply onto the 3.7 pF sense node by about 40 %, and CDS passes 50 Hz and 100 Hz ripple, so the JFET drains get their own quiet and stiff rail (5V_PIX, no series resistance, plane along the line). Six TI TPS7A49 for all adjustable linear rails (5V_PIX, 5V_A and 10V5_SW on the focal plane board, 5V_A, 5V3_REF and 10V5_SW on the controller). The ADG1212 and MUX36S16 run from a regulated 10.5 V instead of raw 12 V. TI TPS62933F buck at 1.2 MHz (forced continuous mode) for 3V3_D, TI TPS7A2033 for the ADC AVDD. Each board has its own 12 V input with Schottky, PTC, SMAJ15A TVS and bulk capacitor, the ribbon cable carries signals and ground only.
- **Order of work.** Parts are chosen. Simulate the readout chain from pixel to ADC with these parts, complete the schematics, then layout, then one order for PCB and parts. Populate one channel first and measure it before populating the other 112 pixels.

## Build order

1. Single 3T pixel with one TEMD7000X01 in ngspice and KiCad (done). The separate hardware test board was skipped, its measurements (sense node capacitance, leakage, conversion gain, linearity, noise, full well) happen on the first populated channel.
2. Design one 16-pixel channel (pixels, first-level mux, buffer) as a KiCad hierarchical sheet and instance it 8 times for the full 128-pixel focal plane board.
3. Fab the full board but populate only one channel first. Debug timing, crosstalk and CDS on it, then populate the rest.
4. Camera body, lens mount and scan mechanics.
5. Calibration with dark frames, flat fields and per-pixel pointing.

Later extensions are multispectral rows under filter strips, time delay integration (TDI), and InGaAs diodes for SWIR.

## Key design concerns

- Leakage at the integration node (a few pF). JFET or low-leakage MOSFET followers and guarded layout.
- Mux settling sets the line rate. Buffer each pixel properly.
- kTC reset noise, handled by CDS.
- Fixed pattern noise between pixels, handled by calibration.

## Current status

- Experimented in iCircuit (iPad) with an LED driving a photodiode into an op-amp TIA. The TIA reads 0 V even with the photodiode linked to the LED as its light source. Likely cause is that iCircuit models the photodiode as light-dependent reverse leakage, so it needs reverse bias to produce current. Not yet confirmed.
- Single pixel simulated in ngspice (`sim/pixel_3t.cir`, schematic `sim/pixel_3t.svg`, models in `sim/models/pixel.lib`, how-to in `sim/README.md`). 5 V supply, 3.5 V reset level, 1 ms reset every 20 ms. Sense node about 3.7 pF with the ADG1212 and the board capacitance of the routed layout (0.45 pF effective with the bootstrapped guard under trace and cathode pad, 1 pF was the estimate before layout), so 250 pA gives about 1.26 V at the output in 18.8 ms, follower gain about 0.92, conversion gain about 43 nV per electron at the sense node and 39 nV at the output. Sensitivity drops about 2.8 % from 50 to 500 pA (junction capacitance and follower gain), to be handled by per-pixel calibration. Without the 1.2 pF switch capacitance it was about 8 %, the fixed capacitance dilutes the junction nonlinearity. Plots in `sim/plots/`. Full well about 3.3 V at the sense node, set by the photodiode clamping at about -0.5 V.
- Reset switch candidates compared in `sim/reset_compare.cir` (ideal, TMUX1112, ADG611, ADG1212).
- KiCad project `hardware/pixel-proto` created, own libraries in `hardware/lib` (`pushbroom.kicad_sym`, `pushbroom.pretty`, `3d/`), STEP and WRL files go through Git LFS.
- Pixel drawn in `pixel-proto.kicad_sch` and simulated in KiCad (setup in `pixel-proto.wbk`), result matches `sim/pixel_3t.cir` (reset level 3.47 V, 1.10 V swing at 250 pA). Own ADG1212 symbol in `pushbroom.kicad_sym`, four switch units plus a power unit, simulation model `ADG1212_CH` pre-assigned for unit A. KiCad simulation pitfalls are listed in `sim/README.md`. Remaining symbols (R, C, D_Photo, Q_NJFET_DGS, sources, power) still come from the global libraries.
- `hardware/pixel-proto` now serves as the simulated reference pixel. The board itself (focal plane and controller) goes into `hardware/line-sensor`, reusing the pixel as the core of the channel sheet.
- Readout chain simulated. Schematic plan for the focal plane board in `docs/schematic-plan.md` with the sheet overview `docs/schematic-hierarchy.svg`. Symbols for MUX36S16, OPA4323, OPA320, TPS7A49, SST4117 (DSG pinout, simulation model attached) and TEMD7000X01 (pin 1 cathode, simulation model attached) are in `pushbroom.kicad_sym`, together with copies of the generic symbols, previews in `docs/symbols/`. The TEMD7000X01 die sits 0.18 mm off centre towards the cathode, so within a sub-row all photodiodes have the same orientation. Row B is mirrored (cathodes away from row A) and placed 0.36 mm closer, so the dies stay exactly 3.81 mm apart.
- Focal plane board schematic drawn in `hardware/line-sensor` (generated, ERC clean, netlist checked net by net against `docs/schematic-plan.md`, exports in `docs/schematics/`). Waiting for Tom's review in KiCad. SMAJ15A symbol rebuilt as unidirectional (K = 1, A = 2).
- Controller board schematic drawn (ctrl_power, adc, mcu, wifi), ERC clean, every net checked against `docs/schematic-plan.md`, focal plane board unchanged by it. All controller nets carry a C_ prefix so the two boards only connect through the ribbon cable. Tom tidies the generated drawings visually in KiCad, from then on the KiCad files are the source.
- Footprints chosen and assigned for every part (`docs/footprints.md`). 0603 passives, leadless ICs where available (ADG1212 LFCSP-16, MUX36S16 WQFN-32, ADS8860 VSON-10, W25Q128JVPIQ WSON-8), everything SMD for one-sided hot-air reflow, 2.54 mm SMD IDC header for the ribbon. Own footprints for the TEMD7000X01 and the ADS8860 DRC package. Symbol pins renumbered for the leadless packages, exposed pads as hidden stacked pins, connectivity unchanged. Photodiodes lie with their pad axis in scan direction (2.6 mm pad span does not fit the 2.54 mm sub-row pitch along the line).
- PCB placement done and accepted by Tom (`docs/pcb-layout.md`). Pixel cell reworked for routing (ADG1212 rotated, gate swap of the switch units in the schematic, bootstrapped L2 guards under the sense nodes, focal plane board now 182 x 52.95 mm). Board is now 182 x 61.75 mm (J2 moved into a north strip with the power and buffer blocks, Tom's choice). Mux inputs reassigned for a crossing-free fan-in (table in docs/pcb-layout.md, the firmware needs it). The focal plane board is completely routed by the scripts in hardware/line-sensor/scripts. Mux input assignment chosen by the router, table in docs/pcb-layout.md. The controller is compacted to 90 x 46 mm and completely routed as well (fixed copper for the buck loop, USB-C and the RP2040 fanout with vias under the chip, router for the rest). The top level mux channel inputs were reversed in the schematic (S1 = CH8 ... S8 = CH1, the firmware needs this table). rebuild.sh regenerates the whole panel in about 11 minutes, DRC clean, 0 open connections, only 45 degree bends. Next is Tom's review of both boards in KiCad. Open items listed at the end of docs/pcb-layout.md. Panel of focal plane board (182 x 61.75 mm) and controller (90 x 46 mm) with mouse-bite tabs, JLCPCB 4 layer, one solid ground plane per board (controller partitioned analog/digital by placement, not split), 5V_PIX plane on In2 under the pixel array, ESP32 antenna at the controller edge with keep-out, net classes SENSE/PIX/ANALOG/POWER/GND. Pixel order per channel is A1 B9 A2 B10 ... A8 B16 (pixels 1 to 8 row A, 9 to 16 row B), the firmware has to read in this order. Split of work: Claude places and routes the critical parts (pixel array, sense node guards, analog path, power), Tom finishes the rest and reviews.
- Photodiode chosen is the Vishay TEMD7000X01 (0805, 0.23 mm², 350 to 1120 nm, about 2 pF junction capacitance at 0 V). The TEMD6200FX01 (eye-matched, 430 to 610 nm) was considered but dropped because of discontinuation notices and long lead times. LEDs as detectors were also considered and give roughly 100x less signal.
- Grayscale first. A screw-in UV/IR-cut filter on the lens removes the NIR response. Bench tests on the first channel run without a filter.
- Plan changed from a 32-pixel line on a full-frame SLR lens to 128 pixels on a 180 mm enlarger lens, built directly without an intermediate 8-pixel strip. Scanning with a turntable for testing, mirror scanner as a later upgrade. A sliding sensor in the focal plane was rejected because the image circle limits it to about 100 lines.
- Expected signal indoors (300 lx scene, f/5.6) is about 250 pA per pixel, so about 1 V swing in 20 ms on a 5 pF sense node. Outdoors is many times more.
- Mechanics started (`docs/mechanics.md`). Focus by moving the focal plane carriage, the lens plate stays in the front wall. First light lens is a cheap M42 standard lens (Helios 44-2 58 mm f/2 or similar) screwed directly into lens plate 1 (`mechanical/plate1_m42.scad`), no helicoid. Front wall drawn (`mechanical/front_wall.scad`, plate seat with light trap groove, rail seat, panel skirt, base inserts), assembly view in `mechanical/assembly.scad`. Next are the carriage, focus drive, back wall, panels and turntable base. The final lens is a large format 180 mm f/5.6 in a Copal 1 shutter (Sironar-N MC, Nikkor-W, Fujinon-W or Symmar-S MC), bought used when a good one turns up.
- Colour later via three rows under gel strips (each row spacing a multiple of the pitch, so the colour offsets are whole lines), plus a 3x3 colour matrix calibration.

## Environment

- Work happens on two machines, a Linux home PC and a Mac at work. Everything syncs through this Git repo (private for now, may go public later).
- KiCad for schematics, ngspice simulation and PCB. Same KiCad major version on both machines.
- All symbols, footprints and 3D models live in `hardware/lib/` and are referenced via `${KIPRJMOD}`, never global libraries.
- Python with uv for analysis (`analysis/`, pyproject.toml + uv.lock).
- PlatformIO in VS Code for firmware (`firmware/`).
- Licenses are CERN-OHL for hardware and MIT for code.

## Repo layout

```
hardware/pixel-proto/   KiCad project, single-pixel test board
hardware/line-sensor/   full line PCB (later)
hardware/lib/           own symbols, footprints, 3D models
mechanical/             OpenSCAD parts of the camera body (build.sh writes STL and renders)
sim/                    SPICE netlists and models
firmware/               PlatformIO project
analysis/               Python characterization and reconstruction
docs/                   notes, measurement logs, datasheet links
```

## Conventions

- Pull at the start of a session, commit and push at the end. Never work on both machines unsynced, schematic merges are painful.
- Tag every board sent to fab, e.g. `pixel-proto-v0.1`.
- Datasheets as links in `docs/`, not PDFs in the repo. Large binaries via Git LFS.
- Never commit keys, invoices or personal data.
- No AI attribution or co-author lines in commit messages or PR descriptions.

## How I like to work

- Explain design choices with the actual numbers (currents, time constants, noise), not just rules of thumb.
- PCB traces only run at 0, 45 and 90 degrees, and every bend is 45 degrees (no 90 degree corners), also for short pad-to-via stubs.
- In schematics, parts that sit close together are connected by real wires. Net labels are only for connections over a distance (for example the 16 follower outputs to the mux), sheet pins and connectors.
- Everything must be human readable without running tools. Every simulation gets an SVG of its circuit (`sim/<name>.svg`) and SVG plots of its results (`sim/plots/`, made by `sim/plot_sim.py`), both committed. Design decisions go into `docs/` as readable text or drawings.
- When writing text for me (README, docs), keep it plain. No em dashes, and avoid colons in running prose.
