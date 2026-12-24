#!/usr/bin/env python3
"""Report 0179: `replay NAME`: the agent-session slice with report 0164's runner; `picture NAME`: 0179-picture.py against the server.

    0179-runner.py replay|picture NAME"""
import os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
root = here.parents[2]
mode, name = sys.argv[1:3]
os.environ['HANDOFF'] = 'handoff-0179'
if mode == 'picture':
    sys.path.insert(0, str(root / 'mixed_split/tools'))
    import bench_set
    sys.argv[1] = 'replay'
    os.environ.setdefault('RECORDING', '-')
    os.environ.setdefault('REPLAY_ARGS', '')
    bench_set.replay = lambda name, cfg, args, res, sdma_on=False: bench_set.served(
        name, cfg, res, sdma_on, [bench_set.python(), str(here.with_name('0179-picture.py')), '--url', '{url}', '--out', str(res)])
elif mode == 'replay':
    rec = Path(os.environ.get('RECORDINGS', '~/workspace/strata-local-archive/recordings')).expanduser() / 'session-20261222T125524Z.jsonl'
    if not rec.is_file():
        raise SystemExit(f'no recording {rec.name}')
    os.environ['RECORDING'], os.environ['REPLAY_ARGS'] = str(rec), '--start 110 --limit 73'
else:
    raise SystemExit('expected replay|picture NAME')
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
