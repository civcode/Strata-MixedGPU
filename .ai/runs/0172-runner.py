#!/usr/bin/env python3
"""Report 0172: report 0164's runner with replay_clients.py (three recordings at the same time) in place of the single replay; the same
service, memory watchdog, system probe and after-run check, plus the pause probe.  Results: OUT/replay-NAME/results/NAME/clients/.

    0172-runner.py NAME      (HANDOFF from drive.sh; a name that ends in -long: the whole recordings, 40 minutes)"""
import os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
root = here.parents[2]
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set
REC = Path(os.environ.get('RECORDINGS', '~/workspace/strata-local-archive/recordings')).expanduser()
#           .ai/DATA.md                              from request (10-minute run)
CLIENTS = [('a', 'session-20261222T121205Z.jsonl', 45), ('b', 'session-20261222T125524Z.jsonl', 110), ('c', 'session-20261222T132715Z.jsonl', 70)]
name = sys.argv[1]
long = name.endswith('-long')
args = [x for n, f, m in CLIENTS for x in ('--client', f'{n}={REC / f}:{0 if long else m}')] + ['--minutes', '40' if long else '10']
bench_set.replay = lambda name, cfg, _, res, sdma_on=False: bench_set.served(
    name, cfg, res, sdma_on, [bench_set.python(), str(root / 'mixed_split/tools/replay_clients.py'), 'run', str(res / 'clients'), '--url', '{url}', *args])
run = bench_set.main
def main():
    sys.argv[1:1] = ['--probe']
    return run()
bench_set.main = main
os.environ.setdefault('RECORDING', 'three')
os.environ.setdefault('REPLAY_ARGS', '')
sys.argv = [sys.argv[0], 'replay', name]
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
