#!/usr/bin/env python3
"""Report 0180: does the corrected replay (replay_session.py --as-live) reproduce the live session?  Report 0174's nv (the 4070 alone, as the
recording) and report 0176's s12-kv0 (1+2 as setup writes it), on report 0176's engines.  Writes configs/ and plan.txt."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0180'
E = R / 'out/handoff-0176/clone'
PLAN = [('nv-live', R / 'out/handoff-0174/configs/b-late-nv.json'), ('12-live', R / 'out/handoff-0176/configs/s12-kv0.json')]
if __name__ == '__main__':
    hip, cuda = E / 'engine/strata', E / 'engine-front/strata'
    assert hip.is_file() and cuda.is_file(), 'the engines of report 0176 are missing'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, src in PLAN:
        c = copy.deepcopy(json.loads(src.read_text()))
        a, e = c['args'], c['env']
        c['exe'] = str(cuda if name.startswith('nv') else hip)
        e.pop('STRATA_MIXED_CKPT_AHEAD', None)
        if '--front-exe' in a:
            a[a.index('--front-exe') + 1] = str(cuda)
        n = int(a[a.index('--prompt-cache') + 1]) if '--prompt-cache' in a else 6
        assert n >= 3, 'the pinned state needs --prompt-cache 3 or more'
        assert e['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{name}: from {src.relative_to(R)}, --prompt-cache {n}')
    (O / 'plan.txt').write_text(''.join(f'replay {n}\n' for n, _ in PLAN))
