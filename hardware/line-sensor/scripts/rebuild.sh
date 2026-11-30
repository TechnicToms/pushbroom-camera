#!/bin/bash
# Regenerates line-sensor.kicad_pcb from the schematic: placement, outline and planes, pixel cells,
# In2 buses, mux band, PIX lines. Overwrites the board, so only use it while the layout is still generated.
set -e
D=$(cd "$(dirname "$0")" && pwd)
cd "$D/.."
TMP=$(mktemp -d)
kicad-cli sch export netlist --format kicadxml -o $TMP/net.xml line-sensor.kicad_sch > /dev/null
python3 $D/layout.py $TMP/net.xml line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/board.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/route_pix.py line-sensor.kicad_pcb 1 2 3 4 5 6 7 8 2>&1 | grep -v "swig/python" | tail -1 || true
python3 $D/route_bus.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/route_mux.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/route_local.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/gridroute.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/gnd_fanout.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/stitch.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/route_rest.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | grep -E "routed|removed|FAIL" | tail -4
python3 $D/cleanup_vias.py line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
python3 $D/netclasses.py line-sensor.kicad_pro > /dev/null
