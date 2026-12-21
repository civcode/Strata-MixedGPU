#!/usr/bin/env python3
"""0147: quick table, pi effective 35/65, comparisons, GPU power per phase. Usage: 0147-summary.py out/handoff-0147"""
import bisect, glob, json, statistics as S, sys
sys.path.insert(0, 'mixed_split/tools')
import phase_probe
out = sys.argv[1]
N = ('32-fl15-ser', '32-ser', '32-c3', '16-ser', '16-c3')
def pct(a, b): return f'{(b / a - 1) * 100:+.1f}%'
q = {}
for n in N:
    r = json.load(open(glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')[0]))['results']
    t = r['agent']['turn_decode_tps']
    q[n] = [r['prompts'][k]['prompt_tps']['median'] for k in ('4K', '16K', '32K')] + [r['chat']['decode_tps']['median'], t['median'] if isinstance(t, dict) else S.median(t)]
q['r0146-ser'] = [1662.2, 2660.7, 3163.3, 98.5, 100.1]
q['r0146-c3r'] = [1666.3, 2623.1, 3173.0, 97.1, 100.0]
print('## quick'); [print(k, v) for k, v in q.items()]
for a, b in [('32-fl15-ser', '32-ser'), ('32-ser', '32-c3'), ('r0146-ser', '16-ser'), ('r0146-c3r', '16-c3'), ('16-ser', '16-c3'), ('32-ser', '16-ser'), ('32-c3', '16-c3')]:
    print(b, 'vs', a, [pct(x, y) for x, y in zip(q[a], q[b])])
# pi: stall-inclusive means (phases.md) and segment medians
pm = {'32-fl15-ser': (106.1, 127.3, 108.8, 132.6), '32-ser': (95.6, 131.1, 88.2, 132.0), '32-c3': (97.6, 133.3, 97.5, 132.0),
      '16-ser': (88.1, 118.0, 88.8, 115.6), '16-c3': (84.2, 124.5, 83.9, 124.0), 'r0146-ser': (87.0, 120.7, 83.7, 121.9), 'r0146-c3r': (87.0, 121.3, 87.0, 123.0)}
eff = {k: .35 * v[0] + .65 * v[1] for k, v in pm.items()}
print('## eff', {k: round(v, 1) for k, v in eff.items()})
for a, b in [('32-fl15-ser', '32-ser'), ('32-ser', '32-c3'), ('r0146-ser', '16-ser'), ('r0146-c3r', '16-c3'), ('16-ser', '16-c3'), ('32-ser', '16-ser'), ('32-c3', '16-c3')]:
    x, y = pm[a], pm[b]
    print(b, 'vs', a, 'think mean', pct(x[0], y[0]), 'med', pct(x[2], y[2]), 'tool mean', pct(x[1], y[1]), 'med', pct(x[3], y[3]), 'eff', pct(eff[a], eff[b]))
print('## power per phase')
for n in N:
    polls, _ = phase_probe.load(f'{out}/pi-{n}/results/{n}/phases.jsonl')
    ts = [p['t'] for p in polls]
    names = [phase_probe.phase_name(p.get('phase')) or ('prompt' if p.get('state') not in (None, 'idle') else 'idle') for p in polls]
    rows = [json.loads(l) for l in open(f'{out}/pi-{n}/system-{n}.jsonl') if l.strip()][1:]
    acc = {}
    for r in rows:
        i = bisect.bisect_right(ts, r['t']) - 1
        d = acc.setdefault(names[i] if i >= 0 else 'idle', {})
        for g in r['gpu']:
            if g['w'] is not None: d.setdefault(g['name'], []).append(g['w'])
        d.setdefault('n', []).append(1)
    for ph, d in sorted(acc.items()):
        m = {k.split(':')[0] + k.split(':')[1][:5]: round(S.mean(v), 1) for k, v in d.items() if k != 'n'}
        print(n, ph, f"{len(d['n'])*0.25:.0f}s", m, 'total', round(sum(m.values()), 1))
