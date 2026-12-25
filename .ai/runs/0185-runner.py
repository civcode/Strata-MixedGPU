#!/usr/bin/env python3
"""Report 0185: report 0183's live sessions replayed as pi asked for them: its own answer limit and its own sampling (--length own --sampling recorded),
with --as-live, on the same configuration and engines (report 0180's 12-live).

    0185-runner.py real-1|real-2|real-3"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O = R / 'out/handoff-0185'
if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) == 2 else ''
    if name not in ('real-1', 'real-2', 'real-3'):
        raise SystemExit(__doc__)
    c = json.loads((R / 'out/handoff-0180/configs/12-live.json').read_text())
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and Path(c['exe']).is_file()
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    (rec,) = (R / f'out/handoff-0183/recordings/live-{name[-1]}').glob('session-*.jsonl')
    os.environ.update(HANDOFF='handoff-0185', RECORDING=str(rec), REPLAY_ARGS='--as-live --length own --sampling recorded')
    os.environ.pop('PLAIN', None)
    sys.argv = [sys.argv[0], 'replay', name]
    runpy.run_path(str(here.with_name('0164-runner.py')), run_name='__main__')
