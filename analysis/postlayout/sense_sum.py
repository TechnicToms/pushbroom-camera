# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "shapely"]
# ///
import json, re, statistics as st, collections, csv
r = json.load(open('sense.json'))
G_ = json.load(open('geom.json'))
xpos = {f[0]: (f[3], f[4]) for f in G_['fps']}
# conversion gain at the follower output versus effective board capacitance, from sim/postlayout_pixel.cir
SIM = sorted((float(l.split()[0].rstrip('p')), float(l.split()[4])) for l in open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'sim', 'out', 'postlayout_pixel.txt')))
def cgain(c):
    import numpy as np
    xs, ys = zip(*SIM); return float(np.interp(c, xs, ys))
G = 0.92
rows = []
for net, v in r.items():
    C = v['C']; ctot = C['self']
    cg = -C.get('guard', 0); cgnd = -C.get('gnd', 0) - C.get('_far', 0)
    csns = {k[4:]: -x for k, x in C.items() if k.startswith('sns:')}
    cpix = sum(-x for k, x in C.items() if k.startswith('pix:'))
    csig = {k[4:]: -x for k, x in C.items() if k.startswith('sig:')}
    eff = ctot - G * cg
    d = re.search(r'D(\d)(\d\d)', net); ch, px = int(d.group(1)), int(d.group(2))
    ref = net[5:-3]
    rows.append(dict(net=net, ch=ch, px=px, x=xpos[ref][0], y=xpos[ref][1], row='A' if px <= 8 else 'B', len=v['len'].get('F', 0), pad_area=v['pad_area'],
                     c_total=ctot, c_guard=cg, c_gnd=cgnd, c_pix_other=cpix, c_sns=sum(csns.values()),
                     sns_max=max(csns.values()) if csns else 0, sns_max_net=max(csns, key=csns.get) if csns else '',
                     c_sig=sum(csig.values()), sig_detail=';'.join(f'{k.split("/")[-1]}={x*1000:.1f}fF' for k, x in sorted(csig.items(), key=lambda kv: -kv[1])[:3]),
                     c_eff=eff, cg=cgain(eff)))
rows.sort(key=lambda x: (x['ch'], x['px']))
def s(k): v = [x[k] for x in rows]; return min(v), st.mean(v), max(v)
for k in ('len', 'c_total', 'c_guard', 'c_gnd', 'c_pix_other', 'c_sns', 'sns_max', 'c_sig', 'c_eff', 'cg'):
    a = s(k); print(f'{k:12s} min {a[0]:.3f}  mean {a[1]:.3f}  max {a[2]:.3f}')
print('per pixel position (mean over channels): len, c_eff')
for p in range(1, 17):
    sel = [x for x in rows if x['px'] == p]
    print(p, round(st.mean(x['len'] for x in sel), 2), round(st.mean(x['c_eff'] for x in sel), 3), round(min(x['c_eff'] for x in sel), 3), round(max(x['c_eff'] for x in sel), 3))
w = max(rows, key=lambda x: x['sns_max']); print('worst sense-sense coupling', w['net'], w['sns_max_net'], round(w['sns_max'] * 1000, 1), 'fF')
w = max(rows, key=lambda x: x['c_sig']); print('worst signal coupling', w['net'], w['sig_detail'])
with open('sense_nodes.csv', 'w', newline='') as f:
    cw = csv.writer(f)
    cw.writerow(['net', 'channel', 'pixel', 'row', 'x_mm', 'y_mm', 'trace_mm', 'pad_area_mm2', 'C_total_pF', 'C_guard_pF', 'C_gnd_pF', 'C_other_PIX_pF', 'C_other_sense_pF', 'C_max_single_sense_fF', 'nearest_sense', 'C_signal_pF', 'signals', 'C_board_eff_pF', 'conversion_gain_nV_per_e'])
    for x in rows:
        cw.writerow([x['net'], x['ch'], x['px'], x['row'], f"{x['x']:.3f}", f"{x['y']:.3f}", f"{x['len']:.2f}", f"{x['pad_area']:.3f}", f"{x['c_total']:.3f}", f"{x['c_guard']:.3f}", f"{x['c_gnd']:.3f}", f"{x['c_pix_other']:.4f}", f"{x['c_sns']:.4f}", f"{x['sns_max']*1000:.2f}", x['sns_max_net'], f"{x['c_sig']:.4f}", x['sig_detail'], f"{x['c_eff']:.3f}", f"{x['cg']:.2f}"])
json.dump(rows, open('sense_rows.json', 'w'))
