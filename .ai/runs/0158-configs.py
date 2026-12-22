#!/usr/bin/env python3
"""Report 0158: the replay configs (0155's c3 and 0154's c3df with 0155's builds; layer_split per name)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0158'
SRC = {'c3': R / 'out/handoff-0155/configs/c3.json', 'c3df': R / 'out/handoff-0154/configs/c3df.json'}
PLAN = {'c31': ('c3', 'auto'), 'c3-33': ('c3', '33'), 'c3-34': ('c3', '34'), 'c3df': ('c3df', 'auto'),
        'c3df-32': ('c3df', '32'), 'c32': ('c3', 'auto')}
for name, (src, split) in PLAN.items():
    c = json.loads(SRC[src].read_text())
    c['exe'] = str(R / 'out/handoff-0155/hip/strata')
    a = c['args']
    a[a.index('--front-exe') + 1] = str(R / 'out/handoff-0155/cuda/strata')
    ctx = int(a[a.index('--max-context') + 1])
    assert ctx >= 245760, (name, ctx)
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['layer_split'] = split
    c['env']['HSA_ENABLE_SDMA'] = '0'
    assert c['drafting'] == 'mtp'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, split, ctx, ' '.join(x for x in a if 'handoff' in x and 'strata' in x))
