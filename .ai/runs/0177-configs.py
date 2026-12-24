#!/usr/bin/env python3
"""Report 0177: does streaming the K/V from RAM slow 1+1 too?  Report 0174's 1+1 configs at 16 and 32 GB, on report 0176's engines:
  a  as now: 15 layers on the 4070, --kv-resident 32768 on both cards
  h  the whole K/V in VRAM on the R9700, the 4070 as now
  b  the whole K/V in VRAM on both, 14 layers on the 4070 (with 15 it has 679 MiB free, too little)
Writes configs/ and plan.txt."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0177'
E = R / 'out/handoff-0176/clone'
PLAN = [(f'{gb}{v}', gb, v) for gb in (32, 16) for v in 'ahb']

def host(a, key):
    """index of the host's own option (not one passed on with --front-arg)"""
    hits = [i for i, x in enumerate(a) if x == key and (i == 0 or a[i - 1] != '--front-arg')]
    assert len(hits) == 1, (key, hits)
    return hits[0]

if __name__ == '__main__':
    hip, cuda = E / 'engine/strata', E / 'engine-front/strata'
    assert hip.is_file() and cuda.is_file(), 'the engines of report 0176 are missing'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, gb, v in PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-0174/configs/b-late-11-{gb}.json').read_text()))
        a, e = c['args'], c['env']
        c['exe'] = str(hip)
        a[host(a, '--front-exe') + 1] = str(cuda)
        e.pop('STRATA_MIXED_CKPT_AHEAD', None)           # on by default
        kv, layers = host(a, '--kv-resident') + 1, host(a, '--front-layers') + 1
        assert (a[kv], a[layers]) == ('32768', '15') and a[host(a, '--vram-reserve-mib') + 1] == {16: '16550', 32: '300'}[gb]
        front = '32768'
        if v != 'a':
            a[kv] = '0'                                  # the front stage inherits the host's options ...
        if v == 'h':
            a += ['--front-arg', '--kv-resident', '--front-arg', '32768']      # ... but for this
        if v == 'b':
            a[layers], front = '14', '0'
        assert e['HSA_ENABLE_SDMA'] == '0' and e['STRATA_MIXED_RES_PATCH'] == '1' and c['drafting'] == 'mtp'
        assert a[host(a, '--max-context') + 1] == '262144' and a[host(a, '--pipeline-windows') + 1] == '0'
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f'{name}: {gb} GB, {a[layers]} layers on the 4070, --kv-resident R9700 {a[kv]}, 4070 {front}')
    (O / 'plan.txt').write_text(''.join(f'replay {n}\n' for n, *_ in PLAN))
