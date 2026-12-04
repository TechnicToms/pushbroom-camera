#!/bin/bash
# Builds the print files (mechanical/print/*.stl, not committed) and the committed renders (docs/mechanics/*.png)
# of every part, plus the assembly views. Needs OpenSCAD 2025 or newer (manifold backend).
set -e
D=$(cd "$(dirname "$0")" && pwd)
cd "$D"
O=openscad
command -v $O > /dev/null || O=/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD
R=../docs/mechanics
mkdir -p print $R
# view <png name> <camera> <file> [options]. The options go before -o, --render takes an optional argument
view() { $O --backend=manifold "${@:4}" -o $R/$1.png --imgsize=1400,1100 --camera=$2 --viewall --autocenter \
             --colorscheme=Tomorrow $3 > /dev/null 2>&1; }
for f in plate*.scad front_wall.scad carriage.scad slit_mask.scad back_wall.scad knob.scad; do
    n=${f%.scad}
    $O --backend=manifold --export-format binstl -o print/$n.stl $f 2>&1 | grep -E "Status|ERROR|WARNING" || true
    view ${n}_front 0,0,0,55,0,25,0 $f --render
    view ${n}_back 0,0,0,235,0,-25,0 $f --render
    echo "$n: print/$n.stl, $R/${n}_front.png, ${n}_back.png"
done
# assembly, board at M42 infinity focus and at the far end (180 mm lens at 2 m)
view assembly_back 0,0,0,70,0,140,0 assembly.scad
view assembly_front 0,0,0,70,0,-35,0 assembly.scad -D PANELS=false
view assembly_far 0,0,0,70,0,140,0 assembly.scad -D FOCUS_Z=-186
view assembly_carriage 0,0,0,65,0,30,0 assembly.scad -D FRONT=false -D PANELS=false
view assembly_rear 0,0,0,70,0,200,0 assembly.scad -D PANELS=false
echo "assembly: $R/assembly_back.png, assembly_front.png, assembly_far.png, assembly_carriage.png, assembly_rear.png"
# flat panels: DXF per panel (CNC) and 1:1 A4 paper templates plus an overview (docs)
$O --export-format echo -o print/panels.echo panels.scad > /dev/null 2>&1
for i in 0 1 2 3; do $O -D PANEL=$i -o print/panel_$i.dxf panels.scad > /dev/null 2>&1; done
python3 panel_templates.py print/panels.echo $R/panels
# collision check of the moving carriage group against the fixed parts: 0.05 mm short of the front stop, M42 at
# infinity, 180 mm lens at 2 m, 0.05 mm short of the rear stop (at the stops the nut touches the collars)
for F in -30.05 -33.5 -186 -191.95; do
    if $O --backend=manifold -D F=$F -o print/check.stl check.scad 2>&1 | grep -q "empty"; then
        echo "check F=$F: no collision"
    else
        echo "check F=$F: COLLISION, see print/check.stl"
    fi
done
