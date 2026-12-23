#!/usr/bin/env python3
"""Report 0171: the read ahead past checkpoints (9e16af05e, on by default, STRATA_MIXED_CKPT_AHEAD=0 = as before), parking on 1+2,
and the agent-session slice.
After the finding in check-11 (one code wrong with the read ahead, right without): q12 and q11 are left out and every replay has OFF (the handoff's rule).
  11 = 1+1 at 16 GB with the table patch, 12 = c3df14-32.  Prints what each config changes."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0171'
S11, S12, NV, R1 = '0169/configs/patch', '0170/configs/ref-1', '0169/configs/nv', '0169/configs/r1'
OFF, T, P = {'STRATA_MIXED_CKPT_AHEAD': '0'}, {'STRATA_SPLIT_TIMING': '1'}, {'STRATA_MIXED_RES_PATCH': '1'}
#        name        mode      from  env
PLAN = [('check-12',     'check',  S12, {}),
        ('check-12-off', 'check',  S12, OFF),
        ('check-11',     'check',  S11, {}),
        ('check-11-off', 'check',  S11, OFF),
        ('q12-off',      'quick',  S12, {**T, **OFF}),
        ('q11-off',      'quick',  S11, {**T, **OFF}),
        ('nv-1',         'replay', NV,  OFF),
        ('11-1',         'replay', S11, OFF),
        ('r1',           'replay', R1,  {**P, **OFF}),
        ('12',           'replay', S12, OFF),
        ('nv-2',         'replay', NV,  OFF),
        ('11-2',         'replay', S11, OFF)]
if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, mode, src, env in PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-{src}.json').read_text()))
        a, e = c['args'], c['env']
        exe = {b: str(O / b / 'strata') for b in ('hip', 'cuda')}
        c['exe'] = exe['cuda' if src == NV else 'hip']
        if '--front-exe' in a:
            a[a.index('--front-exe') + 1] = exe['cuda']
        e.update(env)
        assert e['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
        assert 'STRATA_MIXED_PROMPT_KERNEL_COPY' not in e and 'HSA_USERPTR_FOR_PAGED_MEM' not in e
        assert src not in (S11, R1) or (e['STRATA_MIXED_RES_PATCH'] == '1' and e['STRATA_HIP_ADAPT_KERNEL_COPY'] == '1')
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{mode} {name}: from {src};', env)
    (O / 'plan.txt').write_text('\n'.join(f'{m} {n}' for n, m, *_ in PLAN) + '\n')
