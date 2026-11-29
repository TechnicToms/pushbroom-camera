# Pushbroom Camera

A line-scan camera built from scratch out of discrete parts. One row of SMD photodiodes on a PCB forms the focal plane, and the second image dimension comes from motion, either a stepper turntable for panoramas or a linear stage moving the target. Every step of the mechanics gives one line of the image. The same principle as the orbital pushbroom imagers like LROC NAC, just a few orders of magnitude slower and on my desk.

The point of the project is to design the analog chain myself. No finished camera modules, no sensor breakout boards. Each pixel is a classic 3T active pixel built from a photodiode, a reset transistor and a source follower, read out through an analog mux, correlated double sampling, a programmable gain stage and a 16-bit SAR ADC into a microcontroller.

## Why discrete pixels

Mostly because I want to understand what actually limits an image sensor. Dark current, kTC noise, mux settling, fixed pattern noise. On an integrated sensor all of that is hidden. With a pixel made of parts I can pick I get to probe every node, break things on purpose and measure the consequences. The resolution will be terrible and that is fine.

At 1.27 mm pixel pitch a row of 32 pixels is about 4 cm wide, which matches the image circle of an old full-frame SLR lens. 64 pixels need roughly 8 cm and a medium format lens.

## Status

Early. I am still in simulation, working out the single 3T pixel before anything gets soldered. The rough plan is

1. Breadboard and simulate one pixel. Measure linearity, dark current, noise and full well.
2. An 8-pixel strip with mux and CDS to sort out timing and crosstalk.
3. The full line PCB with lens mount and scan mechanics.
4. Calibration with dark frames and flat fields.

Ideas for later include multispectral rows under filter strips, time delay integration and InGaAs diodes for SWIR. That is far away.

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

Schematics and boards are done in KiCad, simulation in ngspice. All symbols, footprints and 3D models live in `hardware/lib/` and are referenced through `${KIPRJMOD}`, so the projects open cleanly on any machine without touching global libraries. The analysis code uses Python with uv, the firmware is a PlatformIO project.

## License

Hardware is licensed under CERN-OHL-W 2.0 (see `hardware/LICENSE`), everything else under MIT (see `LICENSE`).
