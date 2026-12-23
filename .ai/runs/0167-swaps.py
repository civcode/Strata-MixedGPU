#!/usr/bin/env python3
"""Report 0167: per request, the row copy off the R9700 and the swap waits against the swaps per window, and what they imply for
the swap copies' speed.   0167-swaps.py ENGINE_LOG...   (blocking tier: one round every 4 windows)"""
import re, sys
from pathlib import Path
MIB = 40925 / 24576                                   # mean expert size, from the arena
def fit(xy):                                          # least squares y = a + b x, weighted by windows
    W = sum(w for *_, w in xy); mx = sum(x * w for x, _, w in xy) / W; my = sum(y * w for _, y, w in xy) / W
    sxx = sum(w * (x - mx) ** 2 for x, _, w in xy); sxy = sum(w * (x - mx) * (y - my) for x, y, w in xy); syy = sum(w * (y - my) ** 2 for _, y, w in xy)
    return my - sxy / sxx * mx, sxy / sxx, sxy / (sxx * syy) ** .5 if sxx * syy else 0
for f in sys.argv[1:]:
    k, cur, rows = 0, None, []
    for l in Path(f).read_text(errors='replace').splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l): k += 1
        elif k and (m := re.search(r'decode timing: (\d+) windows.*?= adapt wait ([\d.]+) .*?draft ([\d.]+) \+ adapt join ([\d.]+).*?([\d.]+) swaps/window', l)):
            cur = dict(n=int(m[1]), wait=float(m[2]), draft=float(m[3]), join=float(m[4]), sw=float(m[5])); rows.append(cur)
        elif k and cur is not None and (m := re.search(r'drafter window rows to shared memory (\d+) x ([\d.]+) ms', l)): cur.setdefault('copy', float(m[2]))
    rows = [r for r in rows if r['n'] >= 20]
    N = sum(r['n'] for r in rows); a = lambda x: sum(r['n'] * r.get(x, 0) for r in rows) / N
    print(f"\n{Path(f).parent.name}: {len(rows)} requests of 20 windows or more, {N} windows; per window: swaps {a('sw'):.1f}, adapt wait {a('wait'):.2f}, join {a('join'):.2f}, row copy {a('copy'):.2f}, draft {a('draft'):.2f} ms")
    for x in ('copy', 'wait'):
        xy = [(r['sw'], r[x], r['n']) for r in rows if x in r]
        if len(xy) > 2: print('  %s = %.2f + %.3f x swaps/window (r = %.2f)' % (x, *fit(xy)))
    text = Path(f).read_text(errors='replace')
    if 'asynchronous adaptive tier:' in text or ('front stage' in text and not a('copy')):
        continue        # the estimate needs the blocking tier and, with the drafter on the front stage, the row copy's timer
    c = 4 * (a('wait') + a('join')) + a('draft') + 3 * max(0, a('copy') - .055)     # a round's window: its draft holds 4 x the mean copy wait
    print(f"  blocking tier: a round of {4 * a('sw'):.0f} swaps ({4 * a('sw') * MIB:.0f} MiB) takes about {c:.1f} ms from the commit to the next window: {4 * a('sw') * MIB * 1.048576 / c:.1f} GB/s, {c / (4 * a('sw')):.3f} ms per expert")
