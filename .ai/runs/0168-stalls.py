#!/usr/bin/env python3
"""Report 0168: stretches where an R9700 shows 95% busy or more at little power (50-125 W; real work draws 170-390 W) while the
NVIDIA card and the CPU idle, from the system probe.   0168-stalls.py MIN_SECONDS SYSTEM.jsonl..."""
import json, statistics as S, sys, time
from pathlib import Path
lim = float(sys.argv[1])
for f in sys.argv[2:]:
    s = [json.loads(l) for l in Path(f).read_text().splitlines()[1:] if l.strip()]
    run, found = [], []
    for x in s + [None]:
        ok = False
        if x:
            a = [g for g in x['gpu'] if g['name'].startswith('amd') and (g.get('busy') or 0) >= 95 and 50 <= (g.get('w') or 0) <= 125]
            nv = [g for g in x['gpu'] if g['name'].startswith('nvidia')]
            ok = bool(a) and x['cpu'] < 15 and all((g.get('busy') or 0) < 5 for g in nv)
        if ok: run.append((x['t'], a[0]['w'], x['cpu'], x['mem']['available'], x['mem']['swap_used']))
        else:
            if run and run[-1][0] - run[0][0] >= lim: found.append(run)
            run = []
    print(f"{Path(f).parent.parent.name}/{Path(f).stem[7:]}: " + ('; '.join(f"{time.strftime('%T', time.localtime(r[0][0]))} for {r[-1][0] - r[0][0]:.1f} s ({r[0][0] - s[0]['t']:.0f} s into the run), {S.mean(q[1] for q in r):.0f} W, CPU {S.mean(q[2] for q in r):.1f}%, MemAvailable {r[0][3]:.0f} MiB, swap {r[0][4]:.0f}->{r[-1][4]:.0f}" for r in found) or '-'))
