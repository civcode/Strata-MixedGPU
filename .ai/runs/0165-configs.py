#!/usr/bin/env python3
"""Report 0165: controlled MTP acceptance.  Every config drafts with the MTP alone (--suffix-draft 0) in the serial loop
(--pipeline-windows 0 on the splits, so no guessed window exists; theta 1.1 beside it changes nothing).  The serial loop's
own diagnostics are on in every run: STRATA_SPEC_DEPTH (accepted / tested per draft position) and STRATA_SPEC_TRACE (one
line per window)."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0165'
HIP, CUDA = (str(R / f'out/handoff-0155/{b}/strata') for b in ('hip', 'cuda'))
PLAN = [('nv-a1-1', '0164/configs/nv', '2'), ('r1-a1', '0164/configs/r1', '2'), ('2x-a1', '0162/configs/2x', '2'),
        ('g4-a1', '0164/configs/g4-1', '2'), ('c3r-a1', '0164/configs/c3r-m2', '2'), ('nv-a3', '0164/configs/nv', '4'),
        ('g4-a3', '0164/configs/g4-1', '4'), ('nv-a1-2', '0164/configs/nv', '2')]
for d in ('configs', 'traces'):
    (O / d).mkdir(parents=True, exist_ok=True)
for name, src, m in PLAN:
    c = copy.deepcopy(json.loads((R / f'out/handoff-{src}.json').read_text()))
    a = c['args']
    def put(k, v):
        if k in a:
            a[a.index(k) + 1] = v
        else:
            a[a.index('--spec'):a.index('--spec')] = [k, v]
    split = '--front-exe' in a or 'layer_split' in c
    assert c['exe'] == (CUDA if name.startswith('nv') else HIP) and ('--front-exe' not in a or a[a.index('--front-exe') + 1] == CUDA)
    put('--mtp-max-t', m)
    put('--suffix-draft', '0')
    put('--lookup-max-t', '0')
    if split:
        put('--pipeline-windows', '0')
        c['env'].update({'STRATA_PIPELINE_DEBUG': '1', 'STRATA_PIPELINE_THETA': '1.1'})
    c['env'].update({'HSA_ENABLE_SDMA': '0', 'STRATA_DECODE_TIMING': '1', 'STRATA_SPEC_DEPTH': '1',
                     'STRATA_SPEC_TRACE': str(O / 'traces' / f'{name}.spec')})
    assert c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144' and a[a.index('--spec-min-p') + 1] == '0.5'
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, ' '.join(a[8:]), c.get('layer_split'))
(O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
