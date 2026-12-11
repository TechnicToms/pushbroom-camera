# Firmware plan

How the camera is operated and what the firmware on the RP2040 and the ESP32-C3 and the host software have to do. Written 2026-12-06 before any firmware exists, as the reference for the PlatformIO projects in `firmware/` and the host tools in `analysis/`.

## Overview

```
  PC (Python host tool)
   |  USB-C, two serial ports            or   WiFi, TCP
   |                                           |
  RP2040  <---------- UART 921600 ---------->  ESP32-C3
   |  PIO: RST, A0-A3, B0-B3, ADC, STEP/DIR       (transparent bridge, no image logic)
   |
  focal plane board (ribbon)      turntable driver (TMC2209)
```

- The **RP2040** does everything with timing in it. Its PIO drives reset, both mux levels, the ADC and the stepper, so exposures and motor steps are locked together. A scan is one command, after which the board runs alone and sends one packet per line.
- The **ESP32-C3** only bridges the same byte stream between its UART and a TCP socket. The host tool works the same over USB and WiFi.
- The **host** builds the image. It reorders the pixels, shifts sub-row B by its 3 lines, applies darks and flats and writes FITS files. The firmware stays small, and the pixel mapping lives in one documented place.

## Operating modes

| Mode | Purpose | What runs | Host shows or saves |
| --- | --- | --- | --- |
| 1 Live line | focusing, pointing, exposure setting | lines at a fixed position, continuously, motor still | line profile, scrolling waterfall, a focus figure (sum of squared neighbour differences), saturation count |
| 2 Scan | images | N lines with M microsteps between them, turntable now, mirror later | FITS file per scan, preview while it runs |
| 3 Calibration | darks, flats, linearity, photon transfer | like scan or live, with fixed settings and many repeats | stacks of lines, mean and variance per pixel |
| 4 Chain test | electronics without pixels, first channel bring-up | top mux on S9 to S16, or one fixed pixel sampled continuously | ADC values, noise, waveforms |

**Mode 1, live line.** The board repeats reset, reset scan, integration and signal scan without moving the motor. You turn the focus tube of the lens until the focus figure peaks. With the DIY lens at f/11 the depth of focus is about ±5.5 mm, so the peak is broad. Focus at f/8 (±4 mm), then change the stop.

**Mode 2, scan.** Parameters are the number of lines, microsteps per line (18.5 for one IFOV of the 175 mm DIY lens on the 1:5 belt, so 18 gives lines 3 % finer than the IFOV and the host resamples), direction, integration time and settle time. Always approach the start position from the same side (backlash), so the firmware first moves a few lines past the start and back. The mirror scanner later uses the same mode with about 9 microsteps per line.

**Mode 3, calibration.** No new firmware function, only fixed settings and repeats, with the host doing the statistics.
- Darks with the lens cap on. Run them with the motor enabled and disabled, WiFi on and off, and USB on battery and on a charging laptop, to see each disturbance (CLAUDE.md, EMI).
- Flats on a diffuser or opal glass in front of the lens.
- Exposure sweep for linearity.
- Photon transfer curve (variance against mean on a flat) for the conversion gain in electrons per count. Compare it with 39 nV per electron at the output from the simulation.

**Mode 4, chain test and probe.**
- Chain test. The top mux is set to S9 (C_GND, offset), S10 (VREF/2, gain, expect 32768 counts plus the divider tolerance), S11 (SMA, known signal) or S12 to S16 (spare header). The ADC samples it at a set rate. The ADC noise alone should come out near 40 µV rms, which is 0.5 LSB at 76 µV per LSB.
- Probe. The first-level mux holds one pixel address, and the top mux one channel. The ADC samples at up to 1 MS/s in bursts that fit the RAM (about 100 000 samples), or streams at up to about 300 kS/s (600 kB/s over USB), with RST pulsed or held as commanded. This is the tool for the first populated channel. It shows the reset level, kTC noise, settling after mux switching, charge injection, and leakage as the slope in the dark.

## One line, step by step

The timing comes from the simulations (sim/readout_first_level.cir, sim/readout_adc.cir, numbers in CLAUDE.md).

| Step | Time | What happens |
| --- | --- | --- |
| move | about 4 ms | 18 microsteps at about 5 kHz, motor enabled |
| settle | to be measured, start with 10 ms | turntable stops ringing |
| reset | 1 ms | RST high, all 128 sense nodes go to VRST |
| reset scan | 1.0 ms | 16 addresses, 62 µs each (17.5 µs first level settling with margin), in each the 8 channels through the top mux, one 3 µs ADC slot each |
| integration | default 18.8 ms, settable | photodiodes discharge the sense nodes |
| signal scan | 1.0 ms | same order as the reset scan |
| send | under 1 ms | packet out over USB or UART, while the next move runs |

That is about 36 ms with a 10 ms settle, inside the 45 ms planned per line.

The pixel reads are non-destructive (3T pixel). The effective integration time is the time from the reset sample to the signal sample of the same pixel. Both scans run in the same order, so it is the same for all 128 pixels. The shortest integration is about one scan (1 ms), the longest is set by dark current and full well.

