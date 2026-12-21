#!/usr/bin/env python3
"""Report 0153: per-thread CPU from 0153-threads.sh (pidstat -t -u -w, 1 s), split by phase like 0153-cpu.py.

    0153-threads.py RUN_DIR NAME   (RUN_DIR = out/handoff-0153/replay-cpu-c3d)
Thread groups: by process (host = HIP engine, front = CUDA engine) and thread name; pool workers by their pinned CPU.
"""
import bisect, json, re, statistics as S, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

d, name = Path(sys.argv[1]), sys.argv[2]
pids = dict(re.findall(r'(host|front) (\d+)', (d / 'threads-pids.txt').read_text()))
role = {v: k for k, v in pids.items()}
day = datetime.fromtimestamp((d / 'pidstat.txt').stat().st_mtime).strftime('%Y-%m-%d')

# phases per system-probe sample (as 0153-cpu.py), then per second
rd = d / 'results' / name / 'replay'
ps = [json.loads(l) for l in (rd / 'phase_samples.jsonl').read_text().splitlines() if l.strip()]
off = (rd / 'phase_samples.jsonl').stat().st_mtime - ps[-1]['t']
ends = [p['t'] for p in ps]
sysl = [json.loads(l) for l in (d / f'system-{name}.jsonl').read_text().splitlines() if l.strip()][1:]


def busy(x):
    return any((g['name'].startswith('amd') and (g.get('w') or 0) > 60) or
               (g['name'].startswith('nvidia') and (g.get('busy') or 0) > 20) for g in x['gpu'])


sec = defaultdict(list)
for x in sysl:
    i = bisect.bisect_left(ends, x['t'] - off)
    dec = i < len(ps) and ps[i]['t'] - ps[i]['seconds'] - 0.01 <= x['t'] - off
    sec[int(x['t'])].append('decoding' if dec else 'prompt' if busy(x) else 'idle')
phase_of = {s: max(set(v), key=v.count) for s, v in sec.items()}

cur_tgid = None
acc = defaultdict(lambda: defaultdict(list))   # phase -> group -> [(cpu, cswch, nvcswch)]
for line in (d / 'pidstat.txt').read_text().splitlines():
    f = line.split()
    if len(f) < 14 or not re.match(r'\d\d:\d\d:\d\d', f[0]) or f[2] == 'UID':
        continue
    t = int(datetime.strptime(f'{day} {f[0]} {f[1]}', '%Y-%m-%d %I:%M:%S %p').timestamp())
    tgid, tid = f[3], f[4]
    if tgid != '-':
        cur_tgid = tgid
        continue
    cpu, cs, ncs, comm = float(f[9]), float(f[11]), float(f[12]), f[13].lstrip('|_')
    r = role.get(cur_tgid, 'other')
    if comm.startswith('strata-pool'):
        g = f'{r} pool workers'
    elif r in ('host', 'front'):
        g = f'{r} {comm}'
    else:
        g = comm
    ph = phase_of.get(t - 1, phase_of.get(t, 'outside'))   # pidstat stamps the end of its interval
    acc[ph][g].append((cpu, cs, ncs, t))

for ph in ('decoding', 'prompt', 'idle'):
    if ph not in acc:
        continue
    n = len({t for v in acc[ph].values() for *_, t in v})
    print(f'\n### {ph} ({n} s)\n')
    print('| Threads | Count | CPU % summed (100 = one logical CPU) | Voluntary switches/s per thread | Involuntary/s per thread |')
    print('|---|---:|---:|---:|---:|')
    rows = []
    for g, v in acc[ph].items():
        ts = defaultdict(list)
        for cpu, cs, ncs, t in v:
            ts[t].append((cpu, cs, ncs))
        nthr = max(len(x) for x in ts.values())
        tot = S.mean(sum(c for c, _, _ in x) for x in ts.values())
        vcs = S.mean(S.mean(c for _, c, _ in x) for x in ts.values())
        ivcs = S.mean(S.mean(c for _, _, c in x) for x in ts.values())
        rows.append((tot, g, nthr, vcs, ivcs))
    for tot, g, nthr, vcs, ivcs in sorted(rows, reverse=True):
        if tot >= 0.5:
            print(f'| {g} | {nthr} | {tot:.1f} | {vcs:.1f} | {ivcs:.1f} |')
