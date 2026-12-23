#!/usr/bin/env python3
"""Report 0164: 1+1 draft settings, gate and priority; draft lengths of the single cards; two traced starts.
From report 0162's nv, r1, g4 and report 0150's c3r, on report 0155's builds (aea8877ab)."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0164'
HIP, CUDA = (str(R / f'out/handoff-0155/{b}/strata') for b in ('hip', 'cuda'))
load = lambda f: json.loads((R / f'out/handoff-{f}.json').read_text())
M2 = {'--spec': '5', '--mtp-max-t': '2', '--spec-min-p': '0.5'}
TRACE = {'STRATA_PIPELINE_DEBUG': '1', 'STRATA_SPLIT_TIMING': '1'}
g4, nv, r1, c3r = load('0162/configs/g4'), load('0162/configs/nv1'), load('0162/configs/r1'), load('0150/configs/c3r1')
#        name            source  args                     environment (None: unset)
PLAN = [('g4-1',         g4,  {},                      {}),
        ('g4-m2',        g4,  M2,                      {}),
        ('g4-m2-t02',    g4,  M2,                      {'STRATA_PIPELINE_THETA': '0.2'}),
        ('g4-m2-noB',    g4,  M2,                      {'STRATA_PIPELINE_THETA': '1.1'}),
        ('g4-m2-noprio', g4,  M2,                      {'STRATA_MIXED_FRONT_PRIO': None}),
        ('c3r-m2',       c3r, M2,                      {}),
        ('g4-2',         g4,  {},                      {}),
        ('nv',           nv,  {},                      {}),
        ('nv-m2',        nv,  {'--mtp-max-t': '2'},    {}),
        ('nv-m3',        nv,  {'--mtp-max-t': '3'},    {}),
        ('r1',           r1,  {},                      {}),
        ('r1-m3',        r1,  {'--mtp-max-t': '3'},    {}),
        ('r1-m4',        r1,  {'--mtp-max-t': '4'},    {}),
        ('tr-g4-m2',     g4,  M2,                      TRACE),
        ('tr-g4-m2-noB', g4,  M2,                      {**TRACE, 'STRATA_PIPELINE_THETA': '1.1'})]
for d in ('configs', 'traces'):
    (O / d).mkdir(parents=True, exist_ok=True)
for name, src, args, env in PLAN:
    c = copy.deepcopy(src)
    a = c['args']
    c['exe'] = CUDA if name.startswith('nv') else HIP
    if '--front-exe' in a:
        a[a.index('--front-exe') + 1] = CUDA
    for k, v in args.items():
        assert a.count(k) == 1
        a[a.index(k) + 1] = v
    for k, v in env.items():
        c['env'].pop(k, None) if v is None else c['env'].update({k: v})
    if name.startswith('tr-'):
        c['env']['STRATA_PIPELINE_TRACE'] = str(O / 'traces' / f'{name}.trace')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    assert c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    g = lambda k: a[a.index(k) + 1] if k in a else '-'
    print(f"{name:14s} spec {g('--spec')} mtp {g('--mtp-max-t')} lookup {g('--lookup-max-t')} min-p {g('--spec-min-p')} "
          f"theta {c['env'].get('STRATA_PIPELINE_THETA', '-')} prio {c['env'].get('STRATA_MIXED_FRONT_PRIO', '-')} "
          f"gate {c['env'].get('STRATA_MIXED_CHAIN_GATE', '-')} stage0 {c['env'].get('STRATA_MTP_STAGE0', '-')}")
(O / 'plan.txt').write_text('\n'.join(p[0] for p in PLAN) + '\n')
