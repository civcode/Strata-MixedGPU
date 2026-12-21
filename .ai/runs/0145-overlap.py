#!/usr/bin/env python3
"""Join the front's monotonic intervals to the host's ordered submissions. No cross-clock fit."""
import collections
from pathlib import Path
import re
from statistics import mean
import sys


def analyze(root, name):
    log = (root/name/'run-state'/name/'engine.log').read_text()
    windows = sorted((int(start), int(end), int(pos)) for pos, start, end in
                     re.findall(r'front span W (\d+) (\d+) (\d+)', log))
    starts, ends = ([int(x) for x in re.findall(r'front span '+ev+r' (\d+)', log)] for ev in 'CE')
    launches, chains = [], []
    for req in (root/'traces'/(name+'.trace')).read_text().split('# request ')[1:]:
        verdict = None
        for row in req.splitlines()[1:]:
            _, ev, seq, _, data = row.split()
            if ev == 'V':
                verdict = int(data)
            elif ev == 'CL':
                chains.append({-1: 'miss', 0: 'no guess', 1: 'hit'}[verdict])
            elif ev == 'L0':
                launches.append('guess' if int(data) >= 10 else 'real')
    spans = list(zip(windows, launches, strict=True))
    stats = collections.defaultdict(list)
    previous_end = 0
    for s, e, verdict in zip(starts, ends, chains, strict=True):
        assert previous_end <= s < e
        previous_end = e
        overlap = collections.Counter()
        for (lo, hi, _), kind in spans:
            if lo >= e:
                break
            overlap[kind] += max(0, min(e, hi) - max(s, lo)) / 1e6
        for group in (verdict, 'all'):
            stats[group].append(((e-s)/1e6, overlap['real'], overlap['guess']))
    for key, rows in stats.items():
        print(name, key, len(rows), 'chain / concurrent with real / with guess (ms)',
              ' / '.join(f'{mean(col):.3f}' for col in zip(*rows)))


if __name__ == '__main__':
    for name in sys.argv[2:]:
        analyze(Path(sys.argv[1]), name)
