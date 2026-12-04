#!/bin/bash
# Builds the print files (mechanical/print/*.stl, not committed) and the committed renders (docs/mechanics/*.png)
# of every part. Needs OpenSCAD 2025 or newer (manifold backend).
set -e
D=$(cd "$(dirname "$0")" && pwd)
cd "$D"
O=openscad
command -v $O > /dev/null || O=/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD
mkdir -p print ../docs/mechanics
for f in plate*.scad; do
    n=${f%.scad}
    $O --backend=manifold --export-format binstl -o print/$n.stl $f 2>&1 | grep -E "Status|ERROR|WARNING" || true
    $O --backend=manifold --render -o ../docs/mechanics/${n}_front.png --imgsize=1400,1100 \
        --camera=0,0,0,55,0,25,0 --viewall --autocenter --colorscheme=Tomorrow $f > /dev/null 2>&1
    $O --backend=manifold --render -o ../docs/mechanics/${n}_back.png --imgsize=1400,1100 \
        --camera=0,0,0,235,0,-25,0 --viewall --autocenter --colorscheme=Tomorrow $f > /dev/null 2>&1
    echo "$n: print/$n.stl, docs/mechanics/${n}_front.png, ${n}_back.png"
done
