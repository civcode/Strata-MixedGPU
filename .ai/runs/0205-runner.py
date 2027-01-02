#!/usr/bin/env python3
"""Report 0205: 1+2 with the layers divided in four ways, Q2_0. Which division takes load and fan noise off the first R9700 without costing speed, and why is that card so much busier than the second?

    0205-runner.py prepare      checks report 0203's configuration and report 0204's engine, writes configs/. exit 3: not as expected
    0205-runner.py series       an idle minute, then the runs of PLAN in their order; what is done is skipped
    0205-runner.py run NAME     one of them
    0205-runner.py tables       the choice by the rule, and the tables

  Layers on the 4070 / first / second R9700:   a 14/18/16 (today)   b 15/17/16   c 15/16/17   d 15/15/18
  Order a b c d d c b a: each twice, and the cards' warming falls on all four alike.  Each run: session-0156b, 54 requests, one agent.
  Every run writes the engine's step trace (STRATA_PIPELINE_TRACE, host clock): when each step was handed to a card and when it was done.  The first R9700 gets a step while
  the 4070 still computes it and waits for it on the card, which counts as busy; the tables separate that waiting from the computing.
  (STRATA_SPLIT_TIMING does not time the overlapped steps of two AMD cards.)

The rule, fixed before the runs (the Human User, 2027-01-02), on the means of the two runs:
  1. out: thinking, tool calls or prompts more than 3% slower than a
  2. of the rest: the lowest average fan of the louder R9700, second half of each run
  3. fans within 2 points of the lowest: the smaller difference in power between the two R9700s
Nothing is stopped, repeated or added because of a result.  To stop after the current run: touch out/handoff-0205/stop"""
import copy, importlib.util, json, os, re, runpy, statistics as S, subprocess, sys, time
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O, SRC, HIP = R / 'out/handoff-0205', R / 'out/handoff-0203/configs/replay.json', R / 'out/handoff-0204/hip/strata'
def load(name):
    s = importlib.util.spec_from_file_location('m' + name.replace('-', '_'), here.with_name(name + '.py')); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m
r = load('0202-runner')
b, m, q = r.b, r.m, r.q
r.O = b.O = m.O = O
SPLITS = {'a': (14, 32), 'b': (15, 32), 'c': (15, 31), 'd': (15, 30)}          # layers on the 4070, first layer of the second R9700
PLAN = ('a1', 'b1', 'c1', 'd1', 'd2', 'c2', 'b2', 'a2')
SPEED = ('thinking, tok/s', 'tool calls, tok/s', 'Prompts, average of all, tok/s')
say = lambda k: '{} / {} / {}'.format(SPLITS[k][0], SPLITS[k][1] - SPLITS[k][0], 48 - SPLITS[k][1])
done = m.done

def front(a, k, v):
    """the front stage's own option: --front-arg K --front-arg V"""
    i = next(i for i in range(len(a) - 3) if a[i] == '--front-arg' and a[i + 1] == k and a[i + 2] == '--front-arg')
    a[i + 3] = v

