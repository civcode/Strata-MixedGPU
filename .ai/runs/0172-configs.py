#!/usr/bin/env python3
"""Report 0172: three recorded agents at the same time.  Report 0171's builds and configs; 2x is report 0162's on the same engine."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0172'
HIP = str(R / 'out/handoff-0171/hip/strata')
#        name       from
PLAN = [('12',      '0171/configs/12'),
        ('2x',      '0162/configs/2x'),
        ('11',      '0171/configs/11-1'),
        ('nv',      '0171/configs/nv-1'),
        ('12-long', '0171/configs/12')]          # only when the Human User adds it
if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    for name, src in PLAN:
        c = copy.deepcopy(json.loads((R / f'out/handoff-{src}.json').read_text()))
        a = c['args']
        if name == '2x':
            c['exe'] = HIP
        assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[a.index('--max-context') + 1] == '262144'
        assert '--front-exe' not in a or c['env'].get('STRATA_MIXED_CKPT_AHEAD') == '0'      # report 0171's finding
        assert c.get('parallel', 1) == 1 and not {'--batch', '--slots'} & set(a)
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        print(f"{name}: from {src}; conversation cache options: {[(x, a[i + 1]) for i, x in enumerate(a) if x.startswith('--conversation-cache')] or 'the engine defaults'}")
    (O / 'plan.txt').write_text('\n'.join(n for n, _ in PLAN if n != '12-long') + '\n')
