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
for f in plate*.scad front_wall.scad; do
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
echo "assembly: $R/assembly_back.png, assembly_front.png, assembly_far.png"