def prepare():
    for x in (SRC, HIP, m.REC):
        if not x.is_file(): m.stop(f'missing: {x.name} ({x.parent.name})')
    if b'swap check (%s)' not in HIP.read_bytes(): m.stop("out/handoff-0204/hip/strata is not report 0204's engine")
    c = json.loads(SRC.read_text()); a = c['args']; options = b.load('0175-configs').options; o = options(a)
    want = {'--max-context': '262144', '--kv': 'int8', '--pipeline-windows': '2', '--front-layers': '14', '--spec': '5', '--mtp-max-t': '2', '--mmap-experts': '', 'front:--expert-cache': '7168'}
    bad = [f'{k}: {o.get(k)}, expected {v}' for k, v in want.items() if o.get(k) != v]
    e = c['env']
    if e.get('HSA_ENABLE_SDMA') != '0' or e.get('STRATA_MIXED_KEEP_GPU_AWAKE_EVERY_MS') != '1' or e.get('STRATA_MIXED_FRONT_OWN_STAGE') != '1' or e.get('STRATA_DECODE_TIMING') != '1': bad.append('env')
    if c.get('layer_split') != '32' or 'q2_0' not in c.get('model_name', ''): bad.append('layer_split or model')
    bad += [f'missing: {k}' for k in ('--front-exe', '--native', '--pack', '--ple-gguf') if not Path(o.get(k) or '/-').exists()]
    bad += [k for k in ('STRATA_MIXED_PINNED_RESTORE', 'STRATA_MIXED_SWAP_CHECK') if k in e]
    if bad: m.stop("report 0203's configuration is not the expected one: " + '; '.join(bad))
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name in PLAN:
        n = copy.deepcopy(c); f, s = SPLITS[name[0]]
        q.put(n['args'], '--front-layers', str(f)); front(n['args'], '--expert-cache', str(f * r.E)); n['layer_split'] = str(s)
        n['exe'] = str(HIP); n['env'].update(STRATA_PIPELINE_DEBUG='1', STRATA_PIPELINE_TRACE=str(O / f'traces/{name}.trace')); n['env'].pop('STRATA_SPLIT_TIMING', None)
        n['cwd'], n['log'] = str(O / 'run-state' / name), str(O / 'run-state' / name / 'engine.log')
        (O / f'configs/{name}.json').write_text(json.dumps(n, indent=2) + '\n')
        x = options(n['args'])
        print(f"{name}: {say(name[0])}: --front-layers {x['--front-layers']}, its expert slots {x['front:--expert-cache']}, layer_split {n['layer_split']}")
    print('env: ' + ' '.join(f'{k}={v}' for k, v in sorted(n['env'].items()) if '/' not in str(v)))
    for t in sorted(R.glob('out/handoff-015[23]/traces/c3*.trace'))[:4]:      # report 0152's c3: a fresh step 8.76 ms on the first R9700, one the 4070 had before 5.52
        v = steps(m.read(t), '')
        print(f"check on {t.parent.parent.name} {t.stem}: {v['steps in the trace']} steps; " + ', '.join(f"{k.replace(', ms per step', '')} {cell(x)}" for k, x in v.items() if k.endswith('per step') and x is not None))

def replay(name):
    import cache_drop
    a = json.loads((O / f'configs/{name}.json').read_text())['args']
    cache_drop.drop(sorted({str(Path(a[i + 1]).parent if k != '--pack' else a[i + 1]) for i, k in enumerate(a[:-1]) if k in ('--native', '--pack')}))
    (O / 'traces').mkdir(exist_ok=True); (O / f'traces/{name}.trace').unlink(missing_ok=True)      # the engine appends to it
    os.environ.update(HANDOFF='handoff-0205', RECORDING=str(m.REC), REPLAY_ARGS=f'--start 0 --limit {m.LIMIT} --as-live --length own --sampling recorded')
    sys.argv = [sys.argv[0], 'replay', name]
    runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')

def series():
    if any(not (O / f'configs/{n}.json').is_file() for n in PLAN): raise SystemExit('run `prepare` first')
    idle = O / 'system-idle.jsonl'
    if not idle.is_file():                               # the CPU's base draw, for J/tok
        p = subprocess.Popen([sys.executable, str(R / 'mixed_split/tools/system_probe.py'), 'sample', '--out', str(idle), '--root', str(os.getpid())])
        time.sleep(float(os.environ.get('IDLE_S', 62)))
        p.terminate(); p.wait()                          # not a GPU process
    for name in PLAN:
        if (O / 'stop').exists(): print('stop: found the file; nothing more is started', flush=True); return
        if done(name): print(f'{name}: done, skipped', flush=True); continue
        if m.folder(name).is_dir(): print(f'{name}: failed before; look at its results', flush=True); sys.exit(1)
        t = time.time()
        rc = subprocess.run([sys.executable, str(here), 'run', name], cwd=R).returncode
        ok = rc == 0 and done(name)
        print(f"{time.strftime('%H:%M')} {name}: exit {rc}, {'done' if ok else 'NOT DONE'}, {(time.time() - t) / 60:.1f} min", flush=True)
        if not ok: sys.exit(1)
        if not windows(m.read(O / f'traces/{name}.trace')): print(f'{name}: no step in its trace; a fault of the script, nothing more is started', flush=True); sys.exit(1)
    print('all done', flush=True)

# ---- tables

def windows(text):
    """the steps in a trace: {T: tokens, q: queued on the 4070, l / f: handed to the first R9700 / done, L1 / F1: the same on the second}; the events as in 0152-tokens.py"""
    out, live = [], {}
    for line in text.splitlines():
        if line.startswith('#'): live = {}; continue
        x = line.split()
        if len(x) != 5: continue
        t, ev, seq, x0, x1 = float(x[0]), x[1], int(x[2]), int(x[3]), int(x[4])
        if ev == 'Q0': live[seq] = {'T': x0, 'q': t}; out.append(live[seq])
        w = live.get(seq)
        if w is None: continue
        if ev == 'L0' and x1 % 10 == 1: w['l'] = t
        elif ev == 'F0' and x0 == 2: w['f'] = t
        elif ev in ('L1', 'F1'): w.setdefault(ev, t)
    return out

