#!/usr/bin/env python3
"""Total power of benchmark runs over time: the cards in use plus the CPU package (the Human User, 2026-12-25).  Reads files only.

    power-levels.py NAME=RUN_DIR [NAME=RUN_DIR ...]       RUN_DIR: out/handoff-NNNN/replay-NAME or pi-NAME (holds system-NAME.jsonl and results/)
    power-levels.py out/handoff-0183 [...]                every run in a handoff's folder

Of each run only the test counts (system_probe.py, test_of: from the first timed request to the end of the last), reading and pauses included.  Average and
percentiles are over time: P10 = the power is lower than that for 10% of the time.  Cards not in use are left out.  Beside it the engine's decode speed
(all tokens / all seconds) and the tokens per kilojoule while the test ran."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import replay_session as rs, system_probe as sp
P = (10, 25, 50, 75, 90, 99)

def runs(args):
    for a in args:
        name, _, d = a.rpartition('=')
        d = Path(d)
        for f in sorted(d.glob('system-*.jsonl')) + (sorted(d.glob('*/system-*.jsonl')) if not name else []):
            yield name or f.stem[len('system-'):], f

def decode(f):
    """The engine's decode speed: a replay's own figures, or the request history of a live session."""
    res = f.parent / 'results' / f.stem[len('system-'):]
    if (res / 'replay/requests.jsonl').is_file():
        return rs.summarise(res / 'replay')['engine_decode_tps']
    rec = [r for x in (f.parents[1] / 'recordings' / f.stem[len('system-'):]).glob('session-*.jsonl') for r in rs.load(x) if (r.get('timings') or {}).get('predicted_ms')]
    return sum(r['timings']['predicted_n'] for r in rec) / sum(r['timings']['predicted_ms'] for r in rec) * 1000 if rec else None

def power(f):
    """[(seconds, W)] of the test, [(t, W)] with its times, tokens"""
    t = sp.test_of(f)
    if not t:
        return None
    rows = [r for r in sp.load(f)[1] if t['t0'] <= r['t'] <= t['t1'] and r.get('cpu_w') is not None and not any(a <= r['t'] <= b for a, b in t['skip'])]
    vram = {}
    for r in rows:
        for g in r['gpu']:
            vram[g['name']] = max(vram.get(g['name'], 0), g.get('vram_mib') or 0)
    return [(r['t'] - t['t0'], r['dt'], r['cpu_w'] + sum(g.get('w') or 0 for g in r['gpu'] if vram[g['name']] >= sp.IN_USE_MIB), r['cpu_w']) for r in rows], t

def percentile(x, p):
    """W below which the run was for p% of its time"""
    total, acc = sum(dt for _, dt, _, _ in x), 0.0
    for _, dt, w, _ in sorted(x, key=lambda y: y[2]):
        acc += dt
        if acc >= total * p / 100:
            return w

out, minutes = [], []
for name, f in runs(sys.argv[1:]):
    r = power(f)
    if not r or not r[0]:
        continue
    x, t = r
    s = sum(dt for _, dt, _, _ in x)
    avg = sum(dt * w for _, dt, w, _ in x) / s
    d = decode(f)
    out.append((name, s, avg, *(percentile(x, p) for p in P), sum(dt * c for _, dt, _, c in x) / s, d, t['tokens'] / (avg * s * t['share'] / 1000)))
    per = {}
    for a, dt, w, _ in x:
        e = per.setdefault(int(a // 60), [0.0, 0.0]); e[0] += dt * w; e[1] += dt
    minutes.append((name, [per[k][0] / per[k][1] if k in per else None for k in range(max(per) + 1)]))
if not out:
    raise SystemExit(__doc__)
print('| run | test, s | **average W** | ' + ' | '.join(f'P{p}' for p in P) + ' | of it CPU | decode, tok/s | tokens per kJ |\n|---|' + '---:|' * (len(P) + 5))
for o in out:
    print(f'| {o[0]} | {o[1]:.0f} | **{o[2]:.0f}** | ' + ' | '.join(f'{v:.0f}' for v in o[3:3 + len(P)]) + f' | {o[-3]:.0f} | ' + (f'{o[-2]:.1f}' if o[-2] else '-') + f' | {o[-1]:.0f} |')
print('\nAverage W in each minute of the test:')
for n, m in minutes:
    print(f'  {n:14}' + ' '.join(f'{v:4.0f}' if v is not None else '   -' for v in m))
both = [(o[2], o[-2]) for o in out if o[-2]]
if len(both) > 2:
    mx, my = (sum(v) / len(both) for v in zip(*both))
    c = sum((a - mx) * (b - my) for a, b in both) / (sum((a - mx) ** 2 for a, _ in both) * sum((b - my) ** 2 for _, b in both)) ** .5
    print(f'\nCorrelation of average W and decode speed over these {len(both)} runs: {c:+.2f} (1: more power always goes with more speed; 0: no relation)')
