#!/usr/bin/env python3
"""Report 0168: report 0164's runner.  Adds two things: SDMA on for the three runs the Human User asked for (bench_set's
--sdma-on with his words), and a record of the setting each engine process really has -> OUT/sdma.json.

    0168-runner.py replay NAME      (HANDOFF, RECORDING, REPLAY_ARGS from drive.sh)"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
root = here.parents[2]
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set, system_probe
SDMA_ON = ('sdma', 'sdma-ov', 'r1-16-sdma')              # handoff 0168 only (.ai/PROJECT.md, the first rule's exception)
WORDS = 'we should try turning it on.'
mode, name = sys.argv[1:3]

def seen():
    r = []
    for d in Path('/proc').iterdir():
        try:
            if not d.name.isdigit() or d.stat().st_uid != os.getuid():
                continue
            args = system_probe.read_cmdline(d.name)
            if args and Path(args[0]).name.startswith('strata'):
                env = dict(x.split('=', 1) for x in (d / 'environ').read_bytes().decode(errors='replace').split('\0') if '=' in x)
                r.append({'pid': int(d.name), 'front': '--front-stage' in args, 'HSA_ENABLE_SDMA': env.get('HSA_ENABLE_SDMA')})
        except (OSError, IndexError):
            continue
    return r

load, run = bench_set.ready, bench_set.main
def ready(*a, **k):
    ok = load(*a, **k)
    if ok:
        (root / 'out' / os.environ['HANDOFF'] / f'{mode}-{name}' / 'sdma.json').write_text(json.dumps(seen(), indent=1) + '\n')
    return ok
def main():
    if name in SDMA_ON:
        sys.argv[1:1] = ['--sdma-on', name, '--override', WORDS]
    return run()
bench_set.ready, bench_set.main = ready, main
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
