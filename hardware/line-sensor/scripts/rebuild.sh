#!/bin/bash
# Regenerates line-sensor.kicad_pcb from the schematic: placement, outline and planes, pixel cells,
# In2 buses, mux band, PIX lines. Overwrites the board, so only use it while the layout is still generated.
set -e
# fixed hash seed: Python otherwise orders sets and dicts differently in every run, and the routers would not
# reproduce a result found with a given RC_SEED
export PYTHONHASHSEED=0
D=$(cd "$(dirname "$0")" && pwd)
cd "$D/.."
TMP=$(mktemp -d)
# a Python with the pcbnew module: the system python3 on Linux, the one inside KiCad.app on the Mac
PY=python3
if ! $PY -c "import pcbnew" 2>/dev/null; then
    PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
fi
kicad-cli sch export netlist --format kicadxml -o $TMP/net.xml line-sensor.kicad_sch > /dev/null
$PY "$D/layout.py" $TMP/net.xml line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/board.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/route_pix.py" line-sensor.kicad_pcb 1 2 3 4 5 6 7 8 2>&1 | grep -v "swig/python" | tail -1 || true
$PY "$D/route_bus.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/route_mux.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/route_local.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/gridroute.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/gnd_fanout.py" line-sensor.kicad_pcb GND 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/stitch.py" line-sensor.kicad_pcb 5.0 focal 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/route_rest.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | grep -E "routed|removed|FAIL" | tail -4
# controller (its regulator straps come from route_local above): rail pours on In2, fixed power and RP2040 fanout copper, GND vias, router, edge vias
$PY "$D/ctrl_planes.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/ctrl_power.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/gnd_fanout.py" line-sensor.kicad_pcb C_GND 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/route_ctrl.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | grep -E "routed|FAIL" | tail -2
$PY "$D/stitch.py" line-sensor.kicad_pcb 5.0 controller 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/cleanup_vias.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/silk.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/easter.py" line-sensor.kicad_pcb 2>&1 | grep -v "swig/python" | tail -1
$PY "$D/netclasses.py" line-sensor.kicad_pro > /dev/null
