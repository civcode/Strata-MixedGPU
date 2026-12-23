#!/usr/bin/env python3
"""Report 0167: the 4070's clocks while busy and its clock-event reasons over a replay's timed part, from the system probe.
    0167-clocks.py RUN_DIR...        (RUN_DIR = out/handoff-NNNN/replay-NAME)"""
import json, statistics as S, sys
from collections import Counter
from pathlib import Path
BITS = {0x1: 'idle', 0x2: 'app clocks', 0x4: 'power cap', 0x8: 'hw slowdown', 0x10: 'sync boost', 0x20: 'sw thermal', 0x40: 'hw thermal', 0x80: 'hw brake', 0x100: 'display'}
q = lambda v, p: sorted(v)[int(p * (len(v) - 1))] if v else None
print('| Run | Samples | busy avg % | busy samples (>0) | graphics MHz, busy: median / p10 / min | all: median / p10 | memory MHz, busy: median / p10 | busy >= 50%: n, graphics median / p10 | P-state clue: share of samples below 2,600 MHz | reasons, share of samples | W avg |')
print('|' + '---|' * 11)
for d in map(Path, sys.argv[1:]):
    n = d.name.split('-', 1)[1]
    f = d / f'results/{n}/replay/summary.json'
    t1 = f.stat().st_mtime; t0 = t1 - json.loads(f.read_text())['wall_s']
    g = [y for l in (d / f'system-{n}.jsonl').read_text().splitlines()[1:] for x in [json.loads(l)] if t0 <= x['t'] <= t1
         for y in x['gpu'] if y['name'].startswith('nvidia')]
    b, h = ([y for y in g if y['busy'] > k] for k in (0, 49.9))
    c = lambda v, k='sclk_mhz': [y[k] for y in v]
    r = Counter(' + '.join(s for m, s in BITS.items() if int(y['reasons'] or 0) & m) or 'none' for y in g)
    print(f"| {n} | {len(g)} | {S.mean(c(g, 'busy')):.1f} | {len(b)} | {S.median(c(b)):.0f} / {q(c(b), .1):.0f} / {min(c(b)):.0f} | {S.median(c(g)):.0f} / {q(c(g), .1):.0f} | "
          f"{S.median(c(b, 'mclk_mhz')):.0f} / {q(c(b, 'mclk_mhz'), .1):.0f} | {len(h)}: " + (f"{S.median(c(h)):.0f} / {q(c(h), .1):.0f}" if h else '-') +
          f" | {100 * sum(x < 2600 for x in c(g)) / len(g):.1f}% | {', '.join(f'{k} {100 * v / len(g):.1f}%' for k, v in r.most_common())} | {S.mean(c(g, 'w')):.0f} |")
