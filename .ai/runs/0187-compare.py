#!/usr/bin/env python3
"""Report 0187: all four agent tasks side by side, the same setup, 10 minutes each: C++ (report 0183, three sessions), documents (0186), Python and web
(0187), and how far pi came.  Numbers and names of pi's files only.

    0187-compare.py [--out OUT]          OUT: the folder with handoff-0183, -0186 and -0187 (default: out/)"""
import argparse, contextlib, hashlib, io, runpy, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument('--out', type=Path, default=R / 'out')
a = ap.parse_args()
sys.argv = ['0186-compare.py', '--out', str(a.out)]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(Path(__file__).with_name('0186-compare.py')))
cols, used, res = g['cols'], g['used'], {}
for n in ('python', 'web'):
    recs = list((a.out / f'handoff-0187/recordings/{n}').glob('session-*.jsonl'))
    if len(recs) != 1:
        print(f'{n}: {len(recs)} recordings, left out'); continue
    res[n] = a.out / f'handoff-0187/pi-{n}'
    cols[n], used[n] = g['column'](recs[0], res[n]), g['tools'](res[n])
g['old']['show']('Four tasks on 1+2, 10 minutes each', cols)
names = sorted(set().union(*used.values()))
print('\n### Tool calls\n\n| | ' + ' | '.join(used) + ' |\n|---|' + '---:|' * len(used))
for n in names:
    print(f'| {n} | ' + ' | '.join(str(u[n]) for u in used.values()) + ' |')

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for n, d in res.items():
    want = R / f'.ai/runs/pi-{n}/project'
    given = [p.relative_to(want) for p in want.rglob('*') if p.is_file()]
    work = [w for w in d.rglob('work') if (w / 'data').is_dir()]
    print(f'\n### How far pi came: {n}')
    if not work:
        print('\nno project folder found'); continue
    w = work[0]
    same = sum((w / p).is_file() and sha(w / p) == sha(want / p) for p in given)
    print(f'\ngiven files unchanged: {same} of {len(given)}\n\n| File | Lines |\n|---|---:|')
    own = [p for p in w.rglob('*') if p.is_file() and p.relative_to(w) not in given and not {'__pycache__', '.git', 'node_modules'} & set(p.relative_to(w).parts)]
    total = 0
    for p in sorted(own, key=lambda p: p.stat().st_mtime):
        k = p.read_text(encoding='utf-8', errors='replace').count('\n'); total += k
        print(f'| {p.relative_to(w)} | {k:,} |')
    print(f'| **{len(own)} files** | **{total:,}** |')
