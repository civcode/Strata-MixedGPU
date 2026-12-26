#!/usr/bin/env python3
"""Report 0188: the benchmarks for publication on five setups.  Each run is one process with its own checks (reports 0157 and 0164's runner).

    0188-runner.py plan              prints the runs in their order
    0188-runner.py record            one live session of 10 minutes of the new documents task on 1+2, for the replays (before round 1)
    0188-runner.py quick             the quick benchmark of every setup, prompts up to 256K, thinking off (about 75 minutes)
    0188-runner.py round 1|2|3       an idle minute, then the four tasks on the five setups (about 5.5 hours)
    0188-runner.py run MODE NAME     one run (used by the two above)

A series goes on where it stopped: runs that are done are skipped.  It stops at the first run that fails or whose after-run check is not normal.
--skip-failed leaves such a run out and goes on; only where its after-run check was normal.  To stop after the current run: touch out/handoff-0188/stop"""
import json, os, runpy, subprocess, sys, time
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O = R / 'out/handoff-0188'
SETUPS = ('nv', 'r9700', '11-16', '11-32', '12')
# another order in every round, so that no setup always runs first or beside the same neighbour
ORDER = {1: SETUPS, 2: SETUPS[::-1], 3: ('11-16', '12', 'nv', '11-32', 'r9700')}
TASKS = ('cpp', 'documents', 'python', 'web')

def recording(task, n):
    """C++ has three recorded sessions: round n replays session n.  The other tasks have one."""
    d = {'cpp': f'handoff-0183/recordings/live-{n}', 'documents': 'handoff-0188/recordings/documents'}.get(task, f'handoff-0187/recordings/{task}')
    f = list((R / 'out' / d).glob('session-*.jsonl'))
    if len(f) != 1:
        raise SystemExit(f'{d}: {len(f)} recordings, expected one')
    return f[0]

def runs(what, n=None):
    return [('quick', s) for s in SETUPS] if what == 'quick' else [('replay', f'round{n}-{t}-{s}') for t in TASKS for s in ORDER[n]]

def state(mode, name):
    """done, failed, or None (not started)"""
    d = O / f'{mode}-{name}'
    if not d.is_dir():
        return None
    s = (d / 'summary.md').read_text() if (d / 'summary.md').is_file() else ''
    return 'done' if f'| {name} | 0 |' in s and '| normal |' in s and (d / 'finished').is_file() else 'failed'

def one(mode, name):
    os.environ.update(HANDOFF='handoff-0188', QUICK_ARGS='--long 64k,128k,192k,256k')          # 256k: the longest prompt that fits; no --think
    os.environ.pop('PLAIN', None)
    if mode == 'replay':
        rnd, task, setup = name.split('-', 2)
        os.environ.update(RECORDING=str(recording(task, int(rnd[-1]))), REPLAY_ARGS='--as-live --length own --sampling recorded')
        c = json.loads((O / f'configs/{setup}.json').read_text())
        assert c['env']['HSA_ENABLE_SDMA'] == '0' and Path(c['exe']).is_file()
        (O / f'configs/{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    sys.argv = [sys.argv[0], mode, name]
    runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')

def record():
    """pi's live session, as report 0187 recorded Python and web, on setup's 1+2 of this handoff"""
    rec = O / 'recordings/documents'
    if list(rec.glob('session-*.jsonl')):
        raise SystemExit('documents is recorded already')
    c = json.loads((O / 'configs/12.json').read_text())
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['layer_split'] == '32' and Path(c['exe']).is_file()
    c['cwd'], c['log'] = str(O / 'run-state/documents'), str(O / 'run-state/documents/engine.log')
    cfg = O / 'configs/documents.json'
    cfg.write_text(json.dumps(c, indent=2) + '\n')
    os.environ.update(HANDOFF='handoff-0188', PI_TASK='pi-documents', CONFIG=str(cfg), PI_MINUTES='10', PI_RECORD=str(rec))
    runpy.run_path(str(here.with_name('0183-runner.py')), run_name='hooks')['live_hooks']()
    sys.argv = [sys.argv[0], 'pi', 'documents']
    runpy.run_path(str(here.with_name('0156-runner.py')), run_name='__main__')

def idle(n):
    """an idle minute, no model loaded: the CPU's base draw and the room's sound level for this round"""
    out = O / f'system-idle-{n}.jsonl'
    if out.is_file():
        return
    p = subprocess.Popen([sys.executable, str(R / 'mixed_split/tools/system_probe.py'), 'sample', '--out', str(out), '--root', str(os.getpid())])
    time.sleep(62)
    p.terminate(); p.wait()                              # not a GPU process

def series(what, n, skip):
    todo = runs(what, n)
    if n:
        for t in TASKS: recording(t, n)                  # all there before the first run
        idle(n)
    for mode, name in todo:
        if (O / 'stop').exists():
            print('stop: found the file; nothing more is started', flush=True); return 0
        s = state(mode, name)
        if s == 'done' or s == 'failed' and skip:
            print(f'{name}: {s}, skipped', flush=True); continue
        if s == 'failed':
            print(f'{name}: failed before; look at its summary.md', flush=True); return 1
        t = time.time()
        rc = subprocess.run([sys.executable, str(here), 'run', mode, name], cwd=R).returncode
        print(f"{time.strftime('%H:%M')} {name}: exit {rc}, {state(mode, name)}, {(time.time() - t) / 60:.1f} min", flush=True)
        if rc or state(mode, name) != 'done':
            return 1
    print('all done', flush=True)
    return 0

if __name__ == '__main__':
    skip = '--skip-failed' in sys.argv
    a = [x for x in sys.argv[1:] if x != '--skip-failed']
    if a == ['plan']:
        print('\n'.join(f'{m} {n}' for m, n in runs('quick') + [r for k in ORDER for r in runs('round', k)]))
    elif a == ['record']:
        record()
    elif a == ['quick']:
        sys.exit(series('quick', None, skip))
    elif len(a) == 2 and a[0] == 'round' and a[1] in '123':
        sys.exit(series('round', int(a[1]), skip))
    elif len(a) == 3 and a[0] == 'run':
        one(*a[1:])
    else:
        raise SystemExit(__doc__)
