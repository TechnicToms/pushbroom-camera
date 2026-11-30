# Removes the vias that KiCad's DRC reports as dangling (connected on at most one layer), except GND stitching.
import pcbnew, sys, os, json, subprocess, tempfile
OUT = sys.argv[1]
rep = os.path.join(tempfile.mkdtemp(), 'drc.json')
subprocess.run(['kicad-cli', 'pcb', 'drc', '--refill-zones', '--format', 'json', '-o', rep, OUT], capture_output=True)
d = json.load(open(rep))
pos = set()
for v in d.get('violations', []):
    if v.get('type') != 'via_dangling': continue
    for it in v.get('items', []):
        p = it.get('pos', {}); pos.add((round(p.get('x', 0), 3), round(p.get('y', 0), 3)))
b = pcbnew.LoadBoard(OUT); n = 0
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' and t.GetNetname() not in ('GND', 'C_GND'):
        k = (round(pcbnew.ToMM(t.GetPosition().x), 3), round(pcbnew.ToMM(t.GetPosition().y), 3))
        if k in pos: b.Remove(t); n += 1
pcbnew.SaveBoard(OUT, b)
print(f'removed {n} dangling vias', flush=True)
os._exit(0)
