#!/usr/bin/env python3
"""Report 0167: a draft round's time and the swap wait from the engine's timers, timed part only.   0167-breakdown.py OUT_DIR

The engine log is in order.  Request 1 is the warm-up.  Draft-timing lines are cumulative every 300 rounds: the last one before
the warm-up's prompt line (if any) is subtracted, and the few rounds after the last line are not covered.  Section profiles are
per 300 rounds; those after the warm-up are averaged by graphs.  Link and front lines are per request, weighted by their counts."""
import re, sys
from collections import defaultdict
from pathlib import Path
out = Path(sys.argv[1])
names = [n for n in (out / 'plan.txt').read_text().split() if (out / f'replay-{n}/finished').exists()]
A = ('wall', 'round', 'steps', 'gaps', 'tail', 'staging', 'launch', 'ple', 'wait0', 'waits')
R = {}
for n in names:
    k, base, cur, acc = 0, None, None, defaultdict(lambda: [0.0, 0])
    prof = {'round': [0, defaultdict(float)], 'step': [0, defaultdict(float)]}
    w = defaultdict(float)
    def add(key, avg, cnt):
        acc[key][0] += float(avg) * int(cnt); acc[key][1] += int(cnt)
    for l in (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace').splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l):
            k += 1
            if k == 1: base = cur
        elif m := re.search(r'draft timing: (\d+) rounds, ([\d.]+) steps/round: wall ([\d.]+) ms = round graph ([\d.]+) \+ steps ([\d.]+) GPU .*between graphs ([\d.]+) \+ tail ([\d.]+)', l):
            r = int(m[1]); cur = {'rounds': r, 'nsteps': r * float(m[2]), **{x: r * float(v) for x, v in zip(A[:5], m.groups()[2:])}}
        elif m := re.search(r'\(host, per round\): staging ([\d.]+), graph launch calls ([\d.]+), PLE prefetch ([\d.]+), wait for draft 0 ([\d.]+), waits for the steps ([\d.]+)', l):
            cur.update({x: cur['rounds'] * float(v) for x, v in zip(A[5:], m.groups())})
        elif k and (m := re.search(r'mtp profile \((round|step), ms per graph over (\d+)\):(.*)\| total', l)):
            c = int(m[2]); prof[m[1]][0] += c
            for x, v in re.findall(r' ([^\d ].*?) ([\d.]+)(?= |$)', m[3]): prof[m[1]][1][x] += c * float(v)
        elif k and (m := re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = (.*?); per layer.*?([\d.]+) swaps/window', l)):
            c = int(m[1]); w['n'] += c
            for x, v in (('T', m[2]), ('tokens', m[3]), ('ms', m[4]), ('swaps', m[6])): w[x] += c * float(v)
            for x in ('adapt wait', 'verify', 'GPU-reach wait', 'per-layer host', 'commit/emit', 'draft', 'adapt join', 'other'):
                v = re.search(r'(?<!\w)' + re.escape(x) + r' ([\d.]+)', m[5]); w[x] += c * float(v[1]) if v else 0
        elif k and 'link calls since' in l:
            for x, c, v in re.findall(r'(MtpDraft|drafter window rows to shared memory) (\d+) x ([\d.]+) ms', l): add('host ' + x, v, c)
        elif k and (m := re.search(r'the MtpDraft call ([\d.]+) ms \((\d+)\)', l)): add('front MtpDraft', m[1], m[2])
        elif k and (m := re.search(r'per window since the last report: (\d+) windows; link run ([\d.]+) ms, link commit ([\d.]+) ms \((\d+)\).*ready word ([\d.]+) ms \((\d+)\); stage 0 GPU ([\d.]+) ms \((\d+)\)', l)):
            add('link run', m[2], m[1]); add('link commit', m[3], m[4]); add('ready-word wait', m[5], m[6]); add('R9700 window GPU', m[7], m[8])
        elif k and (m := re.search(r'front stage timing .*?per window .*?: (\d+) windows; GPU ([\d.]+) ms \((\d+)\)', l)): add('4070 window GPU', m[2], m[3])
    base = base or {x: 0 for x in cur}
    d = {x: cur[x] - base[x] for x in cur}
    t = {x: d[x] / d['rounds'] for x in A}
    R[n] = dict(rounds=d['rounds'], steps=d['nsteps'] / d['rounds'], t=t, perstep=d['steps'] / d['nsteps'],
                prof={g: (c, {x: v / c for x, v in s.items()}) for g, (c, s) in prof.items() if c},
                w={x: v / w['n'] for x, v in w.items() if x != 'n'}, nw=w['n'], link={x: (s / c, c) for x, (s, c) in acc.items() if c})
def table(head, rows):
    print('| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head)); [print('| ' + ' | '.join(r) + ' |') for r in rows]; print()
f = lambda v: '-' if v is None else f'{v:.3f}'
table(['Per window, decode timing', *names], [[x, *(f(R[n]['w'].get(x)) for n in names)] for x in R[names[0]]['w']] + [['windows', *(str(int(R[n]['nw'])) for n in names)]])
table(['Per draft round, STRATA_DRAFT_TIMING', *names], [['rounds', *(str(R[n]['rounds']) for n in names)], ['steps per round', *(f(R[n]['steps']) for n in names)], ['GPU per step', *(f(R[n]['perstep']) for n in names)]] +
      [[x, *(f(R[n]['t'][x]) for n in names)] for x in A])
for g in ('round', 'step'):
    keys = list(R[names[0]]['prof'][g][1])
    table([f'GPU sections, {g} graph', *names], [[x, *(f(R[n]['prof'][g][1].get(x)) for n in names)] for x in keys] + [['total', *(f(sum(R[n]['prof'][g][1].values())) for n in names)]])
keys = sorted({x for n in names for x in R[n]['link']})
table(['Link and stages, ms per call (calls)', *names], [[x, *((f"{R[n]['link'][x][0]:.3f} ({R[n]['link'][x][1]})" if x in R[n]['link'] else '-') for n in names)] for x in keys])
