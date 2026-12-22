#!/usr/bin/env python3
"""Report 0163: MTP draft settings for c3df14-32, stage 1 (from report 0160's c3df14-32).
The reference already runs --spec-min-p 0.5, so p05 is a third reference run."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0163'
base = json.loads((R / 'out/handoff-0160/configs/c3df14-321.json').read_text())
def setarg(a, k, v):
    if k in a:
        a[a.index(k) + 1] = v
    else:
        a[a.index('--mtp'):a.index('--mtp')] = [k, v]
plan = {'ref1': {}, 's3': {'--spec': '3', '--mtp-max-t': '3'}, 's4': {'--spec': '4', '--mtp-max-t': '4'},
        's5': {'--spec': '5', '--mtp-max-t': '5'}, 's6': {'--spec': '6', '--mtp-max-t': '6'},
        'p05': {'--spec-min-p': '0.5'}, 'w32': {'--mtp-window': '32768'}, 'ref2': {}}
for name, ch in plan.items():
    c = json.loads(json.dumps(base))
    a = c['args']
    for k, v in ch.items():
        setarg(a, k, v)
    assert int(a[a.index('--max-context') + 1]) >= 245760 and c['drafting'] == 'mtp' and c['layer_split'] == '32'
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, ' '.join(f'{k} {a[a.index(k) + 1]}' for k in ('--spec', '--mtp-max-t', '--spec-min-p', '--mtp-window')))
