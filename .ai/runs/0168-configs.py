#!/usr/bin/env python3
"""Report 0168: faster expert-swap copies into the R9700.  Configs from report 0166's; every file here keeps
HSA_ENABLE_SDMA=0 (0168-runner.py switches it on in the copies of the three SDMA runs only).  Prints each change."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0168'
K, V, T = {'STRATA_HIP_ADAPT_KERNEL_COPY': '1'}, {'STRATA_ADAPT_OVERLAP': '1'}, {'STRATA_SPLIT_TIMING': '1'}
#        name            from (0166)       env             host args
PLAN = [('ref-1',        'g4-new-serial',  T,              []),
        ('kcopy',        'g4-new-serial',  {**T, **K},     []),
        ('overlap',      'g4-new-serial',  {**T, **V},     []),
        ('kcopy-ov',     'g4-new-serial',  {**T, **K, **V}, []),
        ('swaps48',      'g4-new-serial',  T,              ['--adapt-swaps', '48']),
        ('nv',           'nv-1',           {},             []),
        ('r1-16',        'r1-16',          {},             []),
        ('r1-16-kcopy',  'r1-16',          K,              []),
        ('sdma',         'g4-new-serial',  T,              []),
        ('sdma-ov',      'g4-new-serial',  {**T, **V},     []),
        ('r1-16-sdma',   'r1-16',          {},             []),
        ('ref-2',        'g4-new-serial',  T,              [])]
if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, src, env, extra in PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-0166/configs/{src}.json').read_text()))
        a = c['args']
        assert not {'--adapt-swaps', '--adapt-every', '--adapt-async'} & set(a) and not set(env) & set(c['env'])
        i = a.index('--front-exe') if '--front-exe' in a else len(a)
        a[i:i] = extra
        c['env'].update(env)
        assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
        assert src != 'g4-new-serial' or a[a.index('--pipeline-windows') + 1] == '0'
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{name}: from {src};', env, extra, '; SDMA on in the run copy' if 'sdma' in name else '')
    (O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
