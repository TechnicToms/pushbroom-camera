# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "shapely"]
# ///
# summary of the PIX node extraction: node capacitance (sense node held at 0 V, as in the first-level sim where
# the sense node is an ideal source), line lengths, coupling to the neighbouring PIX lines
import json, re, csv, statistics as st
r = json.load(open('pix.json')); s = json.load(open('sense.json'))
G_ = json.load(open('geom.json')); xpos = {f[0]: (f[3], f[4]) for f in G_['fps']}
rows = []
for net, v in r.items():
    C = v['C']; sn = v['own_sense']; ref = sn[5:-3]
    ch, px = int(net.split('/CH')[1].split('/')[0]), int(net.split('PIX')[-1])
    cpix = {k[4:]: -x for k, x in C.items() if k.startswith('pix:')}
    cg = -s[sn]['C'].get('guard', 0)
    rows.append(dict(net=net, ch=ch, px=px, row='A' if px <= 8 else 'B', x=xpos[ref][0], lf=v['len'].get('F', 0), lb=v['len'].get('B', 0),
                     guard_area=v['len'].get('guard_area_mm2', 0), c_node=C['self'], c_guard_sense=cg,
                     c_pix=sum(cpix.values()), c_pix_max=max(cpix.values()) if cpix else 0, c_pix_max_net=max(cpix, key=cpix.get) if cpix else ''))
rows.sort(key=lambda x: (x['ch'], x['px']))
for k in ('lf', 'lb', 'guard_area', 'c_node', 'c_guard_sense', 'c_pix', 'c_pix_max'):
    v = [x[k] for x in rows]; print(f'{k:14s} min {min(v):.3f} mean {st.mean(v):.3f} max {max(v):.3f}')
for row in 'AB':
    v = [x['c_node'] for x in rows if x['row'] == row]; print('row', row, 'C_node', round(min(v), 3), round(st.mean(v), 3), round(max(v), 3))
w = max(rows, key=lambda x: x['c_node']); print('largest', w['net'], round(w['c_node'], 3), 'lengths', round(w['lf'], 1), round(w['lb'], 1))
w = max(rows, key=lambda x: x['lf'] + x['lb']); print('longest', w['net'], round(w['lf'] + w['lb'], 1), 'mm')
for chn in range(1, 9):
    v = [x['c_node'] for x in rows if x['ch'] == chn]; print('CH', chn, round(st.mean(v), 2), round(max(v), 2))
with open('pix_lines.csv', 'w', newline='') as f:
    cw = csv.writer(f)
    cw.writerow(['net', 'channel', 'pixel', 'row', 'x_mm', 'L1_mm', 'L4_mm', 'guard_area_mm2', 'C_node_pF', 'C_guard_to_sense_pF', 'C_other_PIX_pF', 'C_max_single_PIX_fF', 'nearest_PIX'])
    for x in rows:
        cw.writerow([x['net'], x['ch'], x['px'], x['row'], f"{x['x']:.3f}", f"{x['lf']:.2f}", f"{x['lb']:.2f}", f"{x['guard_area']:.2f}", f"{x['c_node']:.3f}",
                     f"{x['c_guard_sense']:.3f}", f"{x['c_pix']:.3f}", f"{x['c_pix_max'] * 1000:.1f}", x['c_pix_max_net'].split('/')[-1]])
json.dump(rows, open('pix_rows.json', 'w'))
