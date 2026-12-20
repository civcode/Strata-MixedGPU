#!/usr/bin/env python3
"""Handoff 0133: sequential, checked bench_set jobs in a transient user service."""
import json, os, signal, subprocess, sys, threading, time
from pathlib import Path
root = Path(__file__).resolve().parents[2]
out = root / 'out/handoff-0133'
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set, phase_probe

# Agents may start GPU monitors: never force-kill their process groups.
def stop_group(p, name):
    for sig, grace in ((signal.SIGINT, 60), (signal.SIGTERM, 30)):
        try: os.killpg(p.pid, sig)
        except ProcessLookupError:
            p.poll(); return
        end = time.monotonic() + grace
        while time.monotonic() < end:
            p.poll()
            try: os.killpg(p.pid, 0)
            except ProcessLookupError: return
            time.sleep(.5)
    raise bench_set.Interrupted(f'{name}: process group survived cooperative stop; start nothing')
bench_set.stop_group = stop_group

def guard():
    consecutive = 0
    while True:
        time.sleep(1)
        try:
            line = next(s for s in Path('/proc/pressure/memory').read_text().splitlines() if s.startswith('full '))
            value = float(next(x.split('=')[1] for x in line.split() if x.startswith('avg10=')))
        except (OSError, StopIteration, ValueError): continue
        consecutive = consecutive + 1 if value >= 30 else 0
        if consecutive >= 3:
            (out/'pressure-stop.txt').write_text(f'PSI full avg10 {value:.2f}%; sent SIGINT\n')
            os.kill(os.getpid(), signal.SIGINT); return

original_ready = bench_set.ready
ready_values = []
def ready(*args, **kwargs):
    try: ok = original_ready(*args, **kwargs)
    except KeyboardInterrupt: raise bench_set.Interrupted('interrupted during startup')
    if ok:
        kb = int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
        ready_values.append(kb)
        print(f'MemAvailable at ready: {kb} KiB', flush=True)
    return ok
bench_set.ready = ready
original_quick = bench_set.quick_served
preflight = False
def quick(name, cfg, args, res, sdma, checkout):
    if preflight:
        return bench_set.served(name, cfg, res, sdma, lambda url, env: 0, checkout)
    return original_quick(name, cfg, args, res, sdma, checkout)
bench_set.quick_served = quick

def runset(label, names, tool, extra):
    specs = [f'{name}={root}:{out}/configs/{base}.json' for name, base in names]
    sys.argv = ['bench_set.py', '--out', str(out/label), '--serve-from-checkout', '--tool', tool,
                '--no-thp', ','.join(n for n, _ in names), *extra, *specs]
    rc = bench_set.main()
    summary = (out/label/'summary.md').read_text() if (out/label/'summary.md').exists() else ''
    print(f'{label} exit={rc}\n{summary}', flush=True)
    return rc, summary

def successful(summary):
    return all('| 0 |' in line and '| normal |' in line for line in summary.splitlines() if line.startswith('| ') and not line.startswith('| Run') and not line.startswith('|---'))

threading.Thread(target=guard, daemon=True).start()
rc, summary = runset('lookup-check', [('maxperf-lt12','maxperf-lt12')], 'quick', ['--bench','--runs 1'])
if rc: sys.exit(rc)
logs = list((out/'lookup-check').rglob('*.log'))
nonfinite = any('non-finite' in p.read_text(errors='replace').lower() for p in logs)
include12 = successful(summary) and not nonfinite
print(f'lookup-12 eligible: {include12}; nonfinite={nonfinite}', flush=True)
preflight = True
for name in ('nv-fair','1+1-16GB-fair'):
    before = len(ready_values)
    rc, summary = runset('preflight-'+name, [(name,name)], 'quick', [])
    if rc or not successful(summary) or len(ready_values) == before: sys.exit(rc or 2)
    (out/('ready-'+name+'.json')).write_text(json.dumps({'MemAvailable_KiB':ready_values[-1]})+'\n')
    if ready_values[-1] < 4*1024*1024:
        print(f'{name}: below 4 GiB; stop before night', flush=True); sys.exit(3)
preflight = False
rc, summary = runset('quick', [(n,n) for n in ('nv-fair','1+1-16GB-fair','maxperf-lt0')], 'quick', ['--bench','--runs 3 --long 64k,128k','--sysprobe'])
if rc: sys.exit(rc)
names = ['nv-fair','1+1-16GB-fair','maxperf-lt0','maxperf-lt8'] + (['maxperf-lt12'] if include12 else [])
piargs = ['--sysprobe','--pi-prompt',str(root/'.ai/runs/pi-sysgpu/prompt.md'),'--pi-template',str(root/'.ai/runs/pi-sysgpu/project'),'--pi-minutes','15','--pi-args','--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session']
# First round checked before the remaining rounds.
for roundset, rounds in [('pi-first',range(1,2)),('pi-rest',range(2,4))]:
    pairs = [(f'{n}-{r}',n) for r in rounds for n in names]
    rc, summary = runset(roundset,pairs,'pi',piargs)
    if rc: sys.exit(rc)
    if roundset == 'pi-first':
        counts = {}
        for n in names:
            p = out/roundset/'results'/f'{n}-1'/'phases.jsonl'
            polls, _ = phase_probe.load(p) if p.exists() else ([],None)
            counts[n] = sum(phase_probe.phase_name(x.get('phase')) is not None for x in polls)
        (out/'first-round-check.json').write_text(json.dumps(counts,indent=2)+'\n')
        if not all(counts.values()): print('missing writing phase',counts,flush=True); sys.exit(4)
(out/'completed').write_text('completed\n')
