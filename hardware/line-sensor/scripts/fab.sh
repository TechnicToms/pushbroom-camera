#!/bin/bash
# Fab outputs of the panel for JLCPCB (docs/ordering.md): Gerbers, Excellon drill files and one zip to upload.
# Settings follow JLCPCB's KiCad guide: Protel file extensions, no X2 attributes and no netlist, soldermask subtracted
# from the silkscreen, 4.6 mm coordinates, drill files in mm with decimal zeros, PTH and NPTH separate, oval holes in
# the alternate drill mode (the USB-C shield slots).
# Fill the zones in KiCad (B) and save before running, otherwise the copper may differ from the board file. The script
# checks this and stops if a refill would change the copper.
#
# Usage, from hardware/line-sensor: scripts/fab.sh        writes fab/ and fab/line-sensor-jlcpcb.zip
set -e
D=$(cd "$(dirname "$0")/.." && pwd)
cd "$D"
B=line-sensor.kicad_pcb
O=fab
LAYERS=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts
q() { grep -v -i "fontconfig" || true; }

rm -rf $O && mkdir -p $O
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

# zones up to date? Copper plotted as is and after a refill must be the same
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu --no-x2 --no-netlist -o $T/a/ $B 2>&1 | q > /dev/null
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu --no-x2 --no-netlist --check-zones -o $T/b/ $B 2>&1 | q > /dev/null
for f in $T/a/*.g*; do
    n=$(basename $f)
    if ! cmp -s <(grep -v "^G04 \|CreationDate" $f) <(grep -v "^G04 \|CreationDate" $T/b/$n); then
        echo "zones are not up to date ($n changes on refill), fill them in KiCad (B), save and run again"
        exit 1
    fi
done
echo "zones up to date"

kicad-cli pcb export gerbers -l $LAYERS --no-x2 --no-netlist --subtract-soldermask --precision 6 -o $O/ $B 2>&1 | q > /dev/null
kicad-cli pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-zeros-format decimal \
    --excellon-oval-format alternate --excellon-separate-th --generate-map --map-format pdf -o $O/ $B 2>&1 | q > /dev/null

# the zip holds what JLCPCB reads, the drill maps (PDF) stay outside it for checking by eye
(cd $O && zip -q line-sensor-jlcpcb.zip *.gtl *.g1 *.g2 *.gbl *.gtp *.gbp *.gto *.gbo *.gts *.gbs *.gm1 *.drl)
ls $O
unzip -l $O/line-sensor-jlcpcb.zip | tail -1
