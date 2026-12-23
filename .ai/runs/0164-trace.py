#!/usr/bin/env python3
"""Report 0164: does drafting for the guessed window B delay the 4070's windows?   0164-trace.py OUT_DIR NAME...

Front clock (engine.log, STRATA_SPLIT_TIMING + STRATA_PIPELINE_TRACE): W = a window on the 4070, launch to done; C = a
drafter chain launched; E = its last output (a chain the gate extends has two: A's drafts, then B's).
Host clock (the trace file): Q0 queued on the 4070, L1 launched on the R9700 (behind the 4070's ready word), V verdict.
The two are joined by order, never by time."""
import re, statistics as S, sys
from bisect import bisect_right
from pathlib import Path


def q(v):
    v = sorted(v)
    return f'{S.median(v):6.2f} / {v[min(len(v) - 1, int(.9 * len(v)))]:6.2f} (n {len(v)})' if v else '-'


def merge(iv):
    r = []
    for a, b in sorted(iv):
        if r and a <= r[-1][1]:
            r[-1][1] = max(r[-1][1], b)
        else:
            r.append([a, b])
    return r


def inter(iv, a, b):
    """ns of [a, b] covered by the merged intervals iv."""
    i, t = max(0, bisect_right(iv, [a, a]) - 1), 0
    while i < len(iv) and iv[i][0] < b:
        t += max(0, min(b, iv[i][1]) - max(a, iv[i][0]))
        i += 1
    return t


def run(out, name):
    log = (out / f'replay-{name}' / 'run-state' / name / 'engine.log').read_text(errors='replace')
    W = sorted((int(a), int(b), int(p)) for p, a, b in re.findall(r'front span W (-?\d+) (\d+) (\d+)', log))
    C, E = (sorted(int(x) for x in re.findall(rf'front span {k} (\d+)', log)) for k in 'CE')
    wins, kinds, spacing, v_l1, v_q0, lost = [], [], [], [], [], [0, 0]
    reqs = (out / 'traces' / f'{name}.trace').read_text().split('# request ')[1:]
    for r_i, r in enumerate(reqs):
        last = lv = lq = None
        live = {}
        for row in r.splitlines()[1:]:
            t, ev, seq, x0, x1 = row.split()
            t, seq, x0, x1 = float(t), int(seq), int(x0), int(x1)
            if ev == 'Q0':
                live[seq] = {'T': x0, 'spec': False, 'req': r_i}
                wins.append(live[seq])
                if lq is not None: v_q0.append(t - lq)
                lq = None
            elif ev == 'L0' and x1 >= 10: live[seq]['spec'] = True
            elif ev == 'L1':
                if last is not None: spacing.append(t - last)
                if lv is not None: v_l1.append(t - lv)
                last, lv = t, None
            elif ev == 'V':
                lv = lq = t
                live[seq]['accepted'] = x0
                if x1 == -1:       # B ran on a wrong guess: its drafts are thrown away
                    lost[0] += 1
                    lost[1] += live[seq + 1]['T'] - 1
            elif ev == 'CL': kinds.append(x0)
    print(f'## {name}\n\n{len(reqs)} requests; W {len(W)}, Q0 {len(wins)}; C {len(C)}, CL {len(kinds)}; E {len(E)}')
    if len(W) != len(wins) or len(C) != len(kinds):
        raise SystemExit('the front and host records do not pair up')
    A_iv, B_iv, ext = [], [], 0
    for i, (c, k) in enumerate(zip(C, kinds)):
        nxt = C[i + 1] if i + 1 < len(C) else 1 << 62
        es = [e for e in E[bisect_right(E, c):bisect_right(E, c) + 3] if e < nxt]
        if not es: continue
        if k == 1: B_iv.append((c, es[-1]))              # forced over A's drafts: everything it adds is for B
        else:
            A_iv.append((c, es[0]))
            if len(es) > 1:
                ext += 1
                B_iv.append((es[0], es[-1]))
    Bm, Am, Wm = merge(B_iv), merge(A_iv), merge([(a, b) for a, b, _ in W])
    for (a, b, _), w in zip(W, wins):
        w['ms'], w['ov'] = (b - a) / 1e6, inter(Bm, a, b) / 1e6
    print(f'chains: {kinds.count(1)} over a guess that held, {kinds.count(2)} fresh, of these {ext} drafted on for B')
    print('drafting, ms median / p90: for A', q([(b - a) / 1e6 for a, b in A_iv]), '; for B', q([(b - a) / 1e6 for a, b in B_iv]))
    off = sum(w['T'] - 1 for w in wins if 'accepted' in w); acc = sum(w['accepted'] for w in wins if 'accepted' in w)
    print(f'drafts in verified windows: {acc} of {off} accepted ({100 * acc / off:.1f}%); thrown away with wrong guesses: '
          f'{lost[1]} drafts in {lost[0]} windows; accepted of all launched: {100 * acc / (off + lost[1]):.1f}%')
    print("\n4070's window, launch to done, ms median / p90:")
    print('  all           ', q([w['ms'] for w in wins]))
    for kind in (False, True):
        ws = [w for w in wins if w['spec'] == kind]
        print('  guessed (B)   ' if kind else '  confirmed (A) ', q([w['ms'] for w in ws]))
        for T in sorted({w['T'] for w in ws}):
            sel = [w for w in ws if w['T'] == T]
            print(f'    T={T}: all {q([w["ms"] for w in sel])}; no drafting for B beside it {q([w["ms"] for w in sel if w["ov"] < .05])}; '
                  f'beside it {q([w["ms"] for w in sel if w["ov"] >= .05])}; overlap ms {q([w["ov"] for w in sel if w["ov"] >= .05])}')
    print('\nR9700 launch to launch, ms median / p90:', q(spacing))
    print('verdict -> next R9700 launch:', q(v_l1))
    print('verdict -> next window queued on the 4070:', q(v_q0))
    dec = 0
    bounds = {}
    for (a, b, _), w in zip(W, wins):
        x = bounds.setdefault(w['req'], [a, b]); x[1] = max(x[1], b)
    span = sum(b - a for a, b in bounds.values())
    share = lambda iv: 100 * sum(inter(iv, a, b) for a, b in bounds.values()) / span
    print(f'\nshare of the decode time (first window to last, all requests, {span / 1e9:.1f} s): a window on the 4070 {share(Wm):.1f}%, '
          f'drafting for A {share(Am):.1f}%, for B {share(Bm):.1f}%, any of them {share(merge(Wm + Am + Bm)):.1f}%')
    tb = sum(b - a for a, b in Bm)
    if tb:
        print(f'while drafting for B ({tb / 1e9:.2f} s): a window runs on the 4070 in {100 * sum(inter(Wm, a, b) for a, b in Bm) / tb:.1f}% of the time')
    print()


for n in sys.argv[2:]:
    run(Path(sys.argv[1]), n)
