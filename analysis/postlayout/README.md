# Post-layout extraction

Capacitances of the 128 sense nodes and PIX nodes of the focal plane board, taken from the routed copper. Results and method in `docs/post-layout-analysis.md`, per-pixel tables in `docs/post-layout/`.

## Run

From this folder, with the board you want to analyse. Everything except the first step runs with uv.

```
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3   # Mac
mkdir -p out && cd out
$KPY ../export_geometry.py "../../../hardware/line-sensor/line-sensor.kicad_pcb"      # geom.json, about 10 s
uv run --with numpy --with scipy --with shapely python ../extract.py sense   # sense.json, about 25 min
uv run --with numpy --with scipy --with shapely python ../extract.py pix     # pix.json, about 2 h
cd ../../.. && ngspice -b sim/postlayout_pixel.cir && cd analysis/postlayout/out
uv run --with numpy python ../sense_sum.py     # sense_nodes.csv
python3 ../pix_sum.py                          # pix_lines.csv
cp sense_nodes.csv pix_lines.csv ../../../docs/post-layout/
cd ../../.. && ngspice -b sim/postlayout_first_level.cir && uv run analysis/postlayout/plots.py
```

`out/` is not committed.

## Files

| File | What |
| --- | --- |
| `export_geometry.py` | KiCad Python, pads, tracks, vias and zone fills of all four layers as polygons |
| `geo.py` | polygons per layer and net (shapely) |
| `fd2d.py` | 2D electrostatic cross-section solver for the JLC04161H-7628 stackup, `uv run python fd2d.py` checks it against the Hammerstad-Jensen microstrip formula |
| `extract.py` | samples cross-sections along every trace and pad of a net and sums the capacitances per neighbour |
| `sense_sum.py`, `pix_sum.py` | per-pixel tables |
| `adc_paths.py` | KiCad Python, pad to pad track lengths in the ADC input and reference path |
| `plots.py` | the plots in `sim/plots/postlayout_*.svg` |