def steps(text, log):
    """ms per step.  How long the first R9700 computes: a step that the 4070 had long before it was handed on is finished there and not waited for; the median of that quarter
    (of each size) is the computing time.  What the other steps take longer is waiting.  The 4070's time: from the steps handed on at once, less that computing time.
    A size without both kinds of steps cannot be separated: it gets the times of the nearest size that can."""
    W = [w for w in windows(text) if 'l' in w and 'f' in w]
    fit = {}
    for T in {w['T'] for w in W}:
        z = sorted((w for w in W if w['T'] == T), key=lambda w: w['l'] - w['q'])
        if len(z) < 40: continue
        k = len(z) // 4
        head = lambda part: S.median(w['l'] - w['q'] for w in part)
        comp = S.median(w['f'] - w['l'] for w in z[-k:])
        nv = S.median(w['f'] - w['q'] for w in z[:k]) - comp
        if nv > .1 * comp and head(z[-k:]) >= nv and head(z[:k]) < nv / 3: fit[T] = (comp, nv)
    of = lambda w: fit[min(fit, key=lambda T: (abs(T - w['T']), T))]
    last = [w['F1'] - w['L1'] for w in W if 'L1' in w and 'F1' in w]
    pipe = re.findall(r'strata pipeline: (\d+) windows in (\d+) ms \(', log)
    n = sum(int(x[0]) for x in pipe)
    mean = lambda f: S.mean(f(w) for w in W) if fit else None
    return {'4070: computing, ms per step': mean(lambda w: of(w)[1]), 'first R9700: computing, ms per step': mean(lambda w: of(w)[0]),
            'first R9700: waiting for the 4070, ms per step': mean(lambda w: w['f'] - w['l'] - of(w)[0]), 'second R9700: computing, ms per step': S.mean(last) if last else None,
            'from step to step, ms per step': sum(int(x[1]) for x in pipe) / n if n else None, 'steps in the trace': len(W),
            'separated by their own size': f"{100 * sum(w['T'] in fit for w in W) / len(W):.0f}%" if W else '-'}

def values(name):
    import system_probe as sp
    v, _ = m.values(name)
    t = r.log_of(O, name)
    rules = {**r.placement(t, *SPLITS[name[0]]), **r.during(t)}
    v['all experts and the KV cache in VRAM'] = 'yes' if all(ok for k, (ok, _) in rules.items() if k.startswith(('experts', 'KV', 'running'))) else 'NO: ' + '; '.join(s for k, (ok, s) in rules.items() if not ok and k.startswith(('experts', 'KV', 'running')))
    v['VRAM free after loading, MiB (4070 / first / second)'] = rules['room: no LOW line'][1].replace(' MiB free after loading', '') + ('' if rules['room: no LOW line'][0] else ' LOW')
    v['an expert lent while a prompt is read'] = 'no' if rules[r.LENT][0] else f'yes: {rules[r.LENT][1]}'
    v.update(steps(m.read(O / f'traces/{name}.trace'), t))
    f, card = next(iter(m.folder(name).glob('system-*.jsonl')), None), {}
    if f:
        rows, test = sp.load(f)[1], sp.test_of(f)
        sel = [x for x in rows if test and test['t0'] <= x['t'] <= test['t1'] and not any(a <= x['t'] <= b for a, b in test['skip'])]
        late = [x for x in sel if x['t'] >= (test['t0'] + test['t1']) / 2]
        names = sorted({g['name'] for x in sel for g in x['gpu'] if (g.get('vram_mib') or 0) >= sp.IN_USE_MIB}, key=lambda n: (n.startswith('amd'), n.split(':')[-3:]))
        for g, label in zip(names, ('4070', 'first R9700', 'second R9700')):
            of = lambda z, k, f=sp.avg, only=lambda y: True: f([y.get(k) for x in z for y in x['gpu'] if y['name'] == g and only(y)] or [None])
            card[label] = {'W': of(sel, 'w'), 'busy %': of(sel, 'busy'), 'MHz while busy': of(sel, 'sclk_mhz', S.median if all(y.get('sclk_mhz') is not None for x in sel for y in x['gpu'] if y['name'] == g) else sp.avg, lambda y: (y.get('busy') or 0) >= 50),
                           'fan %, second half': of(late, 'fan_pct'), 'fan % peak': of(sel, 'fan_pct', sp.peak), 'RPM, second half': of(late, 'fan_rpm'),
                           'hottest spot C, second half': of(late, 'junction') if label != '4070' else of(late, 'temp'), 'peak C': of(sel, 'junction', sp.peak) if label != '4070' else of(sel, 'temp', sp.peak)}
    return v, card

