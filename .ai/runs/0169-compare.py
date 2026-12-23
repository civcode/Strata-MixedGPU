#!/usr/bin/env python3
"""Report 0169: did each switch act, where the swap wait is, one table over all runs, prompts, comparisons, quick benches.
   0169-compare.py OUT_DIR      Needs figures.json (0164-summary.py).  Decode figures: the timed part, weighted by windows."""
import glob, json, re, statistics as S, sys
from pathlib import Path
out = Path(sys.argv[1])
F = json.loads((out / 'figures.json').read_text())
KEY = ['T', 'tok', 'ms', 'adapt wait', 'verify', 'GPU-reach wait', 'per-layer host', 'draft', 'adapt join', 'swaps']
def table(head, rows):
    print('\n| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head))
    for r in rows: print('| ' + ' | '.join('-' if x is None else x if isinstance(x, str) else f'{x:.2f}' for x in r) + ' |')
V = {}
for n, r in F.items():
    log = (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    k, W, s, cp, m1 = 0, 0, dict.fromkeys(KEY, 0.0), [0, 0.0], dict.fromkeys('rounds land table patched entries whole'.split(), 0.0)
    for l in log.splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l): k += 1       # request 1 is the warm-up; timing lines come before this line
        elif k and (m := re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = (.*?); per layer(.*)', l)):
            c = int(m[1]); W += c
            for x, v in zip(('T', 'tok', 'ms'), (m[2], m[3], m[4])): s[x] += c * float(v)
            for x in KEY[3:-1]:
                v = re.search(r'\b' + x + r' ([\d.]+)', m[5]); s[x] += c * float(v[1]) if v else 0
            s['swaps'] += c * float(re.search(r'([\d.]+) swaps/window', m[6])[1])
        elif k and (m := re.search(r'mixed split: (\d+) swap rounds: waiting for the copies ([\d.]+) ms, the residency table ([\d.]+) ms a round \((\d+) patched, (\d+) entries each; (\d+) whole', l)):
            c = int(m[1]); m1['rounds'] += c; m1['land'] += c * float(m[2]); m1['table'] += c * float(m[3])
            m1['patched'] += int(m[4]); m1['entries'] += int(m[4]) * int(m[5]); m1['whole'] += int(m[6])
        elif k and (m := re.search(r'drafter window rows to shared memory (\d+) x ([\d.]+) ms', l)): cp[0] += int(m[1]); cp[1] += int(m[1]) * float(m[2])
    v = {x: y / W for x, y in s.items()}
    R = m1['rounds'] or None
    v.update(copy=cp[1] / cp[0] if cp[0] else 0, W=W, rounds=m1['rounds'], land_r=R and m1['land'] / R, table_r=R and m1['table'] / R,
             land_w=R and m1['land'] / W, table_w=R and m1['table'] / W, patched=m1['patched'], whole=m1['whole'], entries=m1['entries'] / m1['patched'] if m1['patched'] else None)
    c = r['c']
    q = [json.loads(l) for l in open(out / f'replay-{n}/results/{n}/replay/requests.jsonl') if l.strip()]
    gap = [1000 * x['ttft_s'] - x['prompt_ms'] for x in q]
    v.update(dec=r['dec'], think=r['think'][0], tool=r['tool'][0], ptps=r['ptps'], pmed=r['pmed'], hit=100 * c['hits'] / c['look'] if c['look'] else 0,
             mtp=100 * (c['acc'] - c['sfx_acc']) / (c['off'] - c['sfx_off']), ttft=1000 * S.median(x['ttft_s'] for x in q), gap=S.median(gap), gapmax=max(gap),
             psum=sum(x['prompt_ms'] for x in q) / 1000)
    w = out / f'replay-{n}/results/{n}/replay/warmup.json'
    w = json.loads(w.read_text()) if w.exists() else {}
    v['warm'] = w.get('wall_s')
    v['ptok'] = {x['n']: x['prompt_tok_s'] for x in q}
    v['pn'] = {x['n']: x['prompt_n'] for x in q}
    v['held'] = v['adapt wait'] + v['adapt join'] + max(0, v['copy'] - .055)
    V[n.removeprefix('b-')] = v                       # b-: the runs after the stop
    print(f"- {n}: patch lines {re.findall(r'STRATA_MIXED_RES_PATCH=1: ([^\n]*)', log)}; prompt kernel copy line {log.count('STRATA_MIXED_PROMPT_KERNEL_COPY=1: experts')}, "
          f"ordinary-copy notes {log.count('prompt kernel copy: an expert')}; swap kernel copy line {log.count('adaptive swaps copy with a kernel')}")
if 'ref-1' in V and 'ref-2' in V: V['ref mean'] = {x: (V['ref-1'][x] + V['ref-2'][x]) / 2 for x in V['ref-1'] if isinstance(V['ref-1'][x], (int, float)) and V['ref-2'][x] is not None}
def show(title, keys):
    print(f'\n## {title}'); table(['Run', *keys], [[n, *(v.get(x) for x in keys)] for n, v in V.items()])
show('Runs', ['dec', 'think', 'tool', 'ptps', 'pmed', 'warm', 'ttft', 'gap', 'gapmax', 'psum'])
show('Per window, ms', ['ms', 'verify', 'GPU-reach wait', 'per-layer host', 'draft', 'copy', 'adapt wait', 'adapt join', 'held', 'swaps', 'hit', 'T', 'tok', 'mtp', 'W'])
show('Swap rounds: ms a round (_r) and a window (_w)', ['rounds', 'land_r', 'table_r', 'land_w', 'table_w', 'adapt wait', 'patched', 'entries', 'whole'])
P = [('ref-2', 'ref-1'), *((x, 'ref mean') for x in ('patch', 'prompt', 'both')), ('both', 'prompt'), ('r1-both', 'r1'), *((x, 'nv') for x in ('ref mean', 'patch', 'prompt', 'both')),
     ('ref mean', 'r1'), ('both', 'r1'), ('both', 'r1-both'), ('r1-both', 'nv')]
Q = ['dec', 'think', 'tool', 'ptps', 'pmed', 'warm', 'ms', 'verify', 'draft', 'tok']
print('\n## Comparisons, %')
table(['Pair', *Q], [[f'{a} vs {b}', *(f'{(V[a][x] / V[b][x] - 1) * 100:+.1f}' if V[a].get(x) and V[b].get(x) else '-' for x in Q)] for a, b in P if a in V and b in V])
print('\n## Prompt speed request by request: median of the ratios, and how many of the 42 are faster')
for a, b in [('ref-2', 'ref-1'), ('patch', 'ref-1'), ('prompt', 'ref-1'), ('prompt', 'ref-2'), ('both', 'ref-1'), ('both', 'ref-2'), ('r1-both', 'r1')]:
    if a in V and b in V:
        x = [(V[a]['ptok'][i] / V[b]['ptok'][i], V[b]['pn'][i]) for i in V[a]['ptok'] if V[b]['ptok'].get(i)]
        big = [y for y, p in x if p >= 1000]
        print(f'- {a} / {b}: {S.median(y for y, _ in x):.3f}, faster {sum(y > 1 for y, _ in x)} of {len(x)}; prompts of 1,000 tokens or more ({len(big)}): {S.median(big):.3f}')
q = {}
for n in ('ref-1', 'both', 'r1', 'r1-both'):
    f = glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')
    if not f: continue
    r = json.load(open(f[0]))['results']
    q[n] = {k: [x['prompt_tps'] for x in v['requests'] if x.get('ok') and x.get('prompt_tps')] for k, v in r['prompts'].items()}
    q[n]['chat'] = [x['decode_tps'] for x in r['chat']['requests'] if x.get('ok') and x.get('decode_tps')]
    a = r['agent']['turn_decode_tps']
    q[n]['agent'] = [a['min'], a['median'], a['max']]
    for k, v in r['prompts'].items():
        t = [1000 * x['ttft_s'] - x['prompt_ms'] for x in v['requests'] if x.get('ok') and x.get('ttft_s') and x.get('prompt_ms')]
        if t: q[n]['gap ' + k] = t
    print(f"\n- quick {n}: failures {len(r['failures'])}, agent n {a['n']}")
f = lambda v: f'{S.median(v):,.0f} ({min(v):,.0f}-{max(v):,.0f})'
for a, b in (('both', 'ref-1'), ('r1-both', 'r1'), ('both', 'r1-both'), ('ref-1', 'r1')):
    if a in q and b in q:
        table(['Quick bench', a, b, 'Difference', 'Ranges overlap'], [[k, f(q[a][k]), f(q[b][k]), f'{(S.median(q[a][k]) / S.median(q[b][k]) - 1) * 100:+.1f}%',
              'yes' if min(q[a][k]) <= max(q[b][k]) and min(q[b][k]) <= max(q[a][k]) else 'no'] for k in q[a] if k in q[b]])
