#!/usr/bin/env python3
"""Report 0164: report 0157's runner, plus one memory snapshot of every engine process when the server is ready (all
loaded, before the first request): /proc/PID/smaps_rollup, the mappings of 1 GiB or more, MemAvailable -> OUT/memory.json.

    0164-runner.py replay NAME      (HANDOFF, RECORDING, REPLAY_ARGS from drive.sh)"""
import json, os, runpy, sys, time
from pathlib import Path
here = Path(__file__).resolve()
root = here.parents[2]
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set, system_probe

def kib(text):
    return {k: int(v.split()[0]) for k, _, v in (l.partition(':') for l in text.splitlines()) if v.strip().endswith('kB')}

def snapshot():
    out = {'t': time.time(), 'meminfo_kib': {k: v for k, v in kib(Path('/proc/meminfo').read_text()).items()
                                            if k in ('MemTotal', 'MemFree', 'MemAvailable', 'Cached', 'Shmem', 'SwapFree', 'Mlocked')}, 'procs': []}
    for d in Path('/proc').iterdir():
        if not d.name.isdigit():
            continue
        try:
            if d.stat().st_uid != os.getuid():
                continue
            args = system_probe.read_cmdline(d.name)
            if not args or not Path(args[0]).name.startswith('strata'):
                continue
            big, head = [], None
            for l in (d / 'smaps').read_text().splitlines():
                f = l.split()
                if not f[0].endswith(':'):
                    head = {'map': ' '.join(f[5:]) or 'anonymous', 'perms': f[1]}
                elif f[0] in ('Size:', 'Rss:', 'Pss:', 'Locked:'):
                    head[f[0][:-1]] = int(f[1])
                    if f[0] == 'Size:' and int(f[1]) >= 1 << 20:
                        big.append(head)
            out['procs'].append({'pid': int(d.name), 'role': 'front' if '--front-stage' in args else Path(args[0]).name,
                                 'exe': args[0], 'rollup_kib': kib((d / 'smaps_rollup').read_text()), 'big': big})
        except (OSError, IndexError):
            continue
    return out

load = bench_set.ready
def ready(*a, **k):
    ok = load(*a, **k)
    if ok:
        dst = root / 'out' / os.environ['HANDOFF'] / '-'.join(sys.argv_run) / 'memory.json'
        try:
            dst.write_text(json.dumps(snapshot(), indent=1) + '\n')
        except Exception as e:      # a record, not a reason to stop the run
            dst.write_text(json.dumps({'error': repr(e)}) + '\n')
    return ok
sys.argv_run = sys.argv[1:3]
bench_set.ready = ready
runpy.run_path(str(here.with_name('0157-runner.py')), run_name='__main__')