cell = lambda x: '-' if x is None else x if isinstance(x, str) else f'{x:,}' if isinstance(x, int) else f'{x:,.{0 if abs(x) >= 500 else 1 if abs(x) >= 20 else 2}f}'

def choose(V, C):
    """(the table's rows, the choice, why) from {run: values}, {run: cards}; needs all eight runs"""
    mean = lambda k, f: S.mean(f(k + i) for i in '12')
    speed = {k: {s: 100 * mean(k, lambda n: V[n][s]) / mean('a', lambda n: V[n][s]) - 100 for s in SPEED} for k in SPLITS}
    fan = {k: max(mean(k, lambda n: C[n][c]['fan %, second half']) for c in ('first R9700', 'second R9700')) for k in SPLITS}
    gap = {k: mean(k, lambda n: C[n]['first R9700']['W']) - mean(k, lambda n: C[n]['second R9700']['W']) for k in SPLITS}
    fast = [k for k in SPLITS if min(speed[k].values()) >= -3]
    low = min(fan[k] for k in fast)
    near = [k for k in fast if fan[k] <= low + 2]
    best = min(near, key=lambda k: abs(gap[k]))
    rows = [(k, speed[k], fan[k], gap[k], 'too slow' if k not in fast else 'louder' if k not in near else '**chosen**' if k == best else 'less even') for k in SPLITS]
    return rows, best, f"{'the only one as quiet' if len(near) == 1 else 'fans within 2 points: ' + ', '.join(near) + '; the smallest difference in power decides'}"

def tables():
    names = sorted((n for n in PLAN if done(n)))
    if not names: raise SystemExit('no run is done')
    V, C = {}, {}
    for n in names: V[n], C[n] = values(n)
    if len(names) == len(PLAN) and all(len(C[n]) == 3 for n in names):
        rows, best, why = choose(V, C)
        print(f'## The choice by the rule: {best}, {say(best)}\n\n{why}.\n\n| | Layers 4070 / first / second R9700 | Thinking | Tool calls | Prompts | Fan of the louder R9700 | First minus second R9700 | |\n|---|---|---:|---:|---:|---:|---:|---|')
        for k, sp_, f, g, w in rows: print(f'| {k} | {say(k)} | ' + ' | '.join(f'{sp_[s]:+.1f}%' for s in SPEED) + f' | {f:.1f}% | {g:+.0f} W | {w} |')
        print('\nSpeed against a, means of two runs. Within about 3%: undecided.')
    else: print('not all runs are done, or a card is missing in the samples: no choice')
    head = '| | ' + ' | '.join(f'{n} ({say(n[0])})' for n in names) + ' |\n|---|' + '---:|' * len(names)
    step = [k for k in V[names[0]] if k.endswith('per step') or k in ('steps in the trace', 'separated by their own size')]
    print('\n## Time per step on each card\n\n' + head)
    for k in step: print(f'| {k} | ' + ' | '.join(cell(V[n].get(k)) for n in names) + ' |')
    for label in ('4070', 'first R9700', 'second R9700'):
        print(f'\n## {label}\n\n' + head)
        for k in dict.fromkeys(k for n in names for k in C[n].get(label, {})): print(f'| {k} | ' + ' | '.join(cell(C[n].get(label, {}).get(k)) for n in names) + ' |')
    print('\n## The runs\n\n' + head)
    for k in dict.fromkeys(k for n in names for k in V[n]):
        if k not in step and k != 'expert hits in decode, %': print(f'| {k} | ' + ' | '.join(cell(V[n].get(k)) for n in names) + ' |')
    import system_probe as sp
    idle = O / 'system-idle.jsonl'
    if idle.is_file() and sp.idle_cpu_w(idle): print('\n' + sp.jtok_note(sp.idle_cpu_w(idle)))

if __name__ == '__main__':
    venv = R / '.venv/bin/python'                        # as in 0199-runner.py: the server and the replay inherit this Python
    if sys.argv[1:2] in (['series'], ['run']) and sys.prefix == sys.base_prefix and venv.is_file(): os.execv(str(venv), [str(venv), str(here), *sys.argv[1:]])
    a = sys.argv[1:]
    if a == ['prepare']: prepare()
    elif a == ['series']: series()
    elif len(a) == 2 and a[0] == 'run' and a[1] in PLAN: replay(a[1])
    elif a == ['tables']: tables()
    else: raise SystemExit(__doc__)
