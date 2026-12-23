#!/usr/bin/env python3
"""Report 0170: report 0164's runner with bench_set's pause probe on (--probe), and, when the server is ready, each AMD card's
driver-managed host memory (GTT) and the two paged-memory settings each engine process really has -> OUT/gtt.json.

    0170-runner.py replay|quick NAME      (HANDOFF, RECORDING, REPLAY_ARGS, QUICK_ARGS from drive.sh)"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
root = here.parents[2]
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set, system_probe
mode, name = sys.argv[1:3]
KEYS = ('HSA_ENABLE_SDMA', 'HSA_USERPTR_FOR_PAGED_MEM', 'HSA_SVM_FOR_PAGED_MEM')

def cards(sys_drm=Path('/sys/class/drm')):
    r = {}
    for d in sorted(sys_drm.glob('card[0-9]*/device')):
        try:
            r[d.resolve().name] = {k: int((d / f'mem_info_gtt_{k}').read_text()) >> 20 for k in ('used', 'total')}
        except (OSError, ValueError):
            continue                                     # not an AMD card
    return r

def procs():
    r = []
    for d in Path('/proc').iterdir():
        try:
            if not d.name.isdigit() or d.stat().st_uid != os.getuid():
                continue
            args = system_probe.read_cmdline(d.name)
            if args and Path(args[0]).name.startswith('strata'):
                env = dict(x.split('=', 1) for x in (d / 'environ').read_bytes().decode(errors='replace').split('\0') if '=' in x)
                r.append({'pid': int(d.name), 'front': '--front-stage' in args, **{k: env.get(k) for k in KEYS}})
        except (OSError, IndexError):
            continue
    return r

before = cards()
load, run = bench_set.ready, bench_set.main
def ready(*a, **k):
    ok = load(*a, **k)
    if ok:
        (root / 'out' / os.environ['HANDOFF'] / f'{mode}-{name}' / 'gtt.json').write_text(
            json.dumps({'gtt_mib_before': before, 'gtt_mib_ready': cards(), 'procs': procs()}, indent=1) + '\n')
    return ok
def main():
    sys.argv[1:1] = ['--probe']
    return run()
bench_set.ready, bench_set.main = ready, main
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
