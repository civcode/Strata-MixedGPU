#!/usr/bin/env python3
"""Report 0164: fresh against guessed windows.   0164-classes.py OUT_DIR
1. Every 1+1 replay: the engine's 'pipeline classes' lines summed over the timed requests.
2. Traces (all requests): acceptance of verified windows by class and size (T=2 with --mtp-max-t 2: one MTP draft)."""
import re, sys
from collections import defaultdict
from pathlib import Path
out = Path(sys.argv[1])
for n in (out / 'plan.txt').read_text().split():
    k, t = 0, defaultdict(float)
    for l in (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace').splitlines():
        k += bool(re.search(r'strata serve: prompt \d+ tokens = .*drafts accepted', l))
        m = re.search(r'pipeline classes: fresh (\d+) windows ([\d.]+) ms ([\d.]+) tok \| speculative (\d+) windows ([\d.]+) ms ([\d.]+) tok', l)
        if m and k:
            for c, (w, ms, tok) in (('f', m.groups()[:3]), ('s', m.groups()[3:])):
                w = float(w); t[c] += w; t[c + 'ms'] += w * float(ms); t[c + 'tok'] += w * float(tok)
    if t:
        print(n, *(f"{x}: {t[c]:.0f} windows, {t[c + 'ms'] / t[c]:.2f} ms, {t[c + 'tok'] / t[c]:.2f} tok, {1000 * t[c + 'tok'] / t[c + 'ms']:.1f} tok/s;"
                   for c, x in (('f', 'fresh'), ('s', 'guess held')) if t[c]))
for f in sorted((out / 'traces').glob('*.trace')):
    acc = defaultdict(lambda: [0, 0, 0])
    for r in f.read_text().split('# request ')[1:]:
        T, spec = {}, {}
        for row in r.splitlines()[1:]:
            _, ev, seq, x0, x1 = row.split()
            if ev == 'Q0': T[seq], spec[seq] = int(x0), False
            elif ev == 'L0' and int(x1) >= 10: spec[seq] = True
            elif ev == 'V':
                a = acc[spec[seq], T[seq]]; a[0] += 1; a[1] += int(x0); a[2] += T[seq] - 1
    print(f.stem, *(f"\n  {'guess held' if s else 'fresh'} T={T}: {w} windows, accepted {a} of {o}" + (f' = {100 * a / o:.1f}%' if o else '') for (s, T), (w, a, o) in sorted(acc.items())))
