# Layout scripts

The focal plane board layout is generated from the schematic by these scripts (KiCad 10 Python API).
`rebuild.sh` runs them in order and **overwrites** `line-sensor.kicad_pcb`, so it is only for the phase in
which the layout is still generated. Once the board is edited by hand, the board file is the source.

| Script | Does |
| --- | --- |
| `layout.py` | footprints from the netlist, placement of both boards, writes `geom.py` |
| `board.py` | outline, mouse bites, mounting holes, planes, antenna keep-out |
| `route_pix.py` | pixel cells: sense nodes on L1, bootstrapped guards on L2, fan-out vias |
| `route_bus.py` | VRST / RST buses on In2, VDD_SW pour |
| `route_mux.py` | address bus A0..A3 on In2 with taps under the muxes, mux GND |
| `gridroute.py` | two-layer grid router for the PIX lines (0.1 mm grid, 45 degree bends only) |
| `gnd_fanout.py` | GND via stubs for every unconnected GND pad (not yet run) |
| `stitch.py` | GND stitching vias along the board edges (not yet run) |
| `netclasses.py` | net classes and JLCPCB rules into the project file |
| `prep_dsn.py`, `import_ses.py` | Freerouting job preparation and import with 45 degree chamfers |
