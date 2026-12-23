#!/usr/bin/env python3
"""Report 0167: four traced starts (all four engine timers) from report 0166's configs."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0167'
TIMERS = {'STRATA_DRAFT_TIMING': '1', 'STRATA_MTP_PROFILE': '1', 'STRATA_SPLIT_TIMING': '1', 'STRATA_DECODE_TIMING': '1'}
#        name           from             engine (None: as the source)  host args
PLAN = [('nv-t',        'nv-1',          None,   []),
        ('g4s-t',       'g4-new-serial', None,   []),
        ('g4s-old-t',   'g4-new-serial', '0155', []),
        ('g4s-async-t', 'g4-new-serial', None,   ['--adapt-async', '1'])]
(O / 'configs').mkdir(parents=True, exist_ok=True)
for name, src, build, extra in PLAN:
    c = copy.deepcopy(json.loads((R / f'out/handoff-0166/configs/{src}.json').read_text()))
    a = c['args']
    if build:
        c['exe'] = c['exe'].replace('handoff-0166', f'handoff-{build}')
        i = a.index('--front-exe') + 1
        a[i] = a[i].replace('handoff-0166', f'handoff-{build}')
    if extra:
        a[a.index('--front-exe'):a.index('--front-exe')] = extra
    c['env'].update(TIMERS)
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, c['exe'][-24:], a[a.index('--front-exe') + 1][-25:] if '--front-exe' in a else '-', extra)
(O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