**Correlated double sampling.** Light discharges the sense node, so the signal sample is lower than the reset sample. The CDS value is reset minus signal, as uint16 clipped at 0. The reset level sits near 4.0 V (52 400 counts at VREF 5 V) and the signal never goes below about 0.5 V, so the difference fits easily. For the first channel the firmware sends both raw samples, so CDS and kTC noise can be studied offline. CDS on the board is a setting for later, when the data rate matters.

## Pixel order

The firmware sends samples in acquisition order. For address k = 1 to 16 (A3..A0 = k − 1) and top mux input j = 1 to 8, it sends one sample. The host maps them to the line.

1. Channel = 9 − j (S1 is CH8, S8 is CH1, docs/pcb-layout.md).
2. Pixel within the channel = (6, 5, 7, 13, 14, 8, 15, 16, 12, 11, 4, 10, 3, 9, 2, 1)[k − 1], from the router-chosen mux inputs in docs/pcb-layout.md.
3. Pixels 1 to 8 are sub-row A, 9 to 16 sub-row B. Along the line the order is A1 B9 A2 B10 ... A8 B16, so position = 2 (p − 1) for p ≤ 8 and 2 (p − 9) + 1 for p ≥ 9.
4. Line position = 16 (channel − 1) + position, 0 to 127. Channel 1 is at the top of the line in the camera (docs/mechanics.md). Whether that is the top of the image depends on the lens (it inverts) and is fixed once in the host.
5. Sub-row B lies 3.81 mm, 3 lines, behind sub-row A in scan direction. The host shifts row B by +3 or −3 lines depending on the scan direction. The first and last 3 lines of a scan have only half the pixels.

This mapping lives in one Python module in `analysis/`. If the board changes, only that table changes.

## USB

The RP2040 appears as one USB device with two serial ports (CDC, through TinyUSB).

| Port | Use |
| --- | --- |
| 0, camera | commands from the host as text lines, everything from the camera as framed binary packets |
| 1, ESP bridge | USB to UART bridge to the ESP32-C3, for esptool and the ESP log |

**Commands** are short text lines, for example `SCAN lines=889 step=18 dir=+ int_us=18800 settle_ms=10`, `LIVE int_us=5000`, `CHAIN in=10 n=10000`, `PROBE addr=6 ch=4 rate=200000 rst=pulse`, `STOP`, `STATUS`. Each gets a reply packet (OK or error with text).

**Packets**, little endian:

| Field | Bytes | Content |
| --- | --- | --- |
| magic | 4 | `PBL1` |
| type | 1 | line, chain or probe samples, status, text |
| flags | 1 | raw or CDS, saturated pixels present, motor was enabled, WiFi active, sequence gap |
| payload length | 2 | bytes |
| sequence number | 4 | counts every packet, the host sees losses |
| line index | 4 | within the scan |
| motor position | 4 | microsteps, signed, from the home of this power-up |
| timestamp | 8 | µs since power-up |
| integration time | 4 | µs, measured from the PIO timing |
| temperature | 2 | RP2040 internal sensor, 0.01 °C (rough, but shows warm-up) |
| payload | 256 or 512 | 128 CDS values or 2 x 128 raw values, uint16, acquisition order |
| CRC32 | 4 | over everything before it |

At the line rates of the turntable this is under 15 kB/s with raw samples, compared with about 1 MB/s of USB full speed.

**Ground loop.** USB connects the controller ground to the PC. A laptop on its charger plus the earthed lab supply closes a loop through the analog ground. For dark frames use the laptop on battery, a USB isolator (ADuM3160 based, full speed), or WiFi. Mode 3 measures the difference.

## ESP32-C3

**Wiring** (docs/schematic-plan.md). The ESP UART0 (IO20 RXD, IO21 TXD) is on RP2040 GPIO0 and GPIO1. ESP_EN on GPIO15 is the reset, ESP_BOOT on GPIO16 drives the IO9 boot strap (10k pull-up, low means download mode). The ESP's own USB pins IO18 and IO19 are not connected.

**Flashing through the RP2040.** Port 1 of the RP2040 is a USB to UART bridge. esptool, which PlatformIO calls for the ESP, toggles DTR and RTS to reset the ESP into its bootloader, as on an ESP dev board. The RP2040 turns these into ESP_EN and ESP_BOOT with the usual two-transistor auto-reset logic, done in software.
- The bridge follows the baud rate the host sets. esptool syncs at 115200 and then switches to 460800 or 921600. About 1 MB takes 15 to 20 s at 921600.
- While the bridge is in use the camera functions pause.
- In the ESP's PlatformIO project, `upload_port` is set to port 1.
- After a reset the ESP ROM prints boot messages on the same UART at 115200. The RP2040 ignores them until the ESP firmware reports ready. The packet framing with CRC handles any leftover bytes.
- Fallback when the RP2040 firmware is broken. Hold BOOTSEL, power up, drag a UF2 onto the drive, then flash the ESP through it again. SWD on J1201 is a second way into the RP2040.
- Once our ESP firmware runs, updates over WiFi (OTA) are possible but optional. USB stays the reference path.

