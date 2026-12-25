#!/usr/bin/env python3
"""Report 0183: live sessions beside replays, by the same figures.  Numbers only, no text of the recordings.

    0183-compare.py [--tokens 50000] [--root OUT/handoff-0183]

The live sessions and the slices are different work, so what is compared is speed, not totals: decode, reading time by size of the read, and the
seconds of work (reading and writing) per 1,000 written tokens.  A live session is also cut where it had written --tokens tokens, about what a slice
wrote while recording: later on its context is longer."""
import argparse, json, statistics as S, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import phase_tps, replay_session as rs
ap = argparse.ArgumentParser()
ap.add_argument('--tokens', type=int, default=50000)
ap.add_argument('--root', type=Path, default=R / 'out/handoff-0183')
a = ap.parse_args()
SIZES = ((0, 300), (300, 1000), (1000, 4000), (4000, 1 << 40))

def of_live(rec):
    out = []
    for r in rs.load(rec):
        u, t = r.get('usage') or {}, r.get('timings') or {}
        if not (u.get('prompt_tokens') and t.get('predicted_ms')):
            continue                                      # the last one, cut off when pi was stopped
        out.append(dict(new=u['prompt_tokens'] - ((u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0), read=t['prompt_ms'], ctx=u['prompt_tokens'],
                        n=t['predicted_n'], ms=t['predicted_ms'], dn=t.get('draft_n') or 0, da=t.get('draft_n_accepted') or 0, work=u['completion_tokens'],
                        t0=r['t_start'], t1=r['t_end']))
    return out

def of_replay(d):
    return [dict(new=r['prompt_tokens'] - (r['cached_tokens'] or 0), read=r['prompt_ms'], ctx=r['prompt_tokens'], n=r['predicted_n'], ms=r['predicted_ms'],
                 dn=r['draft_n'] or 0, da=r['draft_accepted'] or 0, work=r['completion_recorded'] or r['completion_tokens'])
            for r in map(json.loads, open(d / 'requests.jsonl')) if r.get('prompt_tokens') and r.get('predicted_ms')]

def cut(rows, tokens):
    out, n = [], 0
    for r in rows:
        if n >= tokens:
            break
        out.append(r); n += r['work']
    return out

def figures(rows, samples=None):
    read, ms, n, work = (sum(r[k] for r in rows) for k in ('read', 'ms', 'n', 'work'))
    f = {'requests': len(rows), 'written tokens': work, 'new tokens': sum(r['new'] for r in rows), 'context, median': S.median(r['ctx'] for r in rows),
         'reading s': read / 1000, 'Prompts, average of all, tok/s': sum(r['new'] for r in rows) / read * 1000, 'decode tok/s': n / ms * 1000}
    if samples and samples.is_file():
        p = phase_tps.stats_of(phase_tps.load_samples(samples)).as_dict()
        f.update({'thinking tok/s': p['thinking']['tps'], 'tool calls tok/s': p['writing tool calls']['tps'],
                  'thinking, % of tokens': 100 * p['thinking']['tokens'] / max(1, p['overall']['tokens'])})
    f['drafts accepted %'] = 100 * sum(r['da'] for r in rows) / max(1, sum(r['dn'] for r in rows))
    for lo, hi in SIZES:
        x = [r['read'] / 1000 for r in rows if lo <= r['new'] < hi]
        name = f'{lo:,} to {hi:,}' if hi < 1 << 40 else f'{lo:,} and more'
        f[f'reads of {name} new tokens: number'] = len(x)
        f[f'reads of {name} new tokens: median s'] = S.median(x) if x else None
    # the written tokens are the recorded ones: a replay writes its own, fewer
    f['reading and writing, s per 1,000 written tokens'] = (read / 1000 + work / (n / ms * 1000)) / work * 1000
    return f

def show(title, cols):
    print(f'\n### {title}\n\n| | ' + ' | '.join(cols) + ' |\n|---|' + '---:|' * len(cols))
    for k in dict.fromkeys(k for f in cols.values() for k in f):
        v = [f.get(k) for f in cols.values()]
        print(f'| {k} | ' + ' | '.join('-' if x is None else f'{x:,}' if isinstance(x, int) else f'{x:,.0f}' if x >= 1000 else f'{x:.1f}' if x >= 20 else f'{x:.2f}' for x in v) + ' |')

JUDGED = ('reading and writing, s per 1,000 written tokens', 'decode tok/s', 'thinking tok/s', 'tool calls tok/s',
          'reads of 0 to 300 new tokens: median s', 'reads of 300 to 1,000 new tokens: median s')
def judge(live, rep, only=JUDGED):
    print('\n| | live: median (range) | replays: median (range) | difference | the same? |\n|---|---:|---:|---:|---|')
    for k in only:
        x, y = [f[k] for f in live.values() if f.get(k)], [f[k] for f in rep.values() if f.get(k)]
        if not x or not y:
            print(f'| {k} | - | - | - | no data |'); continue
        d = 100 * (S.median(y) / S.median(x) - 1)
        ok = abs(d) <= 5 or min(x) <= S.median(y) <= max(x)
        g = lambda v: f'{S.median(v):.2f} ({min(v):.2f} to {max(v):.2f})'
        print(f'| {k} | {g(x)} | {g(y)} | {d:+.1f}% | {"yes" if ok else "no"} |')

live, first, rep = {}, {}, {}
for i in '123':
    for rec in (a.root / f'recordings/live-{i}').glob('session-*.jsonl'):
        rows = of_live(rec)
        (samples,) = list((a.root / f'pi-live-{i}').rglob('phase_samples.jsonl')) or [None]
        live[f'live-{i}'], first[f'live-{i}'] = figures(rows, samples), figures(cut(rows, a.tokens))
for w in 'abc':
    for q in (a.root / f'replay-early-{w}').rglob('replay/requests.jsonl'):
        rep[f'early-{w}'] = figures(of_replay(q.parent), q.parent / 'phase_samples.jsonl')
if live: show('Live, 10 minutes each', live)
if first: show(f'Live, until {a.tokens:,} tokens were written', first)
if rep: show('Replays of the first slices', rep)
if live and rep:
    print(f'\n### Replays against live: the whole 10 minutes'); judge(live, rep)
    print(f'\n### Replays against live: until {a.tokens:,} written tokens'); judge(first, rep, [k for k in JUDGED if 'thinking' not in k and 'tool calls' not in k])
print('\n"The same": the medians are within 5%, or the median of the replays lies inside the range of the live sessions.')
