#!/usr/bin/env python3
"""Report 0154 (from 0153-cpu.py, plus per-card W / busy % per phase): CPU load from the system probe (whole machine, per logical CPU, package power) per phase.

    0153-cpu.py replay DIR NAME ...   replays: decoding = inside a /metrics phase sample; prompt = otherwise with a GPU
                                      at work (R9700 > 60 W or 4070 busy > 20%); idle = the rest, within the replay
    0153-cpu.py quick DIR NAME ...    quick benches: no phase samples; busy (a GPU at work) / idle split, from the first
                                      to the last busy sample after the engine is up

CPU groups on the test machine (from the engine logs): logical 0 = HIP host thread, 1-15 = HIP pool workers,
16 = front host thread, 17-31 = front pool workers.
"""
import bisect
import json
import statistics as S
import sys
from pathlib import Path

GROUPS = {'host 0': [0], 'host pool 1-15': list(range(1, 16)), 'front 16': [16], 'front pool 17-31': list(range(17, 32))}


def gpu_busy(x):
    for g in x['gpu']:
        if g['name'].startswith('amd') and (g.get('w') or 0) > 60:
            return True
        if g['name'].startswith('nvidia') and (g.get('busy') or 0) > 20:
            return True
    return False


def stats(rows):
    if not rows:
        return None
    n = len(rows[0]['cores'])
    out = {'s': round(sum(r['dt'] for r in rows), 1), 'cpu': round(S.mean(r['cpu'] for r in rows), 1),
           'w': round(S.mean(r['cpu_w'] for r in rows if r.get('cpu_w') is not None), 1)}
    core = [S.mean(r['cores'][i] for r in rows) for i in range(n)]
    for k, ids in GROUPS.items():
        out[k] = round(S.mean(core[i] for i in ids), 1)
    out['cores'] = [round(c) for c in core]
    cards = sorted({g['name'] for r in rows for g in r['gpu']}, key=lambda c: (not c.startswith('nvidia'), c))
    def m(c, k):
        v = [g.get(k) for r in rows for g in r['gpu'] if g['name'] == c and g.get(k) is not None]
        return round(S.mean(v)) if v else '-'
    out['gpus'] = ' ; '.join(f"{m(c, 'w')} W / {m(c, 'busy')}%" for c in cards)
    return out


def replay(d, name):
    rd = d / 'results' / name / 'replay'
    ps = [json.loads(l) for l in (rd / 'phase_samples.jsonl').read_text().splitlines() if l.strip()]
    off = (rd / 'phase_samples.jsonl').stat().st_mtime - ps[-1]['t']
    wall = json.loads((rd / 'summary.json').read_text())['wall_s']
    t_end = ps[-1]['t'] + off
    t_beg = t_end - wall
    ends = [p['t'] for p in ps]
    sysl = [json.loads(l) for l in (d / f'system-{name}.jsonl').read_text().splitlines() if l.strip()][1:]
    cls = {'decoding': [], 'prompt': [], 'idle': []}
    for x in sysl:
        t = x['t']
        if not (t_beg <= t <= t_end):
            continue
        i = bisect.bisect_left(ends, t - off)
        dec = i < len(ps) and ps[i]['t'] - ps[i]['seconds'] - 0.01 <= t - off
        cls['decoding' if dec else 'prompt' if gpu_busy(x) else 'idle'].append(x)
    return {k: stats(v) for k, v in cls.items()}


def quick(d, name):
    sysl = [json.loads(l) for l in (d / f'system-{name}.jsonl').read_text().splitlines() if l.strip()][1:]
    busy = [i for i, x in enumerate(sysl) if gpu_busy(x)]
    # skip the start-up (loading and graph capture): from the first long idle gap after the first busy sample
    cls = {'busy': [], 'idle': []}
    if busy:
        for x in sysl[busy[0]:busy[-1] + 1]:
            cls['busy' if gpu_busy(x) else 'idle'].append(x)
    return {k: stats(v) for k, v in cls.items()}


mode, d = sys.argv[1], Path(sys.argv[2])
fn = replay if mode == 'replay' else quick
print(f'| Run | Phase | Seconds | CPU % (all 32) | Package W | ' + ' | '.join(GROUPS) + ' | 4070 ; R9700 #1 ; R9700 #2 |')
print('|---|---|---:|---:|---:|' + '---:|' * len(GROUPS) + '---|')
for name in sys.argv[3:]:
    sub = d / f'{mode}-{name}' if (d / f'{mode}-{name}').exists() else d / name
    for ph, s in fn(sub, name).items():
        if s:
            print(f"| {name} | {ph} | {s['s']} | {s['cpu']} | {s['w']} | " + ' | '.join(str(s[k]) for k in GROUPS) + f" | {s['gpus']} |")
if '--cores' in sys.argv:
    pass
