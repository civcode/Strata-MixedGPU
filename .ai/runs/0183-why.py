#!/usr/bin/env python3
"""Report 0183: why does a live session's own replay write faster?  Reads files only; numbers only, no text of the recordings.

    0183-why.py [--root OUT/handoff-0183]

Decode speed = tokens per step x steps per second.  More tokens per step: more drafts were right, so the text or the sampling differs.  More steps per
second: the machine ran faster, so something beside the model differs (pi, the recording proxy, driver pauses).  And the mix: thinking is written more
slowly than tool calls, so a replay with less thinking is faster on average without any part of it being faster."""
import argparse, json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import phase_tps, replay_session as rs
ap = argparse.ArgumentParser()
ap.add_argument('--root', type=Path, default=R / 'out/handoff-0183')
root = ap.parse_args().root
KEYS = ('temperature', 'top_p', 'top_k', 'min_p', 'seed', 'presence_penalty', 'repetition_penalty')

def one(n, ms, dn, da, samples):
    p = phase_tps.stats_of(phase_tps.load_samples(samples)).as_dict()
    th, tc = p['thinking'], p['writing tool calls']
    return dict(tokens=n, decode=n / ms * 1000, accepted=100 * da / dn, per_step=n / (n - da), ms_step=ms / (n - da), think=th['tps'], tool=tc['tps'],
                share=100 * th['tokens'] / (th['tokens'] + tc['tokens']))

def show(k, a, b, form='{:.1f}'):
    print(f'| {k} | {form.format(a)} | {form.format(b)} | {100 * (b / a - 1):+.1f}% |')

def guesses(name):
    """1+2 starts the next window before the current one is checked, on a guess: windows, started on a guess, guess held, rolled back."""
    logs = [root / 'run-state' / name / 'engine.log'] + sorted(root.glob(f'*{name}/**/engine.log'))
    log = next((x for x in logs if x.is_file()), None)
    c = [0, 0, 0, 0]
    for l in open(log, errors='replace') if log else ():
        if m := re.search(r'strata pipeline: (\d+) windows in .*?: (\d+) speculative, (\d+) on the path, (\d+) rolled back', l):
            c = [a + int(b) for a, b in zip(c, m.groups())]
    return c if c[0] else None

for i in '123':
    (f,) = (root / f'recordings/live-{i}').glob('session-*.jsonl')
    (ls,) = (root / f'pi-live-{i}').rglob('phase_samples.jsonl')
    (q,) = (root / f'replay-own-{i}').rglob('replay/requests.jsonl')
    recs = rs.load(f)
    rows = {r['seq']: r for r in map(json.loads, open(q))}
    pairs = [(r, rows[r['seq']]) for r in recs if (r.get('timings') or {}).get('predicted_ms') and rows.get(r['seq'], {}).get('predicted_ms')]
    t = [r['timings'] for r, _ in pairs]
    live = one(sum(x['predicted_n'] for x in t), sum(x['predicted_ms'] for x in t), sum(x.get('draft_n') or 0 for x in t), sum(x.get('draft_n_accepted') or 0 for x in t), ls)
    s = [y for _, y in pairs]
    rep = one(sum(y['predicted_n'] for y in s), sum(y['predicted_ms'] for y in s), sum(y['draft_n'] or 0 for y in s), sum(y['draft_accepted'] or 0 for y in s), q.with_name('phase_samples.jsonl'))
    print(f'\n### Session {i}: {len(pairs)} requests with figures on both sides\n\n| | live | replay | difference |\n|---|---:|---:|---:|')
    show('tokens written', live['tokens'], rep['tokens'], '{:.0f}')
    show('decode, tok/s', live['decode'], rep['decode'])
    show('drafts accepted, %', live['accepted'], rep['accepted'])
    show('**tokens per step**', live['per_step'], rep['per_step'], '{:.3f}')
    show('**ms per step**', live['ms_step'], rep['ms_step'], '{:.2f}')
    show('thinking, tok/s', live['think'], rep['think'])
    show('tool calls, tok/s', live['tool'], rep['tool'])
    show('thinking, % of the tokens', live['share'], rep['share'])
    a, b = guesses(f'live-{i}'), guesses(f'own-{i}')
    if a and b:
        show('windows started on a guess, %', 100 * a[1] / a[0], 100 * b[1] / b[0])
        show('**of these the guess held, %**', 100 * a[2] / max(1, a[1]), 100 * b[2] / max(1, b[1]))
    else:
        print('| guesses | no lines in the log | | |')
    w = live['share'] / 100
    mix = lambda d: 1 / (w / d['think'] + (1 - w) / d['tool'])
    show('**decode with the live mix in both, tok/s**', mix(live), mix(rep))
    same = sum(r['usage']['prompt_tokens'] == y['prompt_tokens'] for r, y in pairs)
    ended = sum(y['predicted_n'] < r['timings']['predicted_n'] - 2 for r, y in pairs)
    print(f"\nPrompts of the same length: {same} of {len(pairs)}. Answers shorter than live: {ended}, longer: {sum(y['predicted_n'] > r['timings']['predicted_n'] + 2 for r, y in pairs)}.")
    sent = {k: sorted({str(json.loads(r['request']).get(k, 'not sent')) for r, _ in pairs}) for k in KEYS}
    print('Sampling in pi\'s requests: ' + ', '.join(f'{k} {"/".join(v)}' for k, v in sent.items()) + '. The replay: temperature 0.')
    mine = (115.6, 162.8)                                 # docs/TEST_SETUP.md: his 15-minute pi session on 1+2, 146.2 tok/s, 27% thinking
    print(f"Against the Human User's session (146.2 tok/s): thinking {100 * (live['think'] / mine[0] - 1):+.1f}%, tool calls {100 * (live['tool'] / mine[1] - 1):+.1f}%; "
          f"his speeds with this session's mix: {1 / (w / mine[0] + (1 - w) / mine[1]):.1f} tok/s, live here {live['decode']:.1f}.")
