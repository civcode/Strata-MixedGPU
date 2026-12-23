#!/usr/bin/env python3
"""Report 0165: acceptance against the text since the last restored checkpoint, the point where the front-stage drafter's
context starts (g4) and the others' does not.   0165-context.py OUT_DIR
A request resumes the live state when it reuses everything up to the last committed token (within 2), else a checkpoint."""
import re, sys
from pathlib import Path
out = Path(sys.argv[1])
def load(n):
    log = (out / f'replay-{n}/run-state/{n}/engine.log').read_text(errors='replace')
    pr = [(int(a), int(b), int(g)) for a, b, g in re.findall(r'strata serve: prompt (\d+) tokens = (\d+) reused.*?, (\d+) generated', log)]
    ws, i, floor, end, rest = [], -1, 0, 0, 0
    for l in (out / f'traces/{n}.spec').read_text().splitlines():
        if l[0] == '#':
            i += 1
            if i and pr[i][1] < end - 2:
                floor, rest = pr[i][1], rest + 1
            end = pr[i][0] + pr[i][2]
        elif i > 0:
            h, pb, dr, _, co = l.split('|'); h = h.split()
            ws.append((int(h[1]) - floor, int(h[2]) - 1, int(h[3]), dr.split()[0] == co.split()[0]))
    return ws, rest
R = {n: load(n) for n in (out / 'plan.txt').read_text().split()}
print('checkpoint restores in the timed part:', {n: r for n, (_, r) in R.items()}, '\n')
B = [0, 500, 1000, 2000, 3000, 4000, 1 << 40]
def cell(names, a, b, k):
    w = [x for n in names for x in R[n][0] if a <= x[0] < b]
    return (100 * sum(x[2] for x in w) / sum(x[1] for x in w) if k == 0 else 100 * sum(x[3] for x in w) / len(w)), len(w)
for new, old in ((['g4-a1'], ['nv-a1-1', 'nv-a1-2', 'r1-a1', '2x-a1', 'c3r-a1']), (['g4-a3'], ['nv-a3']),
                 (['g4-a3-new'], ['nv-a3']), (['g4-a3-new'], ['g4-a3'])):      # the last two: report 0166
    if any(n not in R for n in new + old):
        continue
    for k, t in enumerate(('accepted', 'draft 1 = target')):
        print(f'{new[0]} against {" + ".join(old)}, {t}:')
        for a, b in zip(B, B[1:]):
            (x, n), (y, m) = cell(new, a, b, k), cell(old, a, b, k)
            each = [cell([o], a, b, k)[0] for o in old]
            print(f'  {a:5d}+ tokens: {x:.1f}% ({n}) / {y:.1f}% ({m}; {min(each):.1f}-{max(each):.1f})  {x - y:+.1f}')
