#!/usr/bin/env python3
"""Report 0171: the agent-session slice (six replays) and the quick benches.   0171-compare.py OUT_DIR ANALYSIS_DIR [0173]
ANALYSIS_DIR holds figures.json from 0164-summary.py (links to OUT_DIR's replays and a plan.txt with the replays only)."""
import glob, json, re, statistics as S, sys
from pathlib import Path
out, an = map(Path, sys.argv[1:3])
F = json.loads((an / 'figures.json').read_text())
def table(head, rows):
    print('\n| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head))
    for r in rows: print('| ' + ' | '.join('-' if x is None else x if isinstance(x, str) else f'{x:,.2f}' for x in r) + ' |')
V = {}
for n, r in F.items():
    c = r['c']
    log = (an / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    k, W, s = 0, 0, dict.fromkeys(['verify', 'draft', 'adapt wait', 'adapt join'], 0.0)
    for l in log.splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l): k += 1
        elif k and (m := re.search(r'decode timing: (\d+) windows, avg T [\d.]+, [\d.]+ tokens/window, [\d.]+ ms/window = (.*)', l)):
            W += int(m[1])
            for x in s:
                v = re.search(r'\b' + x + r' ([\d.]+)', m[2]); s[x] += int(m[1]) * float(v[1]) if v else 0
    ot, oT = r['think'][2], r['tool'][2]
    V[n] = dict(dec=r['dec'], think=r['think'][0], tool=r['tool'][0], think_share=100 * ot / (ot + oT), ptps=r['ptps'], pmed=r['pmed'], ttft=r['ttft'], wall=r['wall'],
                warm=r['wu_s'], acc=100 * c['acc'] / c['off'], mtp=100 * (c['acc'] - c['sfx_acc']) / (c['off'] - c['sfx_off']), tokw=c['dtok'] / c['dw'], msw=c['dms'] / c['dw'],
                **{x: y / W for x, y in s.items()}, gen=r['gen'], pread=r['pread'], j=r['j_token'], mem=r['mem_min'], swap=r['swap'], cpu=r['cpu'][0], cpu_w=r['cpu_w'])
def mean(a, b): return {k: (V[a][k] + V[b][k]) / 2 for k in V[a]}
for m, a, b in (('nv mean', 'nv-1', 'nv-2'), ('11 mean', '11-1', '11-2')):
    if a in V and b in V: V[m] = mean(a, b)
for share, name in ((V.get('nv mean', next(iter(V.values())))['think_share'], 'mix_nv'), (27.6 / .998, 'mix_rec')):
    for v in V.values(): v[name] = 100 / (share / v['think'] + (100 - share) / v['tool'])
    print(f'- {name}: decode at {share:.1f}% thinking tokens')
K = list(next(iter(V.values())))
print('\n## Runs'); table(['', *V], [[k, *(v[k] for v in V.values())] for k in K])
P = [('nv-2', 'nv-1'), ('11-2', '11-1'), ('11 mean', 'nv mean'), ('11 mean', 'r1'), ('r1', 'nv mean'), ('12', 'nv mean'), ('12', '11 mean'), ('12', 'r1')]
P += [('r12-on', '12'), ('r11-on', '11 mean'), ('r11-on', '11-1'), ('r11-on', '11-2')]                 # report 0173
P = [p for p in P if p[0] in V and p[1] in V]
print('\n## Comparisons, %')
table(['', *(f'{a} / {b}' for a, b in P)], [[k, *(f'{(V[a][k] / V[b][k] - 1) * 100:+.1f}' if V[b][k] else '-' for a, b in P)] for k in K])
print('\n## Prompt speed request by request: median of the ratios')
q = {n: [json.loads(l) for l in open(an / f'replay-{n}/results/{n}/replay/requests.jsonl') if l.strip()] for n in F}
for a, b in (('11-1', 'nv-1'), ('11-2', 'nv-2'), ('11-1', 'r1'), ('11-2', 'r1'), ('12', 'nv-1'), ('r12-on', '12'), ('r11-on', '11-1'), ('r11-on', '11-2')):
    if a in q and b in q:
        x = [y['prompt_tok_s'] / z['prompt_tok_s'] for y, z in zip(q[a], q[b]) if y['prompt_n'] == z['prompt_n']]
        print(f'- {a} / {b}: {S.median(x):.2f}, faster {sum(i > 1 for i in x)} of {len(x)}')
print('\n## Cards, timed part'); table(['Run', 'Card', 'busy %', 'W', 'W peak', 'fan %', 'fan peak', 'junction peak'],
    [[n, a, *(str(c[k]) for k in ('busy', 'w', 'w_peak', 'fan', 'fan_peak', 'j_peak'))] for n, r in F.items() for a, c in r['cards'].items()])
# quick benches
def quick(base, n):
    r = json.load(open(glob.glob(f'{base}/quick-{n}/results/{n}/*/results.json')[0]))['results']
    log = Path(f'{base}/quick-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    d, cur = {}, None
    for l in log.splitlines():
        if m := re.search(r'strata serve: prompt (\d+) tokens = (\d+) reused \+ \d+ read in (\d+) ms', l): cur = int(m[1]) if m[2] == '0' else None
        elif cur and (m := re.search(r'prompt chunk \(wait\) (\d+) x [\d.]+ ms = ([\d.]+) ms', l)): d.setdefault(cur, dict(w=[], p=[]))['w'].append(float(m[2]))
        elif cur and (m := re.search(r'paused the GPU for (\d+) ms during', l)): d.setdefault(cur, dict(w=[], p=[]))['p'].append(int(m[1]))
    q = {}
    for k, v in r['prompts'].items():
        ok = [x for x in v['requests'] if x.get('ok')]
        n0 = next((t for t in d if abs(t - ok[0]['prompt_n']) < 8), None) if 'prompt_n' in ok[0] else None
        if n0 is None: n0 = next((t for t in d if t > 3000 and abs(t - round(ok[0]['prompt_ms'] * ok[0]['prompt_tps'] / 1000)) < 12), None)
        q[k] = dict(tps=[x['prompt_tps'] for x in ok], ttft=[x['ttft_s'] for x in ok], wait=d.get(n0, {}).get('w', []), pause=sum(d.get(n0, {}).get('p', [])))
    q['agent'], q['chat'], q['fail'] = r['agent']['turn_decode_tps'], [x['decode_tps'] for x in r['chat']['requests'] if x.get('decode_tps')], len(r['failures'])
    return q
B = [(out, 'q12-off'), (out, 'q11-off')] if sys.argv[3:] != ['0173'] else [(out, n) for n in ('q12-off', 'q12-on', 'q11-off', 'q11-on')]
Q = {n: quick(b, n) for b, n in (*B, (out.parent / 'handoff-0170', 'tr-2x'), (out.parent / 'handoff-0170', 'tr-c3df'))}
f = lambda v, p=0: f'{S.median(v):,.{p}f} ({min(v):,.{p}f}-{max(v):,.{p}f})' if v else '-'
for n, r in Q.items():
    print(f"\n## Quick {n}: failures {r['fail']}, agent {r['agent']}, chat {f(r['chat'], 1)}")
    table(['Length', 'tok/s', 'TTFT, s', 'first R9700 waits for rows, ms', 'pauses in all runs, ms'], [[k, f(v['tps']), f(v['ttft'], 2), f(v['wait']), str(v['pause'])] for k, v in r.items() if isinstance(v, dict) and 'tps' in v])
for a, b in (('q12-on', 'q12-off'), ('q11-on', 'q11-off'), ('q12-on', 'tr-2x')):
    if a in Q and b in Q:
        print(f'\n## {a} against {b}')
        rows = []
        for k in Q[a]:
            if isinstance(Q[a][k], dict) and 'tps' in Q[a][k]:
                x, y = Q[a][k]['tps'], Q[b][k]['tps']
                rows.append([k, f(x), f(y), f'{(S.median(x) / S.median(y) - 1) * 100:+.1f}%', 'yes' if min(x) <= max(y) and min(y) <= max(x) else 'no'])
        table(['Length', a, b, 'Speed', 'Ranges overlap'], rows)
