# Removes the vias that KiCad's DRC reports as dangling (connected on at most one layer), except GND stitching,
# and short fixed exit stubs (up to 1.5 mm) that the router did not continue from (DRC: track with unconnected end).
import pcbnew, sys, os, json, subprocess, tempfile
OUT = sys.argv[1]
rep = os.path.join(tempfile.mkdtemp(), 'drc.json')
subprocess.run(['kicad-cli', 'pcb', 'drc', '--refill-zones', '--format', 'json', '-o', rep, OUT], capture_output=True)
d = json.load(open(rep))
pos = set(); ends = set()
for v in d.get('violations', []):
    if v.get('type') not in ('via_dangling', 'track_dangling'): continue
    for it in v.get('items', []):
        p = it.get('pos', {}); k = (round(p.get('x', 0), 3), round(p.get('y', 0), 3))
        (pos if v['type'] == 'via_dangling' else ends).add(k)
b = pcbnew.LoadBoard(OUT); n = m = 0
def mm(q): return (round(pcbnew.ToMM(q.x), 3), round(pcbnew.ToMM(q.y), 3))
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA':
        if t.GetNetname() not in ('GND', 'C_GND') and mm(t.GetPosition()) in pos: b.Remove(t); n += 1
    elif pcbnew.ToMM(t.GetLength()) <= 1.5 and (mm(t.GetStart()) in ends or mm(t.GetEnd()) in ends):
        b.Remove(t); m += 1
pcbnew.SaveBoard(OUT, b)
print(f'removed {n} dangling vias, {m} dangling stubs', flush=True)
os._exit(0)
