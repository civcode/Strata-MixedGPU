#!/usr/bin/env python3
"""Report 0170: the four replays side by side, and the driver's pauses by phase (load, warm-up, timed part) from the pause probe, beside
the kernel's page counters.   0170-compare.py OUT_DIR      Needs figures.json (0164-summary.py)."""
import json, re, statistics as S, sys
from pathlib import Path
out = Path(sys.argv[1])
F = json.loads((out / 'figures.json').read_text())
VM = ['pgmigrate_success', 'compact_stall', 'compact_migrate_scanned', 'thp_collapse_alloc', 'pswpin', 'pswpout', 'pgscan_kswapd', 'pgscan_direct', 'pgsteal_kswapd', 'pgsteal_direct']
V, P = {}, []
for n, r in F.items():
    c, d = r['c'], out / f'replay-{n}'
    rd = d / f'results/{n}/replay'
    q = [json.loads(l) for l in open(rd / 'requests.jsonl') if l.strip()]
    V[n] = dict(dec=r['dec'], think=r['think'][0], tool=r['tool'][0], ptps=r['ptps'], pmed=r['pmed'], tokw=c['dtok'] / c['dw'], msw=c['dms'] / c['dw'], mspt=c['dms'] / c['dtok'],
                acc=100 * c['acc'] / c['off'], mtp=100 * (c['acc'] - c['sfx_acc']) / (c['off'] - c['sfx_off']), wall=sum(x['wall_s'] for x in q), gen=sum(x['completion_tokens'] for x in q))
    log = (d / f'run-state/{n}/engine.log').read_text(errors='replace')
    k, ev = 0, []
    for l in log.splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l): k += 1
        elif m := re.search(r'paused the GPU for (\d+) ms (during|between)', l): ev.append(('warm-up' if k <= 1 else 'timed', int(m[1]), m[2]))
    end = (rd / 'summary.json').stat().st_mtime
    t1 = end - json.loads((rd / 'summary.json').read_text()).get('wall_s', V[n]['wall'])
    t0 = (d / 'gtt.json').stat().st_mtime
    rows = [json.loads(x) for x in (d / f'probe-{n}.jsonl').read_text().splitlines()[1:] if x.strip()]
    for ph, a, b in (('load', 0, t0), ('warm-up', t0, t1), ('timed', t1, end)):
        secs, tot, big, vm, procs = 0, 0, 0, dict.fromkeys(VM, 0), {}
        for x, y in zip(rows, rows[1:]):
            if not a < y['t'] <= b: continue
            for v in VM: vm[v] += y['vm'].get(v, 0) - x['vm'].get(v, 0)
            for pid, e in y['kfd'].items():
                dd = e['evicted_ms'] - x['kfd'].get(pid, {'evicted_ms': 0})['evicted_ms']
                if dd > 0: secs += 1; tot += dd; big = max(big, dd); procs[e['exe']] = procs.get(e['exe'], 0) + dd
        mine = [m for p, m, _ in ev if p == ph] if ph != 'load' else []
        P.append([n, ph, f"{(min(b, end) - (a or rows[0]['t'])):.0f}", str(len(mine)), str(max(mine, default=0)), str(sum(mine)), str(tot), str(big), ', '.join(f'{k} {v}' for k, v in procs.items()) or '-', *(f'{vm[v]:,}' for v in VM)])
if 'ref-1' in V and 'ref-2' in V: V['ref mean'] = {x: (V['ref-1'][x] + V['ref-2'][x]) / 2 for x in V['ref-1']}
K = list(next(iter(V.values())))
print('| Run | ' + ' | '.join(K) + ' |\n|' + '---|' * (len(K) + 1))
for n, v in V.items(): print(f'| {n} | ' + ' | '.join(f'{v[k]:.2f}' for k in K) + ' |')
print('\n| Pair, % | ' + ' | '.join(K) + ' |\n|' + '---|' * (len(K) + 1))
for a, b in (('ref-2', 'ref-1'), ('serial', 'ref mean'), ('gtt', 'ref mean')):
    if a in V and b in V: print(f'| {a} vs {b} | ' + ' | '.join(f'{(V[a][k] / V[b][k] - 1) * 100:+.1f}' for k in K) + ' |')
h = ['Run', 'Phase', 'Seconds', 'Engine: pauses', 'longest, ms', 'sum, ms', 'Probe: evicted, ms (all cards)', 'most in 1 s', 'by process', *VM]
print('\n| ' + ' | '.join(h) + ' |\n|' + '---|' * len(h))
for p in P: print('| ' + ' | '.join(p) + ' |')
