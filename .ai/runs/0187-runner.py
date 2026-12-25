#!/usr/bin/env python3
"""Report 0187: the agent tasks pi-python and pi-web, 10 minutes of pi each, on 1+2 with c3df14-32, the default configuration (the Human
User, 2026-12-25): the very config of report 0174's night run, on the engines of the live sessions (report 0176's).  Recorded into out/handoff-0187/recordings/NAME/.

    0187-runner.py python|web
    0187-runner.py check          only checks the configuration and prints it"""
import json, os, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O = R / 'out/handoff-0187'

def c3df():
    """c3df14-32, refused unless it is that: the 4070 a pipeline stage of its own (C3) with the drafter on it (DF) and 14 layers, the second R9700 from layer 32."""
    c = json.loads((R / 'out/handoff-0174/configs/b-late-12.json').read_text())
    a, e = c['args'], c['env']
    c['exe'] = str(R / 'out/handoff-0176/clone/engine/strata')
    a[a.index('--front-exe') + 1] = str(R / 'out/handoff-0176/clone/engine-front/strata')
    e.pop('STRATA_MIXED_CKPT_AHEAD', None)               # on by default in these engines
    value = lambda k: a[a.index(k) + 1]
    want = {'HSA_ENABLE_SDMA': '0', 'STRATA_MIXED_FRONT_DRAFTER': '1', 'STRATA_MIXED_C3': '1', 'STRATA_MIXED_CHAIN_GATE': '1', 'STRATA_MIXED_FRONT_PRIO': '1'}
    wrong = [f'{k}={e.get(k)}' for k, v in want.items() if e.get(k) != v]
    wrong += [f'{k} {value(k)}' for k, v in (('--front-layers', '14'), ('--pipeline-windows', '2')) if value(k) != v]
    if c['drafting'] != 'mtp': wrong.append(f"drafting {c['drafting']}")
    if str(c.get('layer_split')) != '32': wrong.append(f"layer_split {c.get('layer_split')}")
    if '--kv-resident' in a and value('--kv-resident') != '0': wrong.append(f"--kv-resident {value('--kv-resident')}")
    if not Path(c['exe']).is_file() or not Path(value('--front-exe')).is_file(): wrong.append('an engine is missing')
    if wrong:
        raise SystemExit('not c3df14-32: ' + ', '.join(wrong))
    print(f"c3df14-32: 14 layers and the drafter on the 4070, gpu {c.get('gpu')}, layer_split {c.get('layer_split')}, --pipeline-windows 2, " + ' '.join(f'{k}={v}' for k, v in want.items()), flush=True)
    return c

if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) == 2 else ''
    if name not in ('python', 'web', 'check'):
        raise SystemExit(__doc__)
    c = c3df()
    if name == 'check':
        raise SystemExit(0)
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    cfg = O / 'configs' / f'{name}.json'
    cfg.write_text(json.dumps(c, indent=2) + '\n')
    rec = O / 'recordings' / name
    if list(rec.glob('session-*.jsonl')):
        raise SystemExit(f'{name} is recorded already')
    os.environ.update(HANDOFF='handoff-0187', PI_TASK=f'pi-{name}', CONFIG=str(cfg), PI_MINUTES='10', PI_RECORD=str(rec))
    runpy.run_path(str(here.with_name('0183-runner.py')), run_name='hooks')['live_hooks']()
    sys.argv = [sys.argv[0], 'pi', name]
    runpy.run_path(str(here.with_name('0156-runner.py')), run_name='__main__')
