#!/usr/bin/env python3
"""Report 0179: 1+1 with the picture reader off the card and started on demand, on report 0176's engines (no build).
  32-off  what setup writes on chat/setup-1plus1-reader (setup/s11.json): the reader on the CPU, "elastic": true
  16-on   setup's config with the reader on the card (report 0178's s32), the R9700 limited to 16 GB
  16-off  32-off, limited to 16 GB
32-on is report 0178's s32.  16 GB: a reserve of setup's 700 + 16,250 MiB.  Writes configs/ and plan.txt, and prints how the configs differ."""
import copy, importlib.util, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0179'
E = R / 'out/handoff-0176/clone'
def load(name):
    s = importlib.util.spec_from_file_location('m' + name, R / f'.ai/runs/{name}-configs.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m
host, c75 = load('0177').host, load('0175')
ON, OFF = R / 'out/handoff-0178/setup/s32.json', O / 'setup/s11.json'
PLAN = [('picture', 'pic', OFF, 32), ('replay', '32-off', OFF, 32), ('replay', '16-on', ON, 16), ('replay', '16-off', OFF, 16)]

def make(src, gb):
    c = copy.deepcopy(json.loads(src.read_text()))
    a, e, v = c['args'], c['env'], c['vision']
    assert Path(c['exe']).resolve() == (E / 'engine/strata').resolve() and Path(a[host(a, '--front-exe') + 1]).resolve() == (E / 'engine-front/strata').resolve()
    assert a[host(a, '--front-layers') + 1] == '14' and '7168' in a and '--kv-resident' not in a
    if src == ON:
        assert v['gpu'] is True and not v.get('elastic') and a[host(a, '--vram-reserve-mib') + 1] == '700'
    else:
        assert v['gpu'] is False and v['elastic'] is True and '--vram-reserve-mib' not in [x for i, x in enumerate(a) if i == 0 or a[i - 1] != '--front-arg']
        i = host(a, '--front-exe'); a[i:i] = ['--vram-reserve-mib', '700']      # the engine's own default, written out
    if gb == 16:
        a[host(a, '--vram-reserve-mib') + 1] = '16950'
    assert e['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[host(a, '--max-context') + 1] == '262144'
    return c

if __name__ == '__main__':
    assert (E / 'engine/strata').is_file() and (E / 'engine-front/strata').is_file(), 'the engines of report 0176 are missing'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for mode, name, src, gb in PLAN:
        c = make(src, gb)
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        v = c['vision']
        print(f"{mode} {name}: {gb} GB, reserve {c['args'][host(c['args'], '--vram-reserve-mib') + 1]}, reader on the card {v['gpu']}, on demand {v.get('elastic', False)}, up to {v.get('max_tokens')} tokens")
    T, S = make(ON, 32), make(OFF, 32)
    print('\nsetup now (off) against report 0178 (on), beside the vision section:', c75.differ(c75.options(T['args']), c75.options(S['args'])) + c75.differ(T['env'], S['env']) or 'nothing')
    (O / 'plan.txt').write_text(''.join(f'{m} {n}\n' for m, n, *_ in PLAN))
