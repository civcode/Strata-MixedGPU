#!/usr/bin/env python3
"""Report 0165: MTP acceptance from the serial loop's STRATA_SPEC_TRACE.   0165-accept.py OUT_DIR

A line per window: R p T a sfx ms k match | probabilities | drafts | lookup | committed tokens.  x at p is known; draft j
is for position p + j; the target's own next token is the first committed one, so draft 1 can be judged in every window,
also where its probability was below --spec-min-p and it was not verified ("agreement").  The first request (the warm-up)
and each engine request's first window (never traced) are left out.  Phases: before </think>, from <tool_call> on, else answer."""
import json, random, re, sys
from collections import defaultdict
from pathlib import Path
out = Path(sys.argv[1])
tok = json.loads((Path.home() / 'workspace/Strata-data/packs/iq3_xxs/tokenizer/vocab.json').read_text())
END, CALL = tok['</think>'], tok['<tool_call>']
names = [n for n in (out / 'plan.txt').read_text().split() if (out / f'replay-{n}/finished').exists()]


def load(n):
    log = (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    pr = [(int(a), int(b)) for a, b in re.findall(r'strata serve: prompt (\d+) tokens = (\d+) reused', log)]
    reqs = []
    for l in (out / f'traces/{n}.spec').read_text().splitlines():
        if l.startswith('#'):
            reqs.append({'n': int(l.split()[3]), 'w': []})
        else:
            h, pb, dr, lk, co = l.split('|')
            h = h.split()
            reqs[-1]['w'].append(dict(p=int(h[1]), T=int(h[2]), a=int(h[3]), sfx=int(h[4]), ms=float(h[5]), prob=[float(x) for x in pb.split()],
                                      d=[int(x) for x in dr.split()], c=[int(x) for x in co.split()], look=len(lk.split())))
    assert len(reqs) == len(pr) and all(r['n'] == a for r, (a, _) in zip(reqs, pr)), (n, len(reqs), len(pr))
    # the server may finish one reply in several engine requests (it holds a tool call): joined by the client's prompt sizes
    want = [json.loads(l)['prompt_tokens'] for l in (out / f'replay-{n}/results/{n}/replay/requests.jsonl').read_text().splitlines() if l.strip()]
    got = []
    for r, (_, reused) in list(zip(reqs, pr))[1:]:
        if len(got) < len(want) and r['n'] == want[len(got)]:
            got.append({'n': r['n'], 'reused': reused, 'w': []})
        got[-1]['w'] += r['w']
    assert len(got) == len(want), (n, len(got), len(want))
    for r in got:
        ph = 'think'
        for w in r['w']:
            w['ph'], w['ctx'] = ph, w['p'] - r['reused']
            for t in w['c']:
                ph = 'other' if t == END else 'tool' if t == CALL else ph
    return got


R = {n: load(n) for n in names}
pc = lambda a, b: f'{100 * a / b:.1f}%' if b else '-'
def tab(head, rows):
    print('| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head)); [print('| ' + ' | '.join(map(str, r)) + ' |') for r in rows]; print()
def st(ws):
    off, ok = [0] * 3, [0] * 3
    for w in ws:
        for j in range(min(w['T'] - 1, w['a'] + 1)):      # drafts after the first rejected one are not tested
            off[j] += 1; ok[j] += j < w['a']
    return dict(n=len(ws), off=sum(w['T'] - 1 for w in ws), acc=sum(w['a'] for w in ws), t=off, ok=ok, T=sum(w['T'] for w in ws),
                tok=sum(w['a'] + 1 for w in ws), ms=sum(w['ms'] for w in ws), agree=sum(w['d'][0] == w['c'][0] for w in ws), conf=sum(w['prob'][0] for w in ws))
allw = lambda n, f=lambda w: True: [w for r in R[n] for w in r['w'] if f(w)]
def boot(n, m, f=lambda w: True, B=2000):
    """95% interval of the difference in acceptance, n minus m, resampling requests (the same requests in both)."""
    rnd = random.Random(1)
    a, b = ([(sum(w['a'] for w in r['w'] if f(w)), sum(w['T'] - 1 for w in r['w'] if f(w))) for r in R[x]] for x in (n, m))
    k, v = len(a), []
    for _ in range(B):
        i = [rnd.randrange(k) for _ in range(k)]
        s = lambda q: sum(q[j][0] for j in i) / max(1, sum(q[j][1] for j in i))
        v.append(100 * (s(a) - s(b)))
    v.sort()
    return f'{v[int(.025 * B)]:+.1f} to {v[int(.975 * B)]:+.1f}'

print('## Overall, timed part\n')
rows = []
for n in names:
    s = st(allw(n))
    rows.append([n, len(R[n]), s['n'], sum(w['sfx'] or w['look'] > 0 for w in allw(n)), f"{s['acc']} of {s['off']}", pc(s['acc'], s['off']), *(pc(s['ok'][j], s['t'][j]) + f" ({s['t'][j]})" if s['t'][j] else '-' for j in range(3)),
                 f"{s['off'] / s['n']:.2f}", f"{s['tok'] / s['n']:.2f}", f"{s['ms'] / s['n']:.2f}", pc(s['agree'], s['n']), f"{s['conf'] / s['n']:.3f}"])
tab(['Run', 'Requests', 'Windows', 'Lookup windows', 'Accepted', 'Share', 'Draft 1 (tested)', 'Draft 2', 'Draft 3', 'Drafts / window', 'Tokens / window', 'ms / window', 'Draft 1 = target, all windows', 'Mean p of draft 1'], rows)
print('## By phase\n')
rows = []
for n in names:
    for ph in ('think', 'tool', 'other'):
        s = st(allw(n, lambda w: w['ph'] == ph))
        if s['n']:
            rows.append([n, ph, s['n'], s['tok'], pc(s['acc'], s['off']), *(pc(s['ok'][j], s['t'][j]) for j in range(3)), f"{s['tok'] / s['n']:.2f}", pc(s['agree'], s['n'])])
tab(['Run', 'Phase', 'Windows', 'Tokens', 'Accepted', 'Draft 1', 'Draft 2', 'Draft 3', 'Tokens / window', 'Draft 1 = target'], rows)

pairs = [(a, b) for a, b in [('nv-a1-2', 'nv-a1-1'), ('r1-a1', 'nv-a1-1'), ('2x-a1', 'nv-a1-1'), ('g4-a1', 'nv-a1-1'), ('c3r-a1', 'nv-a1-1'), ('2x-a1', 'r1-a1'),
                             ('c3r-a1', 'r1-a1'), ('g4-a1', 'r1-a1'), ('g4-a1', 'c3r-a1'), ('g4-a3', 'nv-a3'), ('g4-a3-new', 'nv-a3'), ('g4-a3-new', 'g4-a3')] if a in R and b in R]
print('## Differences in acceptance, points (95% interval over the requests)\n')
rows = []
for a, b in pairs:
    row = [f'{a} - {b}']
    for f in (lambda w: True, lambda w: w['ph'] == 'think', lambda w: w['ph'] == 'tool'):
        x, y = st(allw(a, f)), st(allw(b, f))
        row.append(f"{100 * (x['acc'] / x['off'] - y['acc'] / y['off']):+.1f} ({boot(a, b, f)})")
    rows.append(row)
tab(['Pair', 'All', 'Thinking', 'Tool calls'], rows)

print("## By the drafter's context since the restored position (prompt tokens read this turn + generated)\n")
B = [0, 100, 300, 1000, 2000, 4000, 1 << 40]
lab = [f'{a}-{b - 1}' if b < 1 << 40 else f'{a}+' for a, b in zip(B, B[1:])]
rows = []
for n in names:
    for what in ('accepted', 'draft 1 = target'):
        row = [n, what]
        for a, b in zip(B, B[1:]):
            s = st(allw(n, lambda w: a <= w['ctx'] < b))
            row.append((pc(s['acc'], s['off']) if what == 'accepted' else pc(s['agree'], s['n'])) + f" ({s['n']})")
        rows.append(row)
tab(['Run', 'Measure (windows)', *lab], rows)

print('## The same draft in both runs: windows that start at the same position of a request while all tokens so far are the same\n')
rows = []
for a, b in pairs:
    t = defaultdict(int); ps = [0.0, 0.0]; short = [0] * 4
    for x, y in zip(R[a], R[b]):
        assert x['n'] == y['n']
        ta, tb = ([(w['p'] + 1 + i, t_) for w in r['w'] for i, t_ in enumerate(w['c'])] for r in (x, y))
        same = 0
        for u, v in zip(ta, tb):
            if u != v: break
            same += 1
        lim = ta[same - 1][0] if same else -1          # the last position with the same token
        wb = {w['p']: w for w in y['w']}
        for w in x['w']:
            v = wb.get(w['p'])
            if v is None or w['p'] + 1 > lim: continue
            ga, gb = w['d'][0] == w['c'][0], v['d'][0] == v['c'][0]
            t['n'] += 1; t['a'] += ga; t['b'] += gb; t['only_a'] += ga and not gb; t['only_b'] += gb and not ga; t['samed'] += w['d'][0] == v['d'][0]
            ps[0] += w['prob'][0]; ps[1] += v['prob'][0]
            if w['ctx'] < 1000: short[0] += 1; short[1] += ga; short[2] += gb
    m = max(1, t['n'])
    rows.append([f'{a} / {b}', t['n'], f"{100 * t['a'] / m:.1f}% / {100 * t['b'] / m:.1f}%", f"{t['only_a']} / {t['only_b']}", f"{100 * t['samed'] / m:.1f}%",
                 f'{ps[0] / m:.3f} / {ps[1] / m:.3f}', f"{short[0]}: {pc(short[1], short[0])} / {pc(short[2], short[0])}"])
tab(['Pair', 'Windows', 'Draft 1 right', 'Right in one only', 'Same draft', 'Mean p', 'Context below 1,000: windows, right'], rows)
