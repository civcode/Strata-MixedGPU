#!/usr/bin/env python3
"""Report 0185: each live session (0183) beside its old replay (greedy, answers limited to the recorded length) and its new one (pi's own limit and sampling).
Numbers only.   0185-compare.py [--out OUT_DIR]

The share of thinking is counted from the stream in all three (chunks), the speeds of the phases by the phase script, decode = all tokens / all seconds
(engine).  Only requests that have figures in the live session count for tokens, share and decode."""
import argparse, json, re, statistics as S, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import phase_tps, replay_session as rs
ap = argparse.ArgumentParser()
ap.add_argument('--out', type=Path, default=R / 'out')
OUT = ap.parse_args().out
LIMIT = {'thinking, % of the stream': 5, 'thinking tok/s': 5, 'tool calls tok/s': 5, 'decode tok/s': 5}

def figures(rows, samples, log):
    """rows: (thinking chunks, tool call chunks, tokens, ms, drafts, accepted)"""
    th, tc, n, ms, dn, da = (sum(c) for c in zip(*rows))
    p = phase_tps.stats_of(phase_tps.load_samples(samples)).as_dict()
    t = log.read_text(errors='replace') if log and log.is_file() else ''
    return {'answers': len(rows), 'tokens written': n, 'thinking, % of the stream': 100 * th / (th + tc), 'thinking tok/s': p['thinking']['tps'],
            'tool calls tok/s': p['writing tool calls']['tps'], 'decode tok/s': n / ms * 1000, 'drafts accepted %': 100 * da / max(1, dn), 'tokens per step': n / (n - da),
            'ms per step': ms / (n - da), 'answers with a lowered thinking limit': sum(int(x) > 1 for x in re.findall(r'thinking capped at \d+ of max_tokens (\d+)', t))}

def replay(d, name, seqs):
    q = d / f'replay-{name}/results/{name}/replay'
    if not (q / 'requests.jsonl').is_file():
        return None
    r = [x for x in map(json.loads, open(q / 'requests.jsonl')) if x['seq'] in seqs and x.get('predicted_ms')]
    return figures([(x['phases']['reasoning']['chunks'], x['phases']['tool_calls']['chunks'], x['predicted_n'], x['predicted_ms'], x['draft_n'] or 0, x['draft_accepted'] or 0) for x in r],
                   q / 'phase_samples.jsonl', d / f'replay-{name}/results/{name}-server.log')

diff = {'old': {k: [] for k in LIMIT}, 'new': {k: [] for k in LIMIT}}
for i in '123':
    d = OUT / 'handoff-0183'
    (f,) = (d / f'recordings/live-{i}').glob('session-*.jsonl')
    recs = [r for r in rs.load(f) if (r.get('timings') or {}).get('predicted_ms')]
    t = lambda r, k: r['timings'].get(k) or 0
    live = figures([(r['chunks']['reasoning'], r['chunks']['tool_calls'], t(r, 'predicted_n'), t(r, 'predicted_ms'), t(r, 'draft_n'), t(r, 'draft_n_accepted')) for r in recs],
                   d / f'pi-live-{i}/results/live-{i}/phase_samples.jsonl', d / f'pi-live-{i}/results/live-{i}-server.log')
    seqs = {r['seq'] for r in recs}
    col = {'live': live, 'old replay': replay(d, f'own-{i}', seqs), 'new replay': replay(OUT / 'handoff-0185', f'real-{i}', seqs)}
    col = {k: v for k, v in col.items() if v}
    print(f'\n### Session {i}\n\n| | ' + ' | '.join(col) + ' |\n|---|' + '---:|' * len(col))
    for k in live:
        print(f'| {k} | ' + ' | '.join(f'{v[k]:,}' if isinstance(v[k], int) else f'{v[k]:.2f}' if v[k] < 20 else f'{v[k]:.1f}' for v in col.values()) + ' |')
    for w, c in (('old', 'old replay'), ('new', 'new replay')):
        if c in col:
            for k in LIMIT:
                diff[w][k].append(col[c][k] - live[k] if '%' in k else 100 * (col[c][k] / live[k] - 1))
for w, title in (('old', 'Old replays (greedy, recorded length) against live'), ('new', "New replays (pi's own limit and sampling) against live")):
    if not diff[w]['decode tok/s']:
        continue
    print(f'\n### {title}\n\n| | session 1 / 2 / 3 | median | limit | within |\n|---|---|---:|---:|---|')
    ok = True
    for k, lim in LIMIT.items():
        u = ' points' if '%' in k else '%'
        m = S.median(diff[w][k]); ok &= abs(m) <= lim
        print(f'| {k} | ' + ' / '.join(f'{x:+.1f}' for x in diff[w][k]) + f' | {m:+.1f}{u} | {lim}{u} | {"yes" if abs(m) <= lim else "no"} |')
    print(f'\n{"All four hold: the replay behaves like the live session." if ok else "Not all four hold."}')
