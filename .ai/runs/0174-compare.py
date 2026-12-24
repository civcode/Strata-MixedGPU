#!/usr/bin/env python3
"""Report 0174: quick benches with pauses and waits per length, slots and the CPU's share, the development replays, the nine slices per setup
and against nv, and report 0157's night beside it.   0174-compare.py OUT_DIR   (needs figures.json from 0164-summary.py OUT_DIR)"""
import glob, json, re, statistics as S, sys
from pathlib import Path
out = Path(sys.argv[1]); root = out.parent
F = json.loads((out / 'figures.json').read_text())
OLD = json.loads((root / 'handoff-0157/figures.json').read_text())
def table(head, rows):
    print('\n| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head))
    for r in rows: print('| ' + ' | '.join('-' if x is None else x if isinstance(x, str) else f'{x:,.2f}' for x in r) + ' |')
f = lambda v, p=0: f'{S.median(v):,.{p}f} ({min(v):,.{p}f}-{max(v):,.{p}f})' if v else '-'
pc = lambda a, b: (a / b - 1) * 100
LEN = {4059: '4K', 16098: '16K', 32089: '32K', 64080: '64K', 128015: '128K', 191838: '192K', 254481: '256K'}

def cpu_hot(path, limit, t0=0, t1=9e12):
    """seconds in which the whole CPU was above LIMIT percent"""
    r = [json.loads(l) for l in path.read_text().splitlines()[1:] if l.strip()]
    return round(sum(x['dt'] for x in r if t0 <= x['t'] <= t1 and x['cpu'] > limit), 1)

def timing(log, skip_warm):
    """windows-weighted decode timing figures"""
    k, W, s = (0 if skip_warm else 1), 0, dict.fromkeys(['T', 'tok', 'ms', 'verify', 'draft', 'adapt wait', 'cpu_ms', 'hits', 'pcie'], 0.0)
    for l in log.splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l): k += 1
        elif k and (m := re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = (.*?); per layer-window: CPU experts ([\d.]+) .*?VRAM hits ([\d.]+), PCIe ([\d.]+)', l)):
            c = int(m[1]); W += c
            for x, v in zip(('T', 'tok', 'ms', 'cpu_ms', 'hits', 'pcie'), (m[2], m[3], m[4], m[6], m[7], m[8])): s[x] += c * float(v)
            for x in ('verify', 'draft', 'adapt wait'):
                v = re.search(r'\b' + x + r' ([\d.]+)', m[5]); s[x] += c * float(v[1]) if v else 0
    return {x: v / W for x, v in s.items()} if W else {}

print('# Quick benches')
Q = {}
for n in ('q12-14', 'q12-13', 'q11-15', 'q11-14', 'q11-16', 'q11-17'):
    g = glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')
    if not g: continue
    r = json.load(open(g[0]))['results']; log = (out / f'quick-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    q, cur = {v: dict(tps=[], ttft=[], wait=[], pause=[]) for v in LEN.values()}, None
    for l in log.splitlines():
        if m := re.search(r'strata serve: prompt (\d+) tokens = 0 reused \+ \d+ read in', l): cur = LEN.get(int(m[1]))
        elif 'strata serve: prompt' in l: cur = None
        elif cur and (m := re.search(r'prompt chunk \(wait\) \d+ x [\d.]+ ms = ([\d.]+) ms', l)): q[cur]['wait'].append(float(m[1]))
        elif cur and (m := re.search(r'paused the GPU for (\d+) ms during', l)): q[cur]['pause'].append(int(m[1]))
    for k, v in r['prompts'].items():
        q[k]['tps'] = [x['prompt_tps'] for x in v['requests'] if x.get('ok')]; q[k]['ttft'] = [x['ttft_s'] for x in v['requests'] if x.get('ok')]
    Q[n] = q
    a = r['agent']['turn_decode_tps']; chat = [x['decode_tps'] for x in r['chat']['requests'] if x.get('decode_tps')]
    print(f"\n## {n}: failures {len(r['failures'])}; agent {a['median']} ({a['min']}-{a['max']}); chat {f(chat, 1)}; CPU above 90%: {cpu_hot(out / f'quick-{n}/system-{n}.jsonl', 90)} s")
    table(['Length', 'tok/s', 'first token, s', 'waits for rows, ms', 'pauses, ms'], [[k, f(v['tps']), f(v['ttft'], 2), f(v['wait']), ' '.join(map(str, v['pause'])) or '-'] for k, v in q.items() if v['tps']])
for a, b in (('q12-13', 'q12-14'), ('q11-14', 'q11-15'), ('q11-16', 'q11-15'), ('q11-17', 'q11-15'), ('q11-17', 'q11-16'), ('q11-16', 'q11-14')):
    if a in Q and b in Q:
        print(f'\n{a} against {b}:', ', '.join(f"{k} {pc(S.median(Q[a][k]['tps']), S.median(Q[b][k]['tps'])):+.1f}%{'' if min(Q[a][k]['tps']) > max(Q[b][k]['tps']) or min(Q[b][k]['tps']) > max(Q[a][k]['tps']) else ' (overlap)'}" for k in LEN.values() if Q[a][k]['tps'] and Q[b][k]['tps']))

V = {}
for n, r in F.items():
    log = (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace'); c = r['c']
    rd = out / f'replay-{n}/results/{n}/replay'; t1 = (rd / 'summary.json').stat().st_mtime
    st = r['start']
    V[n] = dict(dec=r['dec'], think=r['think'][0], tool=r['tool'][0], ptps=r['ptps'], pmed=r['pmed'], ttft=r['ttft'], wall=r['wall'], warm=r['wu_tok'] / r['wu_s'] if r['wu_tok'] else None,
                acc=100 * c['acc'] / c['off'], **timing(log, bool(r['wu_tok'])), gen=r['gen'], pread=r['pread'], j=r['j_token'], cards_w=r['cards_w'], cpu=r['cpu'][0], cpu_w=r['cpu_w'], mem=r['mem_min'], swap=r['swap'],
                pauses=f"{r['pauses'][0]}, {r['pauses'][2] / 1000:.1f} s, longest {r['pauses'][1]}", err=f"{r['errors']}/{r['mism']}", after=r['after'],
                slots=' / '.join(f"{st[k]['slots']} of {st[k]['all']}" for k in ('front', 'CUDA0', 'CUDA1') if k in st), free=' / '.join(str(st[k]['free']) for k in ('front', 'CUDA0', 'CUDA1') if k in st),
                hot=cpu_hot(out / f'replay-{n}/system-{n}.jsonl', 90, t1 - r['wall'], t1), bad=f"nf {r['nonfinite']} win {len(r['winfail'])} link {r['linkerr']} restart {r['restarts']}")
K = list(next(iter(V.values())))
print('\n# Development slice'); D = [n for n in V if n.startswith('d')]
table(['', *D], [[k, *(V[n].get(k) for n in D)] for k in K])
for a, b in (('d12-14-2', 'd12-14-1'), ('d12-13', ('d12-14-1', 'd12-14-2')), ('d11-15-2', 'd11-15-1'), *((f'd11-{k}', ('d11-15-1', 'd11-15-2')) for k in (14, 16, 17))):
    if a in V and all(x in V for x in ((b,) if isinstance(b, str) else b)):
        g = lambda k: V[b][k] if isinstance(b, str) else S.mean(V[x][k] for x in b)
        print(f'\n{a} against {b if isinstance(b, str) else "the mean of the two references"}:', ', '.join(f'{k} {pc(V[a][k], g(k)):+.1f}%' for k in ('dec', 'think', 'tool', 'ptps', 'warm', 'ms', 'tok', 'cards_w', 'cpu')))

print('\n# Nine slices')
SL = [f'{r}-{s}' for r in 'abc' for s in ('early', 'middle', 'late')]; SET = ('nv', '11-16', '11-32', '12')
SL = [s for s in SL if all(f'{s}-{x}' in V for x in SET)]
for k in ('dec', 'ptps', 'think', 'tool', 'ttft', 'wall', 'warm'):
    print(f'\n## {k}')
    row = lambda s: [s, *(V[f'{s}-{x}'][k] for x in SET), *(None if V[f'{s}-nv'][k] is None else f"{pc(V[f'{s}-{x}'][k], V[f'{s}-nv'][k]):+.1f}%" for x in SET[1:])]
    rows = [row(s) for s in SL if V[f'{s}-nv'][k] is not None]
    U = [s for s in SL if V[f'{s}-nv'][k] is not None]
    d = {x: [pc(V[f'{s}-{x}'][k], V[f'{s}-nv'][k]) for s in U] for x in SET[1:]}
    rows.append(['**median**', *(S.median(V[f'{s}-{x}'][k] for s in U) for x in SET), *(f'{S.median(d[x]):+.1f}% ({min(d[x]):+.1f} to {max(d[x]):+.1f}); above {sum(v > 0 for v in d[x])} of {len(U)}' for x in SET[1:])])
    table(['Slice', *SET, *(f'{x} against nv' for x in SET[1:])], rows)
print('\n## 11-32 against 11-16, 12 against the others: median of the differences')
for a, b in (('11-32', '11-16'), ('12', '11-16'), ('12', '11-32')):
    print(f'- {a} against {b}:', ', '.join(f"{k} {S.median([pc(V[f'{s}-{a}'][k], V[f'{s}-{b}'][k]) for s in SL]):+.1f}%" for k in ('dec', 'think', 'tool', 'ptps', 'wall')))
print('\n## By recording and segment: median difference to nv, decode / prompt')
rows = []
for g in ('a', 'b', 'c', 'early', 'middle', 'late'):
    u = [s for s in SL if g in s.split('-')]
    if u: rows.append([g, *(f"{S.median([pc(V[f'{s}-{x}']['dec'], V[f'{s}-nv']['dec']) for s in u]):+.1f}% / {S.median([pc(V[f'{s}-{x}']['ptps'], V[f'{s}-nv']['ptps']) for s in u]):+.0f}%" for x in SET[1:])])
table(['Group', *SET[1:]], rows)
print("\n## Decode at an equal mix (nv's own token shares in the slice), difference to nv")
rows, eq = [], {x: [] for x in SET[1:]}
for s in SL:
    r = F[f'{s}-nv']; w = r['think'][2] / (r['think'][2] + r['tool'][2]); m = lambda x: 1 / (w / V[f'{s}-{x}']['think'] + (1 - w) / V[f'{s}-{x}']['tool'])
    for x in eq: eq[x].append(pc(m(x), m('nv')))
    rows.append([s, f'{100 * w:.0f}%', *(f'{eq[x][-1]:+.1f}%' for x in eq)])
rows.append(['median', '', *(f'{S.median(v):+.1f}% ({min(v):+.1f} to {max(v):+.1f})' for v in eq.values())]); table(['Slice', 'thinking tokens', *eq], rows)
print('\n## Report 0157 beside it: difference to the same night\'s nv')
rows = []
for s in SL:
    o = lambda x, k: pc(OLD[f'{s}-{x}'][k], OLD[f'{s}-nv'][k]); w = lambda x, k: pc(V[f'{s}-{x}'][k], V[f'{s}-nv'][k])
    rows.append([s, pc(V[f'{s}-nv']['dec'], OLD[f'{s}-nv']['dec']), o('g4', 'dec'), w('11-16', 'dec'), o('g4', 'ptps'), w('11-16', 'ptps'), o('c3df14-32', 'dec'), w('12', 'dec'), o('c3df14-32', 'ptps'), w('12', 'ptps')])
rows.append(['median', *(S.median(r[i] for r in rows) for i in range(1, 10))])
table(['Slice', 'nv decode, now against 0157', '1+1 decode 0157', 'now', '1+1 prompt 0157', 'now', '1+2 decode 0157', 'now', '1+2 prompt 0157', 'now'], rows)
print('\n## Per setup, over the slices: median (range)')
U = lambda k, x: [V[f'{s}-{x}'][k] for s in SL if V[f'{s}-{x}'].get(k) is not None]
table(['', *SET], [[k, *(f(U(k, x), 2 if k in ('ttft', 'j', 'tok', 'ms', 'verify', 'draft', 'adapt wait', 'cpu_ms', 'T') else 0) for x in SET)] for k in ('ttft', 'warm', 'wall', 'gen', 'acc', 'tok', 'ms', 'verify', 'draft', 'adapt wait', 'cards_w', 'j', 'cpu_w')]
      + [['MemAvailable, lowest', *(str(min(U('mem', x))) for x in SET)], ['swap, highest', *(str(max(U('swap', x))) for x in SET)]])
rows = []
for x in SET:
    for a in ('04:00.0', '03:00.0', '07:00.0'):
        c = [F[f'{s}-{x}']['cards'][a] for s in SL]
        rows.append([x, a, f"{S.mean(y['busy'] for y in c):.0f}", f"{S.mean(y['w'] for y in c):.0f}", f"{S.mean(y['fan'] for y in c):.0f} / {max(y['fan_peak'] for y in c):.0f}", f"{max(y['j_peak'] for y in c):.0f}"])
table(['Setup', 'Card', 'busy %', 'W', 'fan % average / highest peak', 'hottest'], rows)
print('\n## CPU % (all cores), timed part'); table(['', *SET], [['average', *(f([F[f'{s}-{x}']['cpu'][0] for s in SL], 1) for x in SET)]])
print('\n## Every replay'); table(['Run', 'errors/mismatches', 'events', 'driver pauses, timed part', 'warm-up pauses, ms', 'CPU above 90%, s', 'check'], [[n, v['err'], v['bad'], v['pauses'], str(F[n]['wu_pause']), str(v['hot']), v['after']] for n, v in V.items()])
print('\n## b-late'); B = [f'b-late-{x}' for x in SET if f'b-late-{x}' in V]
table(['', *B], [[k, *(V[n].get(k) for n in B)] for k in K])
