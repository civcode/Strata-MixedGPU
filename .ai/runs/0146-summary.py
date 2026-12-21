#!/usr/bin/env python3
"""0146: quick-bench table, pi rates and effective 35/65, GPU power per phase. Usage: 0146-summary.py OUT_DIR"""
import bisect, glob, json, statistics as S, sys
sys.path.insert(0, 'mixed_split/tools')
import phase_probe
out = sys.argv[1]
M = ('ser', 'c3r', 'c3n')
def pct(a, b): return f'{(b / a - 1) * 100:+.1f}%'
print('## quick')
q = {}
for m in M:
    r = json.load(open(glob.glob(f'{out}/quick-{m}/results/{m}/*/results.json')[0]))['results']
    q[m] = [r['prompts'][k]['prompt_tps']['median'] for k in ('4K', '16K', '32K')] + [r['chat']['decode_tps']['median'], S.median(r['agent']['turn_decode_tps']) if isinstance(r['agent']['turn_decode_tps'], list) else r['agent']['turn_decode_tps']['median']]
for m in M: print(m, q[m])
for m in M[1:]: print(m, 'vs ser', [pct(a, b) for a, b in zip(q['ser'], q[m])])
print('## power per phase')
for m in M:
    polls, _ = phase_probe.load(f'{out}/pi-{m}/results/{m}/phases.jsonl')
    ts = [p['t'] for p in polls]
    names = [phase_probe.phase_name(p.get('phase')) or ('prompt' if p.get('state') not in (None, 'idle') else 'idle') for p in polls]
    rows = [json.loads(l) for l in open(f'{out}/pi-{m}/system-{m}.jsonl') if l.strip()][1:]
    acc = {}
    for r in rows:
        i = bisect.bisect_right(ts, r['t']) - 1
        ph = names[i] if i >= 0 else 'idle'
        d = acc.setdefault(ph, {})
        for g in r['gpu']:
            if g['w'] is not None: d.setdefault(g['name'][:6] + g['name'].split(':')[1][:5] if False else g['name'], []).append(g['w'])
        d.setdefault('n', []).append(1)
    for ph, d in sorted(acc.items()):
        n = len(d['n'])
        print(m, ph, f'{n*0.25:.0f}s', {k.split(':')[0] + k.split(':')[1][:5]: round(S.mean(v), 1) for k, v in d.items() if k != 'n'},
              'total', round(sum(S.mean(v) for k, v in d.items() if k != 'n'), 1))
