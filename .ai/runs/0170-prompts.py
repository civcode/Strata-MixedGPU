#!/usr/bin/env python3
"""Report 0170: where a prompt's reading time goes, per stage, from STRATA_PREFILL_TIMING and STRATA_SPLIT_TIMING, for the quick bench's five
fresh prompts; then what other layer splits would give (0170-model.py: a calculation).   0170-prompts.py OUT_DIR
Work and waiting: a phase's time runs to the next phase's mark.  R9700s: "embed+steps" is the upload of the rows (24 ms per 8,192 tokens);
what is above that is the wait for the stage before.  4070: "host grouping" is the GPU waiting for the CPU between two layers' phases."""
import importlib.util, re, sys
from pathlib import Path
out = Path(sys.argv[1])
sp = importlib.util.spec_from_file_location('m', Path(__file__).with_name('0170-model.py')); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
RUNS = {'tr-c3df': {'4070': 14, 'R9700 first': 18, 'R9700 second': 16}, 'tr-2x': {'R9700 first': 24, 'R9700 second': 24}}
LEN = {4059: '4K', 16098: '16K', 32089: '32K', 64080: '64K', 128015: '128K'}
UP = 24 / 8192
D = {}
for run, layers in RUNS.items():
    log = (out / f'quick-{run}/run-state/{run}/engine.log').read_text(errors='replace').splitlines()
    chunks, last = [], None
    for i, l in enumerate(log):
        if m := re.search(r'prefill timing: (\d+) tokens, GPU timeline (\d+) ms, wall (\d+) ms, host staging \d+ ms:(.*)', l):
            ph = {k.strip(): float(v) for k, v in re.findall(r'([a-z][^()]*?) (\d+) \([\d.]+%\)', m[4])}
            last = dict(T=int(m[1]), gpu=float(m[2]), wall=float(m[3]), ph=ph)
        elif last and (m := re.search(r'prefill timing: host: .*waiting for each chunk (\d+) ms, after each chunk .*? (\d+) ms, PLE (\d+) ms', l)):
            last.update(sync=int(m[1]), after=int(m[2]), ple=int(m[3])); chunks.append(last); last = None
        elif m := re.search(r'strata serve: prompt (\d+) tokens = 0 reused \+ \d+ read in (\d+) ms', l):
            n, wall = int(m[1]), int(m[2])
            if n in LEN:
                tail = '\n'.join(log[i:i + 16])
                g = lambda p: (lambda x: (int(x[1]), float(x[2])) if x else (0, 0.0))(re.search(p + r' (\d+) x [\d.]+ ms = ([\d.]+) ms', tail))
                S = {k: [] for k in layers}
                for c in chunks:
                    if c['sync'] or c['after']: S['R9700 second'].append(c)
                    elif c['ph'].get('host grouping', 0) > 0 and run == 'tr-c3df': S['4070'].append(c)
                    else: S['R9700 first'].append(c)
                p = re.search(r'paused the GPU for (\d+) ms during', tail)
                D[run, n] = dict(wall=wall, S=S, wait=g(r'prompt chunk \(wait\)'), rows=g('drafter prompt rows to shared memory'), mtp=g('MtpPrefill'), pause=int(p[1]) if p else 0)
            chunks = []
        elif re.search(r'strata serve: prompt \d+ tokens = ', l): chunks = []
fit = {}
for n, name in LEN.items():
    print(f'\n### {name} ({n:,} tokens)\n\n| Run, stage | Layers | Chunks | Chunk time, ms | GPU work, ms | Waiting inside, ms | Work / prompt wall | ms per layer and 1,000 tokens |\n|---|---:|---:|---:|---:|---:|---:|---:|')
    for run, layers in RUNS.items():
        d = D[run, n]
        for st, cs in d['S'].items():
            T = sum(c['T'] for c in cs)
            wait = sum(c['ph'].get('host grouping', 0) for c in cs) if st == '4070' else sum(max(0, c['ph'].get('embed+steps', 0) - UP * c['T']) if run == 'tr-c3df' or st == 'R9700 second' else 0 for c in cs)
            work = sum(c['gpu'] for c in cs) - wait
            nch = len(cs) if st != 'R9700 first' else -(-T // 8192)
            fit[run, n, st] = (work, wait, T, sum(c['wall'] for c in cs))
            assert T == n - 5, (run, n, st, T)
            print(f"| `{run}` {st} | {layers[st]} | {nch} | {(sum(c['gpu'] for c in cs) if st != 'R9700 first' else work) / T * 8192 if n > 5000 else work + wait:.0f} | {work:.0f} | {wait:.0f} | {100 * work / d['wall']:.0f}% | {work / layers[st] / T * 1000:.2f} |")
        print(f"| `{run}` whole prompt | 48 | | | | | {d['wall']:,} ms, {n / d['wall'] * 1000:,.0f} tok/s; driver pauses {d['pause']} ms | |")
    d = D['tr-c3df', n]; f = sum(c['wall'] for c in d['S']['4070']); s2 = d['S']['R9700 second']
    ends = sum(c['wall'] for c in s2)
    print(f"\n- first R9700 waited for the 4070's rows: {d['wait'][1]:.0f} ms in {d['wait'][0]} calls; second R9700 not reading: {d['wall'] - sum(c['gpu'] for c in s2):.0f} ms; 4070 without a chunk: {d['wall'] - f:.0f} ms of {d['wall']}"
          f"\n- drafter: rows to shared memory {d['rows'][1]:.0f} ms, MtpPrefill {d['mtp'][1]:.0f} ms in {d['mtp'][0]} calls (waiting included); after each chunk on the second R9700: {[c['after'] for c in s2]}")
    # the model with this prompt's own chunk times
    F = [c['wall'] for c in d['S']['4070']]; w0 = fit['tr-c3df', n, 'R9700 first'][0]
    ts = [c['T'] for c in d['S']['4070']]
    G0 = [w0 * t / sum(ts) for t in ts]; G1 = [c['gpu'] for c in s2]
    r = lambda **k: [round(x) for x in M.sim(F, G0, G1, **k)]
    m0 = r()
    print(f"- model: {m0[0]} ms (measured {d['wall']}), wait {m0[1]} ({d['wait'][1]:.0f}), MtpPrefill {m0[2]} ({d['mtp'][1]:.0f}); reading ahead past checkpoints {r(ck=lambda c: False)[0]}; and the drafter not waiting {r(ck=lambda c: False, waits=False)[0]}; checkpoint every 32,768: {r(ck=lambda c: c % 4 == 3)[0]}")
    print('\n| 4070 / first / second R9700 layers | as now, tok/s | reading ahead past checkpoints, tok/s |\n|---|---:|---:|')
    cal = d['wall'] - m0[0]                                        # what the model misses stays constant
    for L in (14, 13, 12, 11, 10):

        a = min(range(14, 24), key=lambda a: abs(sum(G0) / 18 * a - (sum(G1) / 16 * (48 - L - a))))
        F2 = [x + (f - x) * L / 14 for f, x in zip(F, [0.0049 * t + 13 for t in ts])]
        g0, g1 = [x / 18 * a for x in G0], [x / 16 * (48 - L - a) for x in G1]
        q = lambda **k: n / (M.sim(F2, g0, g1, **k)[0] + cal) * 1000
        print(f'| {L} / {a} / {48 - L - a} | {q():,.0f} | {q(ck=lambda c: False):,.0f} |')
