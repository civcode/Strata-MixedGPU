#!/usr/bin/env python3
"""0148: quick table, pi effective 35/65, comparisons, power per phase. Usage: 0148-summary.py out/handoff-0148"""
import bisect, glob, json, statistics as S, sys
sys.path.insert(0, 'mixed_split/tools')
import phase_probe
out = sys.argv[1]
N = ('ser', 'ser-cost', 'c3', 'c3-cost')
def pct(a, b): return f'{(b / a - 1) * 100:+.1f}%'
q = {}
for n in N:
    r = json.load(open(glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')[0]))['results']
    t = r['agent']['turn_decode_tps']
    q[n] = [r['prompts'][k]['prompt_tps']['median'] for k in ('4K', '16K', '32K')] + [r['chat']['decode_tps']['median'], t['median'] if isinstance(t, dict) else S.median(t)]
q['0147-16-ser'] = [1687.0, 2679.8, 3238.2, 100.1, 108.3]; q['0147-16-c3'] = [1672.4, 2668.9, 3225.0, 101.5, 106.1]
print('## quick'); [print(k, v) for k, v in q.items()]
pairs = [('ser', 'ser-cost'), ('c3', 'c3-cost'), ('ser', 'c3'), ('ser-cost', 'c3-cost'), ('0147-16-ser', 'ser'), ('0147-16-c3', 'c3')]
for a, b in pairs: print(b, 'vs', a, [pct(x, y) for x, y in zip(q[a], q[b])])
# pi: (think mean incl stalls, tool mean incl stalls, think median, tool median) from phases.md
pm = {'ser': (83.2, 119.6, 81.3, 119.3), 'ser-cost': (85.6, 122.8, 89.8, 110.9), 'c3': (88.4, 123.5, 85.9, 123.7), 'c3-cost': (84.1, 120.8, 86.3, 121.1),
      '0133-4070': (90.5, 124.1, 90.5, 124.1), '0147-16-ser': (88.1, 118.0, 88.8, 115.6), '0147-16-c3': (84.2, 124.5, 83.9, 124.0)}
eff = {k: .35 * v[0] + .65 * v[1] for k, v in pm.items()}
print('## eff', {k: round(v, 1) for k, v in eff.items()}, 'ref 0133 eff 112.4')
for a, b in pairs + [('0133-4070', n) for n in N]:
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
            if g['w'] is not None:
                d.setdefault(g['name'] + '|w', []).append(g['w']); d.setdefault(g['name'] + '|u', []).append(g.get('busy') or 0)
        d.setdefault('n', []).append(1)
    for ph, d in sorted(acc.items()):
        if ph in ('thinking', 'tool call'):
            m = {k.split(':')[0] + k.split(':')[1][:5] + k[-2:]: round(S.mean(v), 1) for k, v in d.items() if k != 'n' and 'card3' not in k}
            print(n, ph, f"{len(d['n'])*0.25:.0f}s", m)
