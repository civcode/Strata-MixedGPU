#!/usr/bin/env python3
"""Report 0186: a first, short run of the agent task pi-documents (reading and writing, no programming): 10 minutes of pi on 1+2, on the
same configuration and engines as report 0183's live sessions (report 0180's 12-live), recorded into out/handoff-0186/recordings/documents/.

    0186-runner.py documents"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O = R / 'out/handoff-0186'
if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) == 2 else ''
    if name != 'documents':
        raise SystemExit(__doc__)
    c = json.loads((R / 'out/handoff-0180/configs/12-live.json').read_text())
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and Path(c['exe']).is_file()
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    cfg = O / 'configs' / f'{name}.json'
    cfg.write_text(json.dumps(c, indent=2) + '\n')
    rec = O / 'recordings' / name
    if list(rec.glob('session-*.jsonl')):
        raise SystemExit(f'{name} is recorded already')
    os.environ.update(HANDOFF='handoff-0186', PI_TASK='pi-documents', CONFIG=str(cfg), PI_MINUTES='10', PI_RECORD=str(rec))
    runpy.run_path(str(here.with_name('0183-runner.py')), run_name='hooks')['live_hooks']()
    sys.argv = [sys.argv[0], 'pi', name]
    runpy.run_path(str(here.with_name('0156-runner.py')), run_name='__main__')
