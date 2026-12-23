#!/usr/bin/env python3
"""Report 0166: the comparisons from 0164-summary.py's figures.json, and the two quick benches.   0166-compare.py OUT_DIR"""
import glob, json, statistics as S, sys
from pathlib import Path
out = Path(sys.argv[1])
F = json.loads((out / 'figures.json').read_text())
def get(n):
    r, c = F[n], F[n]['c']
    return {'dec': r['dec'], 'think': r['think'][0], 'tool': r['tool'][0], 'ptps': r['ptps'], 'pmed': r['pmed'], 'prompt_s': r['prompt_s'],
            'wall': r['wall'], 'tokw': c['dtok'] / c['dw'], 'msw': c['dms'] / c['dw'],
            'mtp': 100 * (c['acc'] - c['sfx_acc']) / max(1, c['off'] - c['sfx_off'])}
V = {n: get(n) for n in F}
if 'nv-1' in V and 'nv-2' in V:
    V['nv mean'] = {k: (V['nv-1'][k] + V['nv-2'][k]) / 2 for k in V['nv-1']}
K = ['dec', 'think', 'tool', 'ptps', 'pmed', 'prompt_s', 'wall', 'tokw', 'msw', 'mtp']
print('| Run | ' + ' | '.join(K) + ' |\n|' + '---|' * (len(K) + 1))
for n, v in V.items():
    print(f'| {n} | ' + ' | '.join(f'{v[k]:.2f}' for k in K) + ' |')
print('\nDifferences in %, mtp in points\n\n| Pair | ' + ' | '.join(K) + ' |\n|' + '---|' * (len(K) + 1))
for a, b in [('nv-2', 'nv-1'), ('g4-new', 'g4-old'), ('c3df-new', 'c3df-old'), ('g4-old', 'nv mean'), ('g4-new', 'nv mean'), ('g4-new-serial', 'nv mean'),
             ('g4-new', 'g4-new-serial'), ('g4-a3-new', 'nv mean'), ('g4-new-serial', 'g4-a3-new'), ('g4-new', 'r1-16'), ('g4-new-serial', 'r1-16'), ('r1-16', 'nv mean')]:
    if a in V and b in V:
        print(f'| {a} vs {b} | ' + ' | '.join(f'{V[a][k] - V[b][k]:+.1f}' if k == 'mtp' else f'{(V[a][k] / V[b][k] - 1) * 100:+.1f}' for k in K) + ' |')
Q = {}
for n in ('g4-new', 'r1-16'):
    f = glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')
    if not f:
        continue
    r = json.load(open(f[0]))['results']
    q = {k: [x['prompt_tps'] for x in v['requests'] if x.get('ok') and x.get('prompt_tps')] for k, v in r['prompts'].items()}
    q['chat'] = [x['decode_tps'] for x in r['chat']['requests'] if x.get('ok') and x.get('decode_tps')]
    a = r['agent']['turn_decode_tps']
    q['agent'] = [a['min'], a['median'], a['max']]
    q['agent n'], q['failures'] = a['n'], len(r['failures'])
    for k, v in list(r['prompts'].items()) + [('chat', r['chat'])]:
        ok = [x for x in v['requests'] if x.get('ok')]
        q[k + ' drafts'] = (sum(x.get('drafts_accepted') or 0 for x in ok), sum(x.get('drafts_offered') or 0 for x in ok), len(ok), len(v['requests']))
    Q[n] = q
if len(Q) == 2:
    a, b = Q['g4-new'], Q['r1-16']
    print('\n| Quick bench | g4-new | r1-16 | Difference of medians | Ranges overlap |\n|---|---|---|---|---|')
    f = lambda v: f'{S.median(v):,.1f} ({min(v):,.1f}-{max(v):,.1f})'
    for k in ('4K', '16K', '32K', '64K', '128K', 'chat', 'agent'):
        o = min(a[k]) <= max(b[k]) and min(b[k]) <= max(a[k])
        print(f"| {k} | {f(a[k])} | {f(b[k])} | {(S.median(a[k]) / S.median(b[k]) - 1) * 100:+.1f}% | {'yes' if o else 'no'} |")
for n, q in Q.items():
    print(f"\n{n}: failures {q['failures']}, agent n {q['agent n']}; (accepted, offered, ok, requests)", {k[:-7]: v for k, v in q.items() if k.endswith(' drafts')})
