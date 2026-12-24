#!/usr/bin/env python3
"""Report 0175: `replay NAME`: the agent-session slice with report 0164's runner; `clients NAME`: three recorded agents at once for 10 minutes with
report 0172's runner.

    0175-runner.py replay|clients NAME"""
import os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
mode, name = sys.argv[1:3]
os.environ.setdefault('HANDOFF', 'handoff-0175')      # report 0176 sets its own
if mode == 'clients':
    sys.argv = [sys.argv[0], name]
    runpy.run_path(str(here.with_name('0172-runner.py')), run_name='__main__')
elif mode == 'replay':
    rec = Path(os.environ.get('RECORDINGS', '~/workspace/strata-local-archive/recordings')).expanduser() / 'session-20261222T125524Z.jsonl'
    if not rec.is_file():
        raise SystemExit(f'no recording {rec.name}')
    os.environ['RECORDING'], os.environ['REPLAY_ARGS'] = str(rec), ('--start 110 --limit 73 ' + os.environ.get('REPLAY_EXTRA', '')).strip()
    runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
else:
    raise SystemExit('expected replay|clients NAME')
