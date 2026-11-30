# Writes a mux input assignment (pixel per mux input S1..S16) into the PIX labels at the MUX36S16 of the channel sheet.
# Usage: apply_mux_map.py channel.kicad_sch "6,5,7,13,14,8,15,16,12,11,4,10,3,9,2,1"
import re, sys
p, m = sys.argv[1], [int(x) for x in sys.argv[2].split(',')]
assert sorted(m) == list(range(1, 17))
t = open(p).read(); n = 0
def rep(mm):
    global n
    x, y = float(mm.group(2)), float(mm.group(3)); k = round((y - 204.47) / 2.54) + 1
    if abs(x - 227.33) < 1e-3 and 1 <= k <= 16 and abs(204.47 + 2.54 * (k - 1) - y) < 1e-3:
        n += 1; return f'(label "PIX{m[k - 1]}"' + mm.group(0)[len(f'(label "{mm.group(1)}"'):]
    return mm.group(0)
t = re.sub(r'\(label "(PIX\d+)"\s*\(at ([\d.]+) ([\d.]+) \d+\)', rep, t)
assert n == 16, n
open(p, 'w').write(t); print('mux labels set:', ' '.join(f'S{k + 1}=PIX{v}' for k, v in enumerate(m)))
