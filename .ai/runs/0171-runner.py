#!/usr/bin/env python3
"""Report 0171: report 0164's runner, with one more mode: `check NAME` runs 0171-check.py against the server instead of a replay (same
service, watchdog, probes and after-run check; results in OUT/replay-NAME/).

    0171-runner.py replay|quick|check NAME      (HANDOFF, RECORDING, REPLAY_ARGS, QUICK_ARGS from drive.sh)"""
import runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
sys.path.insert(0, str(here.parents[2] / 'mixed_split/tools'))
import bench_set
if sys.argv[1] == 'check':
    sys.argv[1] = 'replay'
    bench_set.replay = lambda name, cfg, args, res, sdma_on=False: bench_set.served(
        name, cfg, res, sdma_on, [bench_set.python(), str(here.with_name('0171-check.py')), '--url', '{url}', '--out', str(res)])
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
