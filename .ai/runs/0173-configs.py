#!/usr/bin/env python3
"""Report 0173: is the read ahead past checkpoints (STRATA_MIXED_CKPT_AHEAD=1) right, and how fast is it?  Report 0171's configs on a new build, where it is
off by default.  Writes the configs, plan.txt (MODE NAME) and seeds.json (which lists a check reads)."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0173'
S11, S12 = '11-1', '12'
#        name       mode      from  ahead  lists
PLAN = [('c11-on-a',  'check', S11, 1, 0), ('c11-off-a', 'check', S11, 0, 0),
        ('c11-on-b',  'check', S11, 1, 0), ('c11-off-b', 'check', S11, 0, 0),
        ('c11-on-c',  'check', S11, 1, 1), ('c11-off-c', 'check', S11, 0, 1),
        ('c11-on-d',  'check', S11, 1, 2), ('c11-off-d', 'check', S11, 0, 2),
        ('c12-on-a',  'check', S12, 1, 0), ('c12-off-a', 'check', S12, 0, 0),
        # part 2: only after a clean part 1 (the handoff's rule)
        ('q12-off',   'quick', S12, 0, None), ('q12-on', 'quick', S12, 1, None),
        ('q11-off',   'quick', S11, 0, None), ('q11-on', 'quick', S11, 1, None),
        ('r12-on',    'replay', S12, 1, None), ('r11-on', 'replay', S11, 1, None)]
if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, mode, src, ahead, _ in PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-0171/configs/{src}.json').read_text()))
        a, e = c['args'], c['env']
        c['exe'] = str(O / 'hip/strata')
        a[a.index('--front-exe') + 1] = str(O / 'cuda/strata')
        e['STRATA_MIXED_CKPT_AHEAD'] = str(ahead)
        if mode == 'check':
            e['STRATA_MIXED_ROWS_CHECK'] = '1'
        if mode == 'quick':
            e['STRATA_SPLIT_TIMING'] = '1'
        assert e['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
        assert src != S11 or (e['STRATA_MIXED_RES_PATCH'] == '1' and e['STRATA_HIP_ADAPT_KERNEL_COPY'] == '1')
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{mode} {name}: from 0171 {src}; read ahead {ahead}')
    (O / 'plan.txt').write_text('\n'.join(f'{m} {n}' for n, m, *_ in PLAN) + '\n')
    (O / 'seeds.json').write_text(json.dumps({n: x for n, _, _, _, x in PLAN if x is not None}, indent=1) + '\n')
