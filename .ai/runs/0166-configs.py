#!/usr/bin/env python3
"""Report 0166: the front drafter's context fix (feat/pipelined-1plus1 at 49c8d50c2) against report 0155's builds
(aea8877ab), 1+1's pipeline on and off, one R9700 limited to 16 GB.  Prints what each config changes against its source."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0166'
EXE = {k: {b: str(R / f'out/handoff-{n}/{b}/strata') for b in ('hip', 'cuda')} for k, n in (('old', '0155'), ('new', '0166'))}
#        name             source                    build   args
PLAN = [('nv-1',          '0164/configs/nv',         'new', {}),
        ('g4-old',        '0164/configs/g4-1',       'old', {}),
        ('g4-new',        '0164/configs/g4-1',       'new', {}),
        ('g4-new-serial', '0164/configs/g4-1',       'new', {'--pipeline-windows': '0'}),
        ('g4-a3-new',     '0165/configs/g4-a3',      'new', {}),
        ('c3df-old',      '0162/configs/c3df14-32',  'old', {}),
        ('c3df-new',      '0162/configs/c3df14-32',  'new', {}),
        ('r1-16',         '0164/configs/r1-m4',      'new', {'--vram-reserve-mib': '16550'}),
        ('nv-2',          '0164/configs/nv',         'new', {})]
for d in ('configs', 'traces'):
    (O / d).mkdir(parents=True, exist_ok=True)
for name, src, build, args in PLAN:
    old = json.loads((R / f'out/handoff-{src}.json').read_text())
    c = copy.deepcopy(old)
    a = c['args']
    c['exe'] = EXE[build]['cuda' if name.startswith('nv') else 'hip']
    if '--front-exe' in a:
        a[a.index('--front-exe') + 1] = EXE[build]['cuda']
    for k, v in args.items():
        assert a.index(k) < (a.index('--front-exe') if '--front-exe' in a else len(a))   # the host's option, not a --front-arg
        a[a.index(k) + 1] = v
    if 'STRATA_SPEC_TRACE' in c['env']:
        c['env']['STRATA_SPEC_TRACE'] = str(O / 'traces' / f'{name}.spec')
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(f'{name}: from {src}, {build} build;', [(x, y) for x, y in zip(old['args'], a) if x != y and 'handoff' not in x],
          {k: v for k, v in c['env'].items() if old['env'].get(k) != v})
(O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
