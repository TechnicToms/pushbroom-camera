<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/logo-dark.svg">
    <img src="docs/logo/logo.svg" alt="pushbroom-camera logo, a push broom sweeping a row of pixels" width="160">
  </picture>
</p>

# Pushbroom Camera

A line-scan camera built from scratch out of discrete parts. One row of SMD photodiodes on a PCB forms the focal plane, and the second image dimension comes from motion, either a stepper turntable for panoramas or a linear stage moving the target. Every step of the mechanics gives one line of the image. The same principle as the orbital pushbroom imagers like LROC NAC, just a few orders of magnitude slower and on my desk.

The point of the project is to design the analog chain myself. No finished camera modules, no sensor breakout boards. Each pixel is a classic 3T active pixel built from a photodiode, a reset switch and a JFET source follower. The pixels are read out through two levels of analog multiplexers and a 16-bit SAR ADC into an RP2040, with correlated double sampling done in firmware.

## Why discrete pixels

Mostly because I want to understand what actually limits an image sensor. Dark current, kTC noise, mux settling, fixed pattern noise. On an integrated sensor all of that is hidden. With a pixel made of parts I can pick I get to probe every node, break things on purpose and measure the consequences. The resolution will be terrible and that is fine.

The line has 128 pixels at 1.27 mm effective pitch, so it is 162.6 mm long. The lens is self-built too, one stock plano-convex lens with a printed stop in front of it, the way 19th century landscape lenses were made. With pixels this large a single lens at f/11 is sharp enough over the whole 55° line. A 360° panorama on the turntable comes out at about 128 x 863 pixels.

## Status

The electronics are designed and laid out, the camera body is drawn, nothing is built yet.

- The single pixel and the readout chain are simulated in ngspice, with the capacitances extracted from the routed layout fed back into the simulations.
- Schematics of the focal plane board (128 pixels in 8 channels) and the controller (RP2040, 16-bit ADC, ESP32 for WiFi) are complete and ERC clean.
- Both boards are placed and routed on one panel, DRC clean with no open connections. The sense nodes are guarded by a bootstrapped copper patch under trace and photodiode pad. A parts list for the order is in `hardware/line-sensor/order.csv`.
- The lens is ray traced, one 2 inch plano-convex lens of 175 mm with the stop 25 mm in front gives spots of 0.3 to 0.8 mm along the line at f/11.
- The camera body is a box with the focal plane board fixed on the back wall and the lens in a threaded focus tube in the front. Walls, lens plate, focus tube, stops and slit mask are OpenSCAD parts for printing, the panels are cut by hand from templates.

The plan from here

1. Fab outputs (Gerbers, drill files, stencil) and the order of boards, parts and printed parts.
2. Populate one channel of 16 pixels in the middle of the line first, measure leakage, conversion gain and noise, then the other 112.
3. Firmware for the RP2040 (reset and mux timing in PIO, correlated double sampling, USB and WiFi).
4. First light with the DIY lens, then the turntable base.
5. Calibration with dark frames and flat fields.

Ideas for later include multispectral rows under filter strips, time delay integration and InGaAs diodes for SWIR. That is far away.

## Where to look

Everything is meant to be readable without running any tools.

- `docs/system-architecture.svg` shows the whole camera and the readout sequence of one line.
- `docs/optics-layout.svg` shows lens, body, scanning and the staggered photodiode rows.
- `docs/power-design.md` has every supply rail with its values and the reasons behind them.
- `docs/firmware-plan.md` describes how the camera is operated (live line, scan, calibration, chain test), the USB and WiFi data path, the line packet format and how the ESP32 is flashed through the RP2040.
- `docs/protection.md` lists what protects the boards against wrong supplies, ESD, wiring faults and one board being powered without the other.
- `docs/schematic-plan.md` and `docs/schematic-hierarchy.svg` describe the schematic sheet by sheet, `docs/schematics/` has the exported sheets.
- `docs/pcb-layout.md` explains the board layout, `docs/post-layout-analysis.md` the capacitances extracted from it.
- `docs/ordering.md` and `hardware/line-sensor/order.csv` list the parts to order.
- `docs/optics.md` explains the DIY lens with its ray trace, `docs/mechanics.md` the camera body, focus tube and lens plate with renders of every part.
- `sim/README.md` explains the simulations, `sim/plots/` has their results.
- `CLAUDE.md` keeps the current design decisions in one place.

## Repo layout

```
hardware/pixel-proto/   KiCad project, single reference pixel, simulated in KiCad
hardware/line-sensor/   focal plane board and controller on one panel, routed by scripts
hardware/lib/           own symbols, footprints, 3D models
mechanical/             OpenSCAD parts of the camera body, build.sh writes STL, templates and renders
sim/                    SPICE netlists, models, circuit drawings and result plots
firmware/               PlatformIO project
analysis/               Python characterization and reconstruction
docs/                   design notes, drawings, datasheet links
```

Schematics and boards are done in KiCad, simulation in ngspice, mechanics in OpenSCAD. All symbols, footprints and 3D models live in `hardware/lib/` and are referenced through `${KIPRJMOD}`, so the projects open cleanly on any machine without touching global libraries. The analysis code uses Python with uv, the firmware is a PlatformIO project.

## License

Hardware is licensed under CERN-OHL-W 2.0 (see `hardware/LICENSE`), everything else under MIT (see `LICENSE`).
