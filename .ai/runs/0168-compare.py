#!/usr/bin/env python3
"""Report 0168: one table over all runs, the comparisons, and whether each setting acted.   0168-compare.py OUT_DIR
Needs figures.json (0164-summary.py).  Times per window from the decode-timing lines after the warm-up, weighted by windows."""
import json, re, sys
from pathlib import Path
out = Path(sys.argv[1])
F = json.loads((out / 'figures.json').read_text())
MIB = {'1+1': 31417958400 / 33 / 512 / 2**20, 'one': 42912972800 / 48 / 512 / 2**20}      # mean expert of the layers that swap
V = {}
for n, r in F.items():
    log = (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    k, W, s, cp = 0, 0, dict.fromkeys(['T', 'tok', 'ms', 'adapt wait', 'verify', 'GPU-reach wait', 'per-layer host', 'draft', 'adapt join', 'swaps'], 0.0), [0, 0.0]
    for l in log.splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l): k += 1
        elif k and (m := re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = (.*?); per layer(.*)', l)):
            c = int(m[1]); W += c
            for x, v in zip(('T', 'tok', 'ms'), (m[2], m[3], m[4])): s[x] += c * float(v)
            for x in ('adapt wait', 'verify', 'GPU-reach wait', 'per-layer host', 'draft', 'adapt join'):
                v = re.search(r'\b' + x + r' ([\d.]+)', m[5]) or re.search(x.replace('adapt join', 'join') + r' ([\d.]+)', m[6]); s[x] += c * float(v[1]) if v else 0
            s['swaps'] += c * float(re.search(r'([\d.]+) swaps/window', m[6])[1])
        elif k and (m := re.search(r'drafter window rows to shared memory (\d+) x ([\d.]+) ms', l)): cp[0] += int(m[1]); cp[1] += int(m[1]) * float(m[2])
    v = {x: y / W for x, y in s.items()}
    v['copy'] = cp[1] / cp[0] if cp[0] else 0
    c = r['c']
    v.update(dec=r['dec'], think=r['think'][0], tool=r['tool'][0], ptps=r['ptps'], pmed=r['pmed'], hit=100 * c['hits'] / c['look'] if c['look'] else 0,
             mtp=100 * (c['acc'] - c['sfx_acc']) / (c['off'] - c['sfx_off']), mspt=v['ms'] / v['tok'])
    v['held'] = v['adapt wait'] + v['adapt join'] + max(0, v['copy'] - .055)
    over = 'STRATA_ADAPT_OVERLAP=0 turns it off' in log
    asy = 'asynchronous adaptive tier:' in log
    rnd = 4 * v['held'] + v['draft'] - max(0, v['copy'] - .055)          # ms from the commit to the next window in a swap round
    v['gbs'] = None if over or asy else 4 * v['swaps'] * MIB['1+1' if '--front-exe' in (out / f'configs/{n}.json').read_text() else 'one'] * 1.048576 / rnd
    V[n] = v
    sd = json.loads((out / f'replay-{n}/sdma.json').read_text())
    print(f"{n}: SDMA seen {[(('front' if x['front'] else 'host/vision'), x['HSA_ENABLE_SDMA']) for x in sd]}; kernel-copy line {log.count('adaptive swaps copy with a kernel')}; "
          + '; '.join(dict.fromkeys(x[:150] for x in re.findall(r'adaptive overlap[: ][^\n]*', log))) + f"; async tier {asy}")
if 'ref-1' in V and 'ref-2' in V: V['ref mean'] = {x: (None if V['ref-1'][x] is None else (V['ref-1'][x] + V['ref-2'][x]) / 2) for x in V['ref-1']}
K = ['dec', 'think', 'tool', 'ptps', 'pmed', 'ms', 'verify', 'GPU-reach wait', 'per-layer host', 'draft', 'copy', 'adapt wait', 'adapt join', 'held', 'swaps', 'hit', 'T', 'tok', 'mspt', 'mtp', 'gbs']
print('\n| Run | ' + ' | '.join(K) + ' |\n|' + '---|' * (len(K) + 1))
for n, v in V.items(): print(f'| {n} | ' + ' | '.join('-' if v[x] is None else f'{v[x]:.2f}' for x in K) + ' |')
P = [('ref-2', 'ref-1')] + [(x, 'ref mean') for x in ('kcopy', 'overlap', 'kcopy-ov', 'swaps48', 'sdma', 'sdma-ov')] + [('sdma', 'kcopy'), ('sdma-ov', 'kcopy-ov'), ('sdma-ov', 'overlap')] + \
    [(x, 'nv') for x in ('ref mean', 'kcopy', 'overlap', 'kcopy-ov', 'swaps48', 'sdma', 'sdma-ov')] + [('r1-16-kcopy', 'r1-16'), ('r1-16-sdma', 'r1-16'), ('ref mean', 'r1-16'), ('kcopy', 'r1-16-kcopy'),
     ('kcopy-ov', 'r1-16-kcopy'), ('sdma', 'r1-16-sdma'), ('sdma-ov', 'r1-16-sdma'), ('r1-16-sdma', 'nv')]
Q = ['dec', 'think', 'tool', 'ptps', 'pmed', 'ms', 'mspt', 'tok']
print('\n| Pair, % | ' + ' | '.join(Q) + ' |\n|' + '---|' * (len(Q) + 1))
for a, b in P:
    if a in V and b in V: print(f'| {a} vs {b} | ' + ' | '.join(f'{(V[a][x] / V[b][x] - 1) * 100:+.1f}' for x in Q) + ' |')
