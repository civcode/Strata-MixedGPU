#!/usr/bin/env python3
"""Report 0173: report 0171's runner; a check reads the lists seeds.json gives it.

    0173-runner.py replay|quick|check NAME      (HANDOFF, RECORDING, REPLAY_ARGS, QUICK_ARGS from drive.sh)"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
root = here.parents[2]
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set
mode, name = sys.argv[1:3]
if mode == 'check':
    seed = json.loads((root / 'out' / os.environ['HANDOFF'] / 'seeds.json').read_text())[name]
    sys.argv[1] = 'replay'
    bench_set.replay = lambda name, cfg, args, res, sdma_on=False: bench_set.served(
        name, cfg, res, sdma_on, [bench_set.python(), str(here.with_name('0171-check.py')), '--url', '{url}', '--out', str(res), '--seed', str(seed)])
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
