#!/usr/bin/env python3
"""Report 0152: greedy token probes (copy of 0144-tokens.py's comparison) and the c3 / m trace overlap.

    0152-tokens.py OUT tokens NAME:BASELINE ...   first difference per request, judged by the baseline's top-5 logprobs
    0152-tokens.py OUT trace NAME ...             trace timings and overlap counts
    0152-tokens.py OUT windows NAME              tab-separated scheduler times for each window instance
    0152-tokens.py OUT path NAME ...             the on-path speculative window's critical path (medians)
    0152-tokens.py OUT lpfirst NAME:BASELINE ... the first token whose top-5 logprobs differ at all, per request
"""
import itertools
import json
import statistics
import sys
from pathlib import Path

out = Path(sys.argv[1])


def tokens(name, baseline):
    print(f'{name} against {baseline}:')
    base, other = ([json.loads(line) for line in (out / n / 'tokens.jsonl').read_text().splitlines()] for n in (baseline, name))
    counts = {'exact': 0, 'within': 0, 'over': 0, 'unjudged': 0}
    for i, (a, b) in enumerate(zip(base, other, strict=True)):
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
            kind = 'unjudged' if gap is None else 'within' if gap <= 1.0 else 'over'
            counts[kind] += 1
            print(f'  {label}: first difference at token {k + 1}: {x} / {y}, '
                  f'gap {f"{gap:.3f}" if gap is not None else "unjudged"} nat ({kind}); lengths {len(a["tokens"])}/{len(b["tokens"])}')
            break
        else:
            counts['exact'] += 1
            print(f'  {label}: all {len(a["tokens"])} tokens equal')
    print('  ', counts)


def trace(name, window_table=False):
    """Window instances from STRATA_PIPELINE_TRACE (an undone window's seq is reused: a new instance starts at its
    queueing on the front process, Q0, in c3, or at its launch on stage 0 otherwise).  Events: Q0 queued on the front
    process; L0 x1 = st (A) or 10 + st (B, speculative) launched on front stage st; F0 x0 = front stages done; L1 / F1
    the last stage; V the verdict.  The first R9700 is front stage 1 in c3 and front stage 0 (after the 4070, in one
    launch) otherwise."""
    path = out / 'traces' / f'{name}.trace'
    reqs, cur = [], None
    for line in path.read_text().splitlines():
        if line.startswith('#'):
            cur = []
            reqs.append(cur)
            continue
        t, ev, seq, x0, x1 = line.split()
        cur.append((float(t), ev, int(seq), int(x0), int(x1)))
    c3 = any(ev == 'Q0' for r in reqs for _, ev, *_ in r)
    r1 = 1 if c3 else 0          # the first R9700's front stage
    inst = []
    undo = undo_host = 0
    for r_i, r in enumerate(reqs):
        live = {}
        for t, ev, seq, x0, x1 in r:
            if ev == 'U':
                undo += 1
                undo_host += 'l' in live.get(seq + 1, {})
            new = ev == 'Q0' if c3 else (ev == 'L0' and x1 % 10 == 0)
            if new:
                live[seq] = {'spec': False, 'req': r_i + 1, 'seq': seq}
                inst.append(live[seq])
            w = live.get(seq)
            if w is None:
                continue
            if ev == 'Q0':
                w['q'] = t
            elif ev == 'L0':
                if x1 >= 10:
                    w['spec'] = True
                if x1 % 10 == r1:
                    w['l'] = t
            elif ev == 'F0' and x0 == r1 + 1:
                w['f'] = t
            elif ev in ('L1', 'F1', 'V'):
                w.setdefault(ev, t)
    if window_table:
        print('request\tseq\tspeculative\t4070_queued_ms\tR9700_1_launch_ms\tR9700_1_finish_ms\tR9700_2_launch_ms\tR9700_2_finish_ms')
        for w in inst:
            print('\t'.join(str(w.get(k, '')) for k in ('req', 'seq', 'spec', 'q', 'l', 'f', 'L1', 'F1')))
        return
    med = lambda v: f'{statistics.median(v):.2f}' if v else '-'
    spec = [w for w in inst if w['spec']]
    fresh = [w for w in inst if not w['spec']]
    print(f'{name}: {len(reqs)} requests; {len(inst)} windows ({len(spec)} speculative, {len(fresh)} fresh)')
    if c3:
        print(f'  undo events: {undo}, of which {undo_host} reached R9700 #1')
        # CPU-observed in-flight intervals, not a GPU execution timeline.
        ivs = [(w['req'], w['l'], w['f'], id(w)) for w in inst if 'l' in w and 'f' in w]   # times are per request

        def overlaps(w):
            return 'q' in w and any(r == w['req'] and a <= w['q'] < b and i != id(w) for r, a, b, i in ivs)
        n_ovl = sum(1 for w in inst if overlaps(w))
        print(f'  queued on the 4070 while another window was in flight on the first R9700: {n_ovl} of {len(inst)} '
              f'({100 * n_ovl / len(inst):.1f}%); of the speculative: {sum(1 for w in spec if overlaps(w))} of {len(spec)}; '
              f'of the fresh: {sum(1 for w in fresh if overlaps(w))} of {len(fresh)}')
        for label, ws in (('fresh', fresh), ('speculative', spec)):
            print(f'  {label}: median ms queued on 4070 -> launched on R9700 #1 {med([w["l"] - w["q"] for w in ws if "l" in w])}; '
                  f'launched -> done on R9700 #1 {med([w["f"] - w["l"] for w in ws if "f" in w and "l" in w])}; '
                  f'queued -> launched on R9700 #2 {med([w["L1"] - w["q"] for w in ws if "L1" in w])}; '
                  f'R9700 #2 {med([w["F1"] - w["L1"] for w in ws if "F1" in w])}')
    else:
        for label, ws in (('fresh', fresh), ('speculative', spec)):
            print(f'  {label}: median ms launched on 4070 + R9700 #1 -> done {med([w["f"] - w["l"] for w in ws if "f" in w and "l" in w])}; '
                  f'launched there -> launched on R9700 #2 {med([w["L1"] - w["l"] for w in ws if "L1" in w and "l" in w])}; '
                  f'R9700 #2 {med([w["F1"] - w["L1"] for w in ws if "F1" in w])}')
        print('  queued on the 4070 while another window ran on the first R9700: 0 (one launch runs the 4070, then R9700 #1)')


