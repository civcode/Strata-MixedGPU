#!/usr/bin/env python3
"""Report 0157: the configs of the replay test, one copy per run (only paths of the run state change).
nv, g4: report 0150's, with the 0149 engines they name. 2x: report 0152's on report 0155's builds.
c3df14-32: report 0160's (its two runs c3df14-321/-322 share one config), on 0155's builds."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0157'
SRC = {'nv': 'out/handoff-0150/configs/nv1.json', 'g4': 'out/handoff-0150/configs/g41.json',
       '2x': 'out/handoff-0152/configs/2x.json', 'c3df14-32': 'out/handoff-0160/configs/c3df14-321.json'}
SLICES = {'early': 0, 'middle': 1, 'late': 2}
(O / 'configs').mkdir(parents=True, exist_ok=True)
plan = [f'{r}-{s}-{c}' for r in 'abc' for s in SLICES for c in SRC] + [f'c-middle2-{c}' for c in SRC]
for name in plan:
    cfg = name.split('-', 2)[2]
    c = json.loads((R / SRC[cfg]).read_text())
    if cfg == '2x':
        c['exe'] = str(R / 'out/handoff-0155/hip/strata')
    a = c['args']
    assert int(a[a.index('--max-context') + 1]) >= 245760 and c['drafting'] == 'mtp'
    assert Path(c['exe']).exists()
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
(O / 'plan.txt').write_text('\n'.join(plan) + '\n')
print(len(plan), 'runs:', ' '.join(plan))
