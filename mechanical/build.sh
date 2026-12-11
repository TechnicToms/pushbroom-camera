#!/bin/bash
# Builds the print files (mechanical/print/*.stl, not committed) and the committed renders (docs/mechanics/*.png)
# of every part, plus the assembly views and the panel templates. Needs OpenSCAD 2025 or newer (manifold backend).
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
for f in plate*.scad front_wall.scad slit_mask.scad back_wall.scad; do
    n=${f%.scad}
    $O --backend=manifold --export-format binstl -o print/$n.stl $f 2>&1 | grep -E "Status|ERROR|WARNING" || true
    view ${n}_front 0,0,0,55,0,25,0 $f --render
    view ${n}_back 0,0,0,235,0,-25,0 $f --render
    echo "$n: print/$n.stl, $R/${n}_front.png, ${n}_back.png"
done
# focus tube and its small parts, one STL each, one render of all
for p in tube lock_ring stop8 stop11 stop16 retainer; do
    $O --backend=manifold --export-format binstl -D "PIECE=\"$p\"" -o print/lens_$p.stl lens_tube.scad 2>&1 | grep -E "ERROR|WARNING" || true
done
view lens_tube 0,0,0,55,0,25,0 lens_tube.scad --render
echo "lens_tube: print/lens_{tube,lock_ring,stop8,stop11,stop16,retainer}.stl, $R/lens_tube.png"
# assembly, lens at infinity, a cut through the axis, and the lens screwed out to closest focus
view assembly_back 0,0,0,70,0,140,0 assembly.scad
view assembly_front 0,0,0,70,0,-35,0 assembly.scad -D PANELS=false
view assembly_rear 0,0,0,70,0,200,0 assembly.scad -D PANELS=false
view assembly_section 0,-80,0,90,0,90,0 assembly.scad -D PANELS=false -D SECTION=true --projection=ortho
view assembly_close 0,-80,0,90,0,90,0 assembly.scad -D PANELS=false -D SECTION=true -D TR=17 --projection=ortho
echo "assembly: $R/assembly_back.png, assembly_front.png, assembly_rear.png, assembly_section.png, assembly_close.png"
# flat panels: DXF per panel (CNC) and 1:1 A4 paper templates plus an overview (docs)
$O --export-format echo -o print/panels.echo panels.scad > /dev/null 2>&1
for i in 0 1 2 3; do $O -D PANEL=$i -o print/panel_$i.dxf panels.scad > /dev/null 2>&1; done
python3 panel_templates.py print/panels.echo $R/panels
