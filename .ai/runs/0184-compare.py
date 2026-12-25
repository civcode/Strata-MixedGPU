#!/usr/bin/env python3
"""Report 0184: the eight replays side by side.  Decode = all tokens / all seconds.   0184-compare.py [--root OUT/handoff-0184]"""
import argparse, json, statistics as S, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import phase_tps, replay_session as rs
ap = argparse.ArgumentParser()
ap.add_argument('--root', type=Path, default=R / 'out/handoff-0184')
root = ap.parse_args().root

def one(name):
    d = root / f'replay-{name}' / 'results' / name / 'replay'
    if not (d / 'summary.json').is_file():
        return None
    s = rs.summarise(d)
    rows = [json.loads(x) for x in open(d / 'requests.jsonl')]
    n, ms, acc = (sum(r[k] or 0 for r in rows) for k in ('predicted_n', 'predicted_ms', 'draft_accepted'))
    p = phase_tps.stats_of(phase_tps.load_samples(d / 'phase_samples.jsonl')).as_dict()
    return {'decode tok/s': n / ms * 1000, 'overall by the phase script': p['overall']['tps'], 'thinking tok/s': p['thinking']['tps'], 'tool calls tok/s': p['writing tool calls']['tps'],
            'thinking, % of tokens': 100 * p['thinking']['tokens'] / p['overall']['tokens'], 'drafts accepted %': s['draft_acceptance_pct'], 'tokens per step': n / (n - acc),
            'ms per step': ms / (n - acc), 'reading s': s['prompt_seconds'], 'Prompts, average of all, tok/s': s['prompt_tps'], 'tokens written': n}

for su, title in (('set', "setup's 1+2"), ('usr', "the Human User's configuration")):
    runs = {f'{su}-{e}-{i}': one(f'{su}-{e}-{i}') for e in ('bench', 'plain') for i in '12'}
    runs = {k: v for k, v in runs.items() if v}
    if not runs:
        continue
    print(f'\n### {title}\n\n| | ' + ' | '.join(runs) + ' | plain against bench |\n|---|' + '---:|' * (len(runs) + 1))
    b, q = [v for k, v in runs.items() if '-bench-' in k], [v for k, v in runs.items() if '-plain-' in k]
    for k in next(iter(runs.values())):
        d = f"{100 * (S.mean(v[k] for v in q) / S.mean(v[k] for v in b) - 1):+.1f}%" if b and q else '-'
        print(f'| {k} | ' + ' | '.join(f'{v[k]:,.0f}' if v[k] >= 1000 else f'{v[k]:.2f}' for v in runs.values()) + f' | {d} |')
    if len(b) == len(q) == 2:
        x, y = [v['decode tok/s'] for v in b], [v['decode tok/s'] for v in q]
        d = 100 * (S.mean(y) / S.mean(x) - 1)
        apart = min(y) > max(x) or max(y) < min(x)
        print(f'\n{title}: decode plain against bench {d:+.1f}%, runs {"apart" if apart else "overlapping"}: '
              + (('our benchmark slows it down' if d > 0 else 'plain is slower') if apart and abs(d) >= 3 else 'no difference shown (under 3% or overlapping)'))