**ESP firmware.** It does only these things.
- Joins a WiFi network as a station, or opens its own access point in the field (configurable).
- Serves one TCP port that carries the camera stream, the same commands and packets as USB port 0. The host connects to either a serial port or a socket.
- Optionally a small status web page (battery voltage later, link quality, last line).

**UART speed and timing.** 921600 baud gives about 92 kB/s, 2.7 times the 34 kB/s of raw lines at 15 ms per line (mirror scanner). The RP2040 sends a line packet right after the signal scan, so the ESP transmits during the next move and settle. As an access point the ESP sends a beacon every 102 ms whatever we do. As a station it transmits mostly when it has data. Which disturbs the dark frames more is a mode 3 measurement.

## Pin states and start-up details

From the pre-order review (2026-12-06), for the RP2040 firmware.

- **RP2040 pads reset with their pull-down enabled** (50 to 80 kΩ). Against the 10k pull-ups, ESP_EN and ESP_BOOT still sit at 2.75 V or more, above the ESP32-C3 input high of 0.75 x 3.3 V = 2.48 V, so the ESP boots normally while the RP2040 starts. The margin is only about 0.3 V, so do not add load to these lines.
- **ESP_EN** is driven like an open-drain output: drive low to reset, then switch to input and let the 10k and 1 µF bring it up (about 10 ms). Driving it high hard would dump the 1 µF into the pin.
- **Download mode**: hold ESP_BOOT (IO9) low until at least 3 ms after EN has crossed its threshold (WROOM-02, strapping hold time), so about 20 ms after releasing EN.
- **UART_RX (GPIO1)** gets its internal pull-up. While the ESP is in reset its TXD floats, and the default pull-down would look like a break.
- **ADS8860 DIN (GPIO14)** is held high, so the ADC runs in 3-wire CS mode (DIN high at the rising CONVST edge selects CS mode, SBAS569B 8.4). It starts low after reset, which selects daisy-chain mode until the firmware sets it.
- **B0 to B3** (top mux address) and A0 to A3 stay low until about 50 ms after boot, when all rails are up. The top mux enable sits on C_3V3, its supply C_10V5 comes up in 1.4 ms (C1021 = 1 nF), before C_3V3 (4.8 ms).
- **MOT_EN** sits at 2.76 V while the RP2040 boots (its pull-down against the 10k pull-up behind 1k). That keeps a TMC2209 with 3.3 V logic disabled. With 5 V logic (VIO) it would not, so run the driver logic from 3.3 V.

## Stepper

STEP, DIR and MOT_EN come from PIO and GPIO (17, 18, 19). The TMC2209 runs standalone. Microstepping (16x) and the current are set on the driver board (MS pins, VREF trimmer), its UART is not wired. MOT_EN is active low and pulled high on the controller, so the motor is off until the firmware enables it.

The motor stays enabled during exposures. 18 microsteps per line is not a multiple of a full step (16), so the commanded position usually lies between full steps. Disabled, the detent torque pulls the rotor towards the nearest full step, up to half a full step away (0.9° at the motor, 0.18° at the table, almost half a line). Whether the enabled driver disturbs the dark frames is measured in mode 3. If it does, the next steps are StealthChop (the standalone default of most TMC2209 boards) and a lower holding current.

## Host tool

A Python package in `analysis/` (uv), with a command line tool and a live viewer.
- Talks to a serial port (pyserial) or a TCP socket, with the same protocol.
- Checks CRC and sequence numbers and reports lost lines.
- Live viewer for modes 1 and 4 (pyqtgraph), with line profile, waterfall, focus figure and histogram.
- Saves each scan as FITS (astropy). The primary HDU holds the image, the raw cube (2 x lines x 128) goes in a second HDU when raw samples were sent. A table HDU holds the per-line header (motor position, timestamp, integration, flags, temperature). The FITS header holds settings, lens, focus dial reading (typed in), firmware versions and date.
- The pixel mapping, row B shift, dark and flat correction live in their own modules, so they can be tested without hardware.

## Projects and order of bring-up

```
firmware/rp2040/     PlatformIO, arduino-pico core (TinyUSB composite CDC, PIO), 16 MB flash
firmware/esp32c3/    PlatformIO, espressif32, Arduino or ESP-IDF
analysis/            host package and command line tool
```

This order follows the population of the first channel.

1. RP2040 blinks the LED and answers `STATUS` on USB port 0.
2. ESP bridge on port 1, flash a test firmware onto the ESP, see its log.
3. ADC through PIO, mode 4 chain test on S9 (offset, noise) and S10 (gain).
4. RST and the mux addresses from PIO, checked with the scope on the ribbon header J2.
5. Populate one channel (4 or 5, in the middle of the line). Probe mode on one pixel (reset level, leakage, kTC).
6. Full line readout and CDS, mode 1 with the DIY lens and its focus tube.
7. Stepper and mode 2, first panorama.
8. ESP firmware with the TCP bridge, the same scans over WiFi, then dark frame comparisons in mode 3.
