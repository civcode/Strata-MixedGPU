#!/usr/bin/env python3
"""Report 0172: machine figures of the timed part, evictions, and what a switch of the conversation costs with a parked copy and without.
   0172-compare.py OUT_DIR NAME...      (a switch: a request whose conversation is not the one answered before it; the prompt line's time
   includes parking the old conversation and restoring the new one)"""
import json, re, statistics as S, sys
from pathlib import Path
out, names = Path(sys.argv[1]), sys.argv[2:]
CARDS = {'04:00.0': '4070', '03:00.0': 'R9700 03', '07:00.0': 'R9700 07'}
def table(head, rows):
    print('\n| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head))
    for r in rows: print('| ' + ' | '.join('-' if x is None else str(x) for x in r) + ' |')
def budget(log):      # the automatic size, else the option's (report 0175)
    x = re.search(r'cache sized from the free RAM: (\d+) MiB', log) or re.search(r'--conversation-cache-mib (\d+)|conversation_cache_mib=(\d+)', log)
    return next(v for v in x.groups() if v) if x else None
m, cards, sw, conv = [], [], [], []
for n in names:
    d = out / f'replay-{n}'; c = d / f'results/{n}/clients'
    s = json.loads((c / 'summary.json').read_text())
    t1 = (c / 'summary.json').stat().st_mtime; t0 = t1 - 60 * s['minutes'] - 1
    R = [json.loads(l) for l in (d / f'system-{n}.jsonl').read_text().splitlines()[1:] if l.strip()]
    R = [x for x in R if t0 <= x['t'] <= t1]
    mean = lambda f: S.mean(v for v in map(f, R) if v is not None)
    w = 0
    for g in R[0]['gpu']:
        a = CARDS.get(g['name'][-7:])
        if not a: continue
        v = lambda k: [y[k] for x in R for y in x['gpu'] if y['name'] == g['name'] and y.get(k) is not None]
        w += S.mean(v('w')); cards.append([n, a, f"{S.mean(v('busy')):.0f}", f"{S.mean(v('w')):.0f}", f"{S.mean(v('fan_pct')):.0f} / {max(v('fan_pct')):.0f}"])
    cpu_w = mean(lambda x: x.get('cpu_w'))
    m.append([n, min(x['mem']['available'] for x in R), max(x['mem']['swap_used'] for x in R), f"{mean(lambda x: x['cpu']):.0f} / {cpu_w:.0f}", f'{w:.0f}',
              f"{(w + cpu_w) * 60 * s['minutes'] / s['all']['written']:.2f}"])
    log = (d / f'run-state/{n}/engine.log').read_text(errors='replace').splitlines()
    k, restored, warm, last, B, ev, snap, held = 0, None, sum(1 for x in s['warmup']), None, {'copy': [], 'none': []}, 0, [], []
    for l in log:
        if x := re.search(r'conversation cache: (?:parked|updated|kept)[^;]* in ([\d.]+) ms; parked=(\d+) bytes=(\d+) evictions=(\d+) snapshot_bytes=(\d+)', l):
            ev = int(x[4]); snap.append(int(x[5]) >> 20); held.append(int(x[2])); parked = True
        elif x := re.search(r'conversation cache: restored (\d+) tokens', l): restored = int(x[1])
        elif x := re.search(r'strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+) read in (\d+) ms', l):
            k += 1
            if k > warm and 'cancelled' not in l:
                if restored: B['copy'].append((int(x[3]), int(x[4])))
                elif int(x[3]) > 16384: B['none'].append((int(x[3]), int(x[4])))
            restored = None
    f = lambda v, i: f'{S.median(y[i] for y in v):,.0f} ({min(y[i] for y in v):,}-{max(y[i] for y in v):,})' if v else '-'
    sw.append([n, len(B['copy']), f(B['copy'], 0), f(B['copy'], 1), len(B['none']), f(B['none'], 0), f(B['none'], 1), ev])
    conv.append([n, f'{min(snap)}-{max(snap)}', max(held), budget('\n'.join(log))])
print('Timed part only.'); table(['Run', 'MemAvailable min, MiB', 'Swap peak, MiB', 'CPU % / W', 'Cards, W', 'J per written token'], m)
table(['Run', 'Card', 'busy %', 'W', 'fan % average / peak'], cards)
print('\nSwitches, timed part (evictions: whole run)')
table(['Run', 'With a parked copy', 'tokens read', 'ms', 'Without', 'tokens read', 'ms', 'Evictions'], sw)
table(['Run', 'One conversation in the host, MiB', 'Parked at once, most', 'Cache budget, MiB'], conv)
