#!/usr/bin/env python3
"""Report 0174: report 0164's runner; the recording and its slice come from runs.json, so plan.txt is all a driver needs.

    0174-runner.py replay|quick NAME"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
mode, name = sys.argv[1:3]
os.environ['HANDOFF'] = 'handoff-0174'
os.environ['QUICK_ARGS'] = f"--long 64k,128k{',192k,256k' if name.startswith('q12') else ''} --think"      # 256k: the largest prompt that fits
if mode == 'replay':
    run = json.loads((here.parents[2] / 'out/handoff-0174/runs.json').read_text())[name]
    rec = Path(os.environ.get('RECORDINGS', '~/workspace/strata-local-archive/recordings')).expanduser() / run['file']
    if not rec.is_file():
        raise SystemExit(f'no recording {rec.name}')
    os.environ['RECORDING'], os.environ['REPLAY_ARGS'] = str(rec), run['args']
runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
