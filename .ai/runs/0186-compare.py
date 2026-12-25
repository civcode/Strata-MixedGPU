#!/usr/bin/env python3
"""Report 0186: the task pi-documents beside report 0183's three live sessions of the C++ task (same setup, 10 minutes each), and how far pi came.
Numbers only.

    0186-compare.py [--out OUT]          OUT: the folder with handoff-0183 and handoff-0186 (default: out/)"""
import argparse, collections, contextlib, hashlib, io, json, runpy, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument('--out', type=Path, default=R / 'out')
a = ap.parse_args()
sys.argv = ['0183-compare.py', '--root', str(a.out / 'handoff-0183')]
with contextlib.redirect_stdout(io.StringIO()):
    old = runpy.run_path(str(Path(__file__).with_name('0183-compare.py')))
import phase_tps
LINES = (('thinking', 'thinking'), ('tool calls', 'writing tool calls'), ('answering', 'answering'))

def column(rec, res):
    f = old['figures'](old['of_live'](rec))
    f.pop('decode tok/s'); f.pop('reading and writing, s per 1,000 written tokens')       # the three phases are compared (PROJECT.md)
    (samples,) = res.rglob('phase_samples.jsonl')
    p = phase_tps.stats_of(phase_tps.load_samples(samples)).as_dict()
    whole = max(1, p['overall']['tokens'])
    for k in ('thinking tok/s', 'tool calls tok/s', 'thinking, % of tokens'):
        f.pop(k, None)
    for label, key in LINES:
        q = p.get(key) or {}
        n = q.get('tokens') or 0
        f[f'{label} tok/s'] = q.get('tps') if n >= 1000 or label != 'answering' else None
        f[f'{label}, tokens'] = int(n)
        f[f'{label}, % of tokens'] = 100 * n / whole
    return f

def tools(res):
    n = collections.Counter()
    for p in res.rglob('pi.jsonl'):
        for line in open(p, encoding='utf-8'):
            try:
                e = json.loads(line)
            except ValueError:
                continue                                  # cut off when pi was stopped
            if e.get('type') == 'tool_execution_start':
                n[e.get('toolName') or '?'] += 1
    return n

cols, used = {}, {}
for i in '123':
    (rec,) = (a.out / f'handoff-0183/recordings/live-{i}').glob('session-*.jsonl')
    res = a.out / f'handoff-0183/pi-live-{i}'
    cols[f'C++ {i}'], used[f'C++ {i}'] = column(rec, res), tools(res)
(rec,) = (a.out / 'handoff-0186/recordings/documents').glob('session-*.jsonl')
res = a.out / 'handoff-0186/pi-documents'
cols['documents'], used['documents'] = column(rec, res), tools(res)
old['show']('Documents beside the C++ task, 10 minutes each', cols)

names = sorted(set().union(*used.values()))
print('\n### Tool calls\n\n| | ' + ' | '.join(used) + ' |\n|---|' + '---:|' * len(used))
for n in names:
    print(f'| {n} | ' + ' | '.join(str(u[n]) for u in used.values()) + ' |')

print('\n### How far pi came')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
work = [w for w in res.rglob('work') if (w / 'documents').is_dir()]
if not work:
    raise SystemExit('no project folder found')
want = R / '.ai/runs/pi-documents/project/documents'
same = sum((work[0] / 'documents' / p.name).is_file() and sha(work[0] / 'documents' / p.name) == sha(p) for p in want.iterdir())
print(f'\ndocuments unchanged: {same} of {len(list(want.iterdir()))}\n\n| File | Words |\n|---|---:|')
for p in sorted((p for p in work[0].rglob('*') if p.is_file() and 'documents' not in p.relative_to(work[0]).parts), key=lambda p: p.stat().st_mtime):
    print(f'| {p.relative_to(work[0])} | {len(p.read_text(encoding="utf-8", errors="replace").split()):,} |')
