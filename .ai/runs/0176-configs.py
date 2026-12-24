#!/usr/bin/env python3
"""Report 0176: what makes setup's 1+2 config read short prompts 0.2 s slower than the tested one (report 0175)?  Three configs, each one change away
from s12 or t12 of report 0175, on the engines setup built in the clone.

    0176-configs.py CLONE       (out/handoff-0176/setup/s12.json: what setup wrote there)"""
import copy, json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0176'
S12, T12 = O / 'setup/s12.json', R / 'out/handoff-0174/configs/b-late-12.json'
#        name        from  options                    environment
PLAN = [('s12-kv0',  S12, {'--kv-resident': '0'},     {}),
        ('t12-kv32', T12, {'--kv-resident': '32768'}, {}),
        ('s12-karg', S12, {},                         {'HIP_FORCE_DEV_KERNARG': '0'})]
WAS = {S12: '32768', T12: '0'}

if __name__ == '__main__':
    clone = Path(sys.argv[1]).resolve()
    hip, cuda = clone / 'engine/strata', clone / 'engine-front/strata'
    assert hip.is_file() and cuda.is_file(), 'setup has not built both engines'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, src, opts, env in PLAN:
        c = copy.deepcopy(json.loads(src.read_text()))
        a, e = c['args'], c['env']
        c['exe'] = str(hip)
        a[a.index('--front-exe') + 1] = str(cuda)
        e.pop('STRATA_MIXED_CKPT_AHEAD', None)           # on by default
        now = a[a.index('--kv-resident') + 1] if '--kv-resident' in a else '0'
        assert now == WAS[src], f'{src.name}: --kv-resident {now}, expected {WAS[src]}'
        for k, v in opts.items():
            if k in a:
                a[a.index(k) + 1] = v
            else:
                i = a.index('--front-exe')
                a[i:i] = [k, v]
        assert not set(env) & set(e)
        e.update(env)
        assert e['HSA_ENABLE_SDMA'] == '0' and e['STRATA_MIXED_FRONT_DRAFTER'] == '1' and c['drafting'] == 'mtp'
        assert '--conversation-cache-mib' not in a and '--mmap-experts' in a and a[a.index('--max-context') + 1] == '262144'
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f"{name}: from {src.name}; --kv-resident {a[a.index('--kv-resident') + 1]}, HIP_FORCE_DEV_KERNARG {e.get('HIP_FORCE_DEV_KERNARG', '-')}, layer_split {c['layer_split']}")
    (O / 'plan.txt').write_text(''.join(f'replay {n}\n' for n, *_ in PLAN))
