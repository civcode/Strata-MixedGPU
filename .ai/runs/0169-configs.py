#!/usr/bin/env python3
"""Report 0169: the two engine changes of 4dede2df3 (STRATA_MIXED_RES_PATCH, STRATA_MIXED_PROMPT_KERNEL_COPY), from report 0168's
configs with the new builds.  Prints what each config changes."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0169'
P, K = {'STRATA_MIXED_RES_PATCH': '1'}, {'STRATA_MIXED_PROMPT_KERNEL_COPY': '1'}
#        name        from (0168)     env
PLAN = [('ref-1',    'kcopy',        {}),
        ('patch',    'kcopy',        P),
        ('prompt',   'kcopy',        K),
        ('both',     'kcopy',        {**P, **K}),
        ('nv',       'nv',           {}),
        ('r1',       'r1-16-kcopy',  {}),
        ('r1-both',  'r1-16-kcopy',  {**P, **K}),
        ('ref-2',    'kcopy',        {})]
CHECK = [('check',    'kcopy',       {**P, **K, 'STRATA_ADAPT_CHECKRES': '1'}),       # task 3, traced: no speed figure
         ('r1-check', 'r1-16-kcopy', {**P, **K, 'STRATA_ADAPT_CHECKRES': '1'})]
if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, src, env in CHECK + PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-0168/configs/{src}.json').read_text()))
        a = c['args']
        exe = {b: str(O / b / 'strata') for b in ('hip', 'cuda')}
        c['exe'] = exe['cuda' if src == 'nv' else 'hip']
        if '--front-exe' in a:
            a[a.index('--front-exe') + 1] = exe['cuda']
        assert not set(env) & set(c['env']) and c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp'
        assert src == 'nv' or c['env']['STRATA_HIP_ADAPT_KERNEL_COPY'] == '1'
        c['env'].update({'STRATA_DECODE_TIMING': '1', **env})
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{name}: from 0168 {src};', env)
    (O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
