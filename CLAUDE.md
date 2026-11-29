# Pushbroom Camera

Hobby electronics project. A self-built pushbroom (line-scan) camera made from my own discrete pixels, inspired by orbital line-scan cameras like LROC NAC. The goal is to actually design the circuits myself, not to wire up finished modules.

## About me

I'm Tom, an electrical engineer (B.Sc./M.Sc. Paderborn) doing a PhD in planetary science image analysis. I have done PCB design, CST EM simulation, Class-E amplifiers and lab measurements before, so skip beginner explanations. Analog image sensor design is new to me.

## Architecture (planned)

- **Focal plane.** One row of small SMD photodiodes on a PCB. At 1.27 mm pitch, 32 pixels span about 4 cm (old full-frame SLR lens), 64 pixels about 8 cm (medium format lens).
- **Pixel.** 3T active pixel. Photodiode (anode to ground, cathode on the sense node), reset transistor from supply to sense node, source follower. With a single row the select transistor is replaced by an analog multiplexer.
- **Readout chain.** Analog mux, correlated double sampling (CDS), programmable gain stage, 16-bit SAR ADC, microcontroller.
- **Scanning.** Stepper turntable for panoramas, or a linear stage moving the target. One step equals one image line.

## Build order

1. Breadboard and simulate a single 3T pixel. Measure linearity, dark current, noise and full well.
2. 8-pixel strip with mux and CDS to sort out timing and crosstalk.
3. Full line PCB with lens mount and scan mechanics.
4. Calibration with dark frames and flat fields.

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
- Expected signal indoors (300 lx scene, f/2.8) is about 1 nA per pixel, so about 4 V swing in 20 ms on a 5 pF sense node. Exposures of 5 to 10 ms are likely enough.
- 0805 parts do not fit a single row at 1.27 mm pitch. The 8-pixel strip uses 2.54 mm pitch. The full line will use two staggered rows offset by one pitch, re-interleaved in software.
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

## How I like to work

- Explain design choices with the actual numbers (currents, time constants, noise), not just rules of thumb.
- When writing text for me (README, docs), keep it plain. No em dashes, and avoid colons in running prose.
