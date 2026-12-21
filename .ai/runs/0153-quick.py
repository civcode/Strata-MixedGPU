#!/usr/bin/env python3
"""Report 0153: the quick benches (strata_bench results) per config: prompt tok/s per length, chat and agent decode."""
import glob, json, statistics as S, sys
out = sys.argv[1]
REF = {'2x (0152)': {'64K': 5477.2, '128K': 5791.7}, 'm (0152)': {'64K': 5199.1, '128K': 5361.6}, 'c3 (0152)': {'64K': 5169.2, '128K': 5366.3}}
res = {}
for n in ('c3', 'c3d', 'c3ds'):
    r = json.load(open(glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')[0]))['results']
    row = {}
    for k, v in r['prompts'].items():
        t = [q['prompt_tps'] for q in v['requests'] if q.get('ok') and q.get('prompt_tps')]
        row[k] = (S.median(t), min(t), max(t), len(t)) if t else None
    row['chat'] = tuple(r['chat']['decode_tps'][x] for x in ('median', 'min', 'max', 'n'))
    row['agent'] = tuple(r['agent']['turn_decode_tps'][x] for x in ('median', 'min', 'max', 'n'))
    row['failures'] = len(r['failures'])
    res[n] = row
keys = ['4K', '16K', '32K', '64K', '128K', 'chat', 'agent']
cell = lambda v: f'{v[0]:,.1f} ({v[1]:,.1f}-{v[2]:,.1f}; n={v[3]})' if v else 'failed (0 of 3)'
print('| Config | ' + ' | '.join(f'{k} prompt tok/s' if 'K' in k else f'{k} decode tok/s' for k in keys) + ' | Failed requests |')
print('|---|' + '---|' * (len(keys) + 1))
for n, row in res.items():
    print(f'| {n} | ' + ' | '.join(cell(row[k]) for k in keys) + f" | {row['failures']} |")
print('\n| Comparison (medians) | ' + ' | '.join(keys) + ' |')
print('|---|' + '---:|' * len(keys))
pct = lambda a, b: f'{(a / b - 1) * 100:+.1f}%' if a and b else '-'
for n in ('c3d', 'c3ds'):
    print(f'| {n} / c3 | ' + ' | '.join(pct(res[n][k][0] if res[n][k] else None, res['c3'][k][0]) for k in keys) + ' |')
for n in res:
    for ref, v in REF.items():
        print(f'| {n} / {ref} | ' + ' | '.join(pct(res[n][k][0] if res[n][k] else None, v.get(k)) for k in keys) + ' |')
