# Prepare the Specctra DSN for Freerouting: inner layers not routable, 45 degree snap, L1 keep-out over
# the pixel array, and only the nets of one board.
import re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from geom import *
src, dst, board = sys.argv[1], sys.argv[2], sys.argv[3]       # board: focal | controller
t = open(src).read()
for L in ('In1.Cu', 'In2.Cu'):
    t = t.replace(f'(layer {L}\n      (type signal)', f'(layer {L}\n      (type power)')
XEND = X0 + 127 * 1.27
um = lambda v: f'{v * 1000:.1f}'
keep = f'    (keepout "pixel array" (rect F.Cu {um(X0 - 1.6)} {um(-(YB + 17.7))} {um(XEND + 1.6)} {um(-(YA - 17.7))}))\n'
t = t.replace('    (via ', '    (snap_angle fortyfive_degree)\n' + keep + '    (via ', 1)
# nets: controller parts have 4-digit references (10xx to 14xx)
ctrl = re.compile(r'^[A-Z]+1[0-4]\d\d$')
s = t.index('  (network'); 
def block_end(t, i):
    d = 0; j = i
    while True:
        c = t[j]
        if c == '"':
            j += 1
            while t[j] != '"': j += 1
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: return j + 1
        j += 1
e = block_end(t, s); net = t[s:e]
import shlex
drop = set(); out = []; last = 0
for m in re.finditer(r'\n    \(net ', net):
    a = net.index('(net ', m.start()); z = block_end(net, a); blk = net[a:z]
    name = shlex.split(blk[5:].split('\n')[0])[0]
    refs = {p.rsplit('-', 1)[0] for p in shlex.split(blk.split('(pins', 1)[1].rstrip(')'))} if '(pins' in blk else set()
    is_ctrl = any(ctrl.match(r) for r in refs)
    if (board == 'focal') == is_ctrl:
        drop.add(name); out.append(net[last:m.start()]); last = z
out.append(net[last:]); net2 = ''.join(out)
# class blocks: keep only nets that are still routed
res = []; last = 0
for m in re.finditer(r'\(class ', net2):
    a = m.start(); z = block_end(net2, a); blk = net2[a:z]
    k = min(i for i in (blk.find('(circuit'), blk.find('(rule')) if i > 0)
    names = shlex.split(blk[7:k])
    keep = [names[0]] + [n for n in names[1:] if n not in drop]
    hdr = '(class ' + ' '.join('"' + n + '"' if (' ' in n or '/' in n or '(' in n) else n for n in keep) + '\n      '
    res.append(net2[last:a]); res.append(hdr + blk[k:]); last = z
res.append(net2[last:]); net2 = ''.join(res)
t = t[:s] + net2 + t[e:]
open(dst, 'w').write(t)
print('dropped nets', len(drop))
