#!/usr/bin/env python3
"""Report 0153: run configs from report 0152's c3 (out/handoff-0152/configs/c3.json).

    0153-configs.py [FRONT_SLOTS]   FRONT_SLOTS: the 4070's expert slots in the token probes (omitted: auto, probe c3d0 only)
"""
import copy, json, sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root / 'out/handoff-0153'
base = json.loads((root / 'out/handoff-0152/configs/c3.json').read_text())
FRONT = {'STRATA_MIXED_FRONT_DRAFTER': '1', 'STRATA_MIXED_CHAIN_GATE': '1', 'STRATA_MIXED_FRONT_PRIO': '1'}


def write(name, env=(), layer_split=None, tokens=None):
    c = copy.deepcopy(base)
    c['cwd'] = str(out / 'run-state' / name)
    c['log'] = str(out / 'run-state' / name / 'engine.log')
    c['env'].update(dict(env))
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp'
    if layer_split:
        c['layer_split'] = layer_split
    if tokens is not None:   # report 0152's fixed token method
        a = c['args']
        a[a.index('--expert-cache') + 1] = '8192'
        a += ['--adapt-swaps', '0']
        if tokens:
            a += ['--front-arg', '--expert-cache', '--front-arg', str(tokens)]
        c['env'].update({'STRATA_PIPELINE_DEBUG': '1', 'STRATA_PIPELINE_TRACE': str(out / 'traces' / f'{name}.trace'),
                         'STRATA_ROUTE_TAIL_SKIP': '0', 'STRATA_MIXED_PIN_HOST_SLOTS': '1', 'STRATA_IQ_MT_MIN': '1'})
    (out / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')


for n in ('c3', 'c3d', 'c3ds'):
    env = FRONT if n != 'c3' else {}
    write(n, env, '32' if n == 'c3ds' else None)
    for i in (1, 2):
        write(f'{n}{i}', env, '32' if n == 'c3ds' else None)
front = int(sys.argv[1]) if len(sys.argv) > 1 else 0
write('tok-c3d0-trace', FRONT, tokens=0)
if front:
    fm = {'STRATA_PIPELINE_FORCE_MISS': '3'}
    write('tok-c3-trace', {}, tokens=front)
    write('tok-c3b-trace', {}, tokens=front)
    write('tok-c3d-trace', FRONT, tokens=front)
    write('tok-c3-fm-trace', fm, tokens=front)
    write('tok-c3d-fm-trace', {**FRONT, **fm}, tokens=front)