def lpfirst(name, baseline):
    print(f'{name} against {baseline} (first token with any logprob difference):')
    base, other = ([json.loads(line) for line in (out / n / 'tokens.jsonl').read_text().splitlines()] for n in (baseline, name))
    for i, (x, y) in enumerate(zip(base, other)):
        first = next((k + 1 for k, (tx, ty) in enumerate(zip(x['tokens'], y['tokens']))
                      if tx != ty or x['lp'][k][1] != y['lp'][k][1]), None)
        print(f'  request {i + 1} (prompt {len(x["prompt"])} tokens): {first or "none"}')


def path(name):
    """For each speculative window B that its predecessor A's verdict confirmed: A-1's verdict -> B made from the chain
    (CD) -> B starts on the front (Q0 in c3, its launch on stage 0 otherwise) -> launched on the first R9700 -> done
    there -> launched on the last stage; and A's last stage to its verdict."""
    c3 = 'c3' in name
    reqs, cur = [], None
    for line in (out / 'traces' / f'{name}.trace').read_text().splitlines():
        if line.startswith('#'):
            cur = []
            reqs.append(cur)
            continue
        t, e, seq, x0, x1 = line.split()
        cur.append((float(t), e, int(seq), int(x0), int(x1)))
    keys = ('V(A-1) -> CD(B)', 'CD -> B starts on the front', 'front start -> R9700 #1 launch', 'R9700 #1 launch -> done',
            'done -> last stage launch', "A's last stage -> V(A)", 'V(A) -> last stage launch of B', 'last-stage launch to launch')
    seg = {k: [] for k in keys}
    for r in reqs:
        ev = {}
        for t, e, seq, x0, x1 in r:
            key = (('L0B' if x1 >= 10 else 'L0A'), seq, x1 % 10) if e == 'L0' else ('F0', seq, x0) if e == 'F0' \
                else ('V', seq, x1) if e == 'V' else (e, seq)
            ev[key] = t   # the last instance (an undone window's seq is reused)
        for key, t in list(ev.items()):
            if key[0] != 'V' or key[2] != 1:
                continue
            a = key[1]
            b = a + 1
            vprev = [ev[x] for x in ev if x[0] == 'V' and x[1] == a - 1]
            cd = ev.get(('CD', a))
            fs = ev.get(('Q0', b)) if c3 else ev.get(('L0B', b, 0))
            l1 = ev.get(('L0B', b, 1)) if c3 else fs
            fd = ev.get(('F0', b, 2 if c3 else 1))
            L1b, L1a = ev.get(('L1', b)), ev.get(('L1', a))
            if None in (cd, fs, l1, fd, L1b, L1a) or not vprev:
                continue
            for k, v in zip(keys, (cd - vprev[0], fs - cd, l1 - fs, fd - l1, L1b - fd, t - L1a, L1b - t, L1b - L1a)):
                seg[k].append(v)
    print(f'{name}: {len(seg[keys[-1]])} on-path speculative windows; median ms:')
    for k, v in seg.items():
        print(f'  {k:34s} {statistics.median(v):6.2f}')


mode = sys.argv[2]
for arg in sys.argv[3:]:
    if mode == 'tokens':
        tokens(*arg.split(':'))
    elif mode == 'lpfirst':
        lpfirst(*arg.split(':'))
    elif mode == 'path':
        path(arg)
    elif mode in ('trace', 'windows'):
        trace(arg, window_table=mode == 'windows')
    else:
        raise SystemExit(f'unknown mode: {mode}')
