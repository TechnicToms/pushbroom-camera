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

The line has 128 pixels at 1.27 mm effective pitch, so it is 162.6 mm long and sits behind a 180 mm enlarger lens made for 5x7 film. A 360° panorama on the turntable comes out at about 128 x 891 pixels.

## Status

Design phase. The single pixel and the readout chain are simulated, every part is chosen and the power supply is worked out. Next is the KiCad schematic of the 128-pixel line. The plan is

1. Simulate the pixel and the readout chain (done, see `sim/`).
2. Draw and lay out the focal plane board with all 128 pixels and the snap-off controller board on one panel.
3. Populate one channel of 16 pixels first, measure leakage, conversion gain and noise, then the other 112.
4. Lens, camera body and turntable.
5. Calibration with dark frames and flat fields.

Ideas for later include multispectral rows under filter strips, time delay integration and InGaAs diodes for SWIR. That is far away.

## Where to look

Everything is meant to be readable without running any tools.

- `docs/system-architecture.svg` shows the whole camera and the readout sequence of one line.
- `docs/optics-layout.svg` shows lens, body, scanning and the staggered photodiode rows.
- `docs/power-design.md` has every supply rail with its values and the reasons behind them.
- `docs/schematic-plan.md` and `docs/schematic-hierarchy.svg` describe the schematic sheet by sheet.
- `sim/README.md` explains the simulations, `sim/plots/` has their results.
- `CLAUDE.md` keeps the current design decisions in one place.

## Repo layout

```
hardware/pixel-proto/   KiCad project, single reference pixel, simulated in KiCad
hardware/line-sensor/   focal plane board and controller (in progress)
hardware/lib/           own symbols, footprints, 3D models
sim/                    SPICE netlists, models, circuit drawings and result plots
firmware/               PlatformIO project
analysis/               Python characterization and reconstruction
docs/                   design notes, drawings, datasheet links
```

Schematics and boards are done in KiCad, simulation in ngspice. All symbols, footprints and 3D models live in `hardware/lib/` and are referenced through `${KIPRJMOD}`, so the projects open cleanly on any machine without touching global libraries. The analysis code uses Python with uv, the firmware is a PlatformIO project.

## License

Hardware is licensed under CERN-OHL-W 2.0 (see `hardware/LICENSE`), everything else under MIT (see `LICENSE`).
