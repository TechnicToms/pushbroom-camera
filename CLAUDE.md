# Pushbroom Camera

Hobby electronics project. A self-built pushbroom (line-scan) camera made from my own discrete pixels, inspired by orbital line-scan cameras like LROC NAC. The goal is to actually design the circuits myself, not to wire up finished modules.

## About me

I'm Tom, an electrical engineer (B.Sc./M.Sc. Paderborn) doing a PhD in planetary science image analysis. I have done PCB design, CST EM simulation, Class-E amplifiers and lab measurements before, so skip beginner explanations. Analog image sensor design is new to me.

## Architecture (planned)

- **Focal plane.** 128 Vishay TEMD7000X01 photodiodes (0805) at 1.27 mm effective pitch, so the line is 162.6 mm long. The 0805 packages do not fit one row at that pitch, so they sit in two staggered sub-rows. Each sub-row has 2.54 mm pitch, the second is offset by 1.27 mm along the line and 3.81 mm in scan direction (3 lines), re-interleaved in software. Check the sub-row spacing against the datasheet land pattern.
- **Optics.** 150 mm f/5.6 enlarger lens (Componon-S, El-Nikkor or Rodagon class, M39 thread) with an image circle of at least 165 mm. IFOV is 8.5 mrad (0.485°), line FOV 57°. Screw-in UV/IR-cut filter in front. Light-tight box (about 200 x 200 x 180 mm) with matte black interior and baffles, focal plane about 150 mm behind the lens on a short focus rail (about 20 mm travel). Depth of focus about ±2.8 mm, hyperfocal distance about 8 m. Drawing in `docs/optics-layout.svg`.
- **Pixel.** 3T active pixel. Photodiode (anode to ground, cathode on the sense node), reset transistor from supply to sense node, source follower. With a single row the select transistor is replaced by an analog multiplexer.
- **Readout chain.** Two-level analog mux (8 x 16:1 low-leakage parts such as ADG1606, each followed by a buffer, then 8:1), correlated double sampling (CDS), programmable gain stage, 16-bit SAR ADC, microcontroller. About 10 µs settling per pixel gives about 1.3 ms readout per line. Focal plane board (about 175 x 40 mm, 4 layers for guarding) and readout board are separate.
- **Scanning.** Stepper turntable for panoramas, or a linear stage moving the target. One step equals one image line, 0.485° with the 150 mm lens. A 1:5 belt reduction with 16x microstepping gives 21.6 microsteps per line, resampled in software. Rotate about the lens entrance pupil (no-parallax point). Stop and stare, so the exposure starts after the mechanics settle. A 360° panorama is about 128 x 742 px.

## Build order

1. Single 3T pixel with one TEMD7000X01, in ngspice and on a small test board. Measure sense node capacitance, leakage, conversion gain, linearity, noise and full well. This fixes the follower part and reset timing for all 128 pixels.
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
- Next step is the transistor-only 3T pixel in simulation. Suggested starting values are 5 V supply, 1 ms reset pulse every 20 ms, sense node capacitance scaled so the expected photocurrent gives about 2 V of swing per exposure, source follower load of 10k to 100k.
- Photodiode chosen is the Vishay TEMD7000X01 (0805, 0.23 mm², 350 to 1120 nm, about 2 pF junction capacitance at 0 V). The TEMD6200FX01 (eye-matched, 430 to 610 nm) was considered but dropped because of discontinuation notices and long lead times. LEDs as detectors were also considered and give roughly 100x less signal.
- Grayscale first. A screw-in UV/IR-cut filter on the lens removes the NIR response. Bench tests on pixel-proto run without a filter.
- Plan changed from a 32-pixel line on a full-frame SLR lens to 128 pixels on a 150 mm enlarger lens, built directly without an intermediate 8-pixel strip.
- Expected signal indoors (300 lx scene, f/5.6) is about 250 pA per pixel, so about 1 V swing in 20 ms on a 5 pF sense node. Outdoors is many times more.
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
- When writing text for me (README, docs), keep it plain. No em dashes, and avoid colons in running prose.
