#!/usr/bin/env python3
"""Report 0170: 1+2, where prompt reading waits (two traced quick benches) and the serial loop with three drafts and
driver-managed host memory (four replays).
All on report 0166's builds.  Prints what each config changes."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0170'
EXE = {b: str(R / f'out/handoff-0166/{b}/strata') for b in ('hip', 'cuda')}
# pinned host memory from the driver (GTT) instead of ordinary pages Linux can move; the second name is for newer ROCm runtimes
G = {'HSA_USERPTR_FOR_PAGED_MEM': '0', 'HSA_SVM_FOR_PAGED_MEM': '0'}
T = {'STRATA_PREFILL_TIMING': '1', 'STRATA_SPLIT_TIMING': '1'}
#        name        from                         env  args
PLAN = [('tr-c3df',  '0166/configs/c3df-new',     T,   {}),
        ('tr-2x',    '0162/configs/2x',           T,   {}),
        ('ref-1',    '0166/configs/c3df-new',     {},  {}),
        ('serial',   '0166/configs/c3df-new',     {},  {'--pipeline-windows': '0', '--mtp-max-t': '4'}),
        ('gtt',      '0166/configs/c3df-new',     G,   {}),
        ('ref-2',    '0166/configs/c3df-new',     {},  {})]
if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, src, env, args in PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-{src}.json').read_text()))
        a = c['args']
        c['exe'] = EXE['hip']
        if '--front-exe' in a:
            a[a.index('--front-exe') + 1] = EXE['cuda']
        for k, v in args.items():
            i = a.index(k)
            assert i == 0 or a[i - 1] != '--front-arg'      # the host's option
            a[i + 1] = v
        assert not set(G) & set(c['env'])
        c['env'].update(env)
        assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{name}: from {src};', env, args)
    (O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
