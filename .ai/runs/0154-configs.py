#!/usr/bin/env python3
"""Report 0154: run configs from report 0153's c3 and c3d (out/handoff-0153/configs/).

    0154-configs.py NAME...   e.g. c31 c3df c3d14 c3dn c32; a trailing digit is a repeat of the same config
"""
import copy, json, sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root / 'out/handoff-0154'
src = root / 'out/handoff-0153/configs'


def make(name):
    kind = next((k for k in ('c3d14', 'c3df', 'c3dn', 'c3') if name.startswith(k) and name[len(k):] in ('', '1', '2', '3', '4')), None)
    base = 'c3' if kind == 'c3' else 'c3d'
    c = copy.deepcopy(json.loads((src / f'{base}.json').read_text()))
    a = c['args']
    if kind == 'c3df':
        a += ['--front-arg', '--expert-cache', '--front-arg', '7680']
    elif kind == 'c3d14':
        a[a.index('--front-layers') + 1] = '14'
    elif kind == 'c3dn':
        c['env']['STRATA_POOL_SPIN_US'] = '0'
    elif kind != 'c3':
        raise SystemExit(f'unknown config {name}')
    c['cwd'] = str(out / 'run-state' / name)
    c['log'] = str(out / 'run-state' / name / 'engine.log')
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp'
    (out / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')


for n in sys.argv[1:]:
    make(n)
