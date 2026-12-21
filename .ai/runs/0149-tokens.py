#!/usr/bin/env python3
"""Report 0149 (copy of 0144-tokens.py): greedy tokens, the guess gate on against off (c3, 4070 drafter, same layout),
and 0149's gate-off build against 0145's pipe-fd-fixed-trace.  OUT [OUT_0145]"""
import collections
import itertools
import json
import sys
from pathlib import Path


out = Path(sys.argv[1])


def tokens(name, baseline=None):
    if baseline is None:
        baseline = 'serial-exact' if name.endswith('-exact') else 'serial-trace'
    print(f'{name} against {baseline}:')
    serial, pipe = ([json.loads(line) for line in Path(n if '/' in n else out / n / 'tokens.jsonl').read_text().splitlines()]
                    for n in (baseline, name))
    for i, (a, b) in enumerate(zip(serial, pipe, strict=True)):
        label = f'chat {i + 1}' if i < 3 else f'agent turn {i - 3}'
        if a['prompt'] != b['prompt']:
            print(label, 'different input IDs; not compared')
            continue
        for k, (x, y) in enumerate(itertools.zip_longest(a['tokens'], b['tokens'])):
            if x == y:
                continue
            lp = a['lp'][k][1].split() if k < len(a['lp']) and a['lp'][k][0] == x else []
            alts = {int(t): float(p) for t, p in (entry.split(':') for entry in lp[2:])}
            gap = float(lp[1]) - alts[y] if y in alts else None
            print(f'{label}: first difference at token {k + 1}: {x} / {y}, '
                  f'gap {gap if gap is not None else "unjudged"} nat; '
                  f'lengths {len(a["tokens"])}/{len(b["tokens"])}')
            break
        else:
            print(f'{label}: all {len(a["tokens"])} tokens equal')


def trace(path):
    counts = collections.Counter()
    hip = None
    guess = None
    for line in path.read_text().splitlines():
        if line.startswith('#'):
            hip = guess = None
            continue
        _, ev, seq, _, data = line.split()
        seq, data = int(seq), int(data)
        if ev == 'Q0':
            counts['remote submissions'] += 1
        elif ev == 'L0' and data >= 10:
            counts['guessed launches'] += 1
            counts['guessed while prior HIP verify in flight'] += hip == seq - 1
            guess = seq
        elif ev == 'L1':
            counts['HIP launches'] += 1
            counts['premature HIP launches'] += guess == seq
            hip = seq
        elif ev == 'F1':
            hip = None
        elif ev == 'V':
            if guess == seq + 1:
                counts['verdicts accepting guess'] += data == 1
                counts['verdicts rejecting guess'] += data == -1
                guess = None
        elif ev == 'U':
            counts['remote undos'] += 1
    print(path.name, dict(counts))



old = Path(sys.argv[2]) / 'pipe-fd-fixed-trace' / 'tokens.jsonl' if len(sys.argv) > 2 else None
tokens('tok-gate-trace', 'tok-off-trace')
if old and old.exists():
    tokens(str(out / 'tok-off-trace' / 'tokens.jsonl'), str(old))
for p in sorted((out / 'traces').glob('*.trace')):
    trace(p)
