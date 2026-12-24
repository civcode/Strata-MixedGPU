#!/usr/bin/env python3
"""Report 0178: 1+1 with the server's VRAM check fixed (report 0177), on report 0176's engines:
  32p  report 0177's 32b (14 layers, the whole K/V in VRAM) with every expert of the 4070's layers (--expert-cache 7168)
  s32  what setup writes on chat/setup-1plus1-kv (out/handoff-0178/setup/s32.json)
  16a  16 GB as a real card runs: 15 layers, --kv-resident 32768
  16p  16 GB as 32p
Writes configs/ and plan.txt, and prints how s32 differs from 32p."""
import copy, importlib.util, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0178'
E = R / 'out/handoff-0176/clone'
def load(name):
    s = importlib.util.spec_from_file_location('m' + name, R / f'.ai/runs/{name}-configs.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m
host, c75 = load('0177').host, load('0175')
PLAN = ['32p', 's32', '16a', '16p']

if __name__ == '__main__':
    hip, cuda = E / 'engine/strata', E / 'engine-front/strata'
    assert hip.is_file() and cuda.is_file(), 'the engines of report 0176 are missing'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    made = {}
    for name in PLAN:
        src = O / 'setup/s32.json' if name == 's32' else R / f'out/handoff-0174/configs/b-late-11-{name[:2]}.json'
        c = copy.deepcopy(json.loads(src.read_text()))
        a, e = c['args'], c['env']
        if name == 's32':                                # as setup wrote it
            assert Path(c['exe']).resolve() == hip.resolve() and Path(a[host(a, '--front-exe') + 1]).resolve() == cuda.resolve()
            assert '--kv-resident' not in a and a[host(a, '--front-layers') + 1] == '14' and '7168' in a
        else:
            c['exe'] = str(hip)
            a[host(a, '--front-exe') + 1] = str(cuda)
            e.pop('STRATA_MIXED_CKPT_AHEAD', None)       # on by default
            assert a[host(a, '--kv-resident') + 1] == '32768' and a[host(a, '--front-layers') + 1] == '15'
            if name.endswith('p'):
                a[host(a, '--kv-resident') + 1] = '0'
                a[host(a, '--front-layers') + 1] = '14'
                a += ['--front-arg', '--expert-cache', '--front-arg', '7168']
        assert e['HSA_ENABLE_SDMA'] == '0' and e['STRATA_MIXED_RES_PATCH'] == '1' and c['drafting'] == 'mtp'
        assert a[host(a, '--max-context') + 1] == '262144' and a[host(a, '--pipeline-windows') + 1] == '0'
        made[name] = copy.deepcopy(c)
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f"{name}: {a[host(a, '--front-layers') + 1]} layers, --kv-resident {a[host(a, '--kv-resident') + 1] if '--kv-resident' in a else '-'}, "
              f"reserve {a[host(a, '--vram-reserve-mib') + 1] if '--vram-reserve-mib' in a else '-'}, 4070 cache {'7168' if '7168' in a else 'auto'}")
    T, S = made['32p'], made['s32']
    print('\ns32 against 32p:')
    for x in c75.differ(c75.options(T['args']), c75.options(S['args'])) + c75.differ(T['env'], S['env']):
        print('  ', x)
    print('   vision on the GPU:', *((c.get('vision') or {}).get('gpu') for c in (T, S)))
    (O / 'plan.txt').write_text(''.join(f'replay {n}\n' for n in PLAN))
