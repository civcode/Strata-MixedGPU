#!/usr/bin/env python3
"""Report 0159: the replay configs from report 0158's c3df-32 (VRAM on the 4070 with the drafter there).
c3df-32 already runs --mtp-window 16384, so the smaller-window run uses 8192 (named c3df-32-w8)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0159'
base = json.loads((R / 'out/handoff-0158/configs/c3df-32.json').read_text())
assert base['args'][base['args'].index('--mtp-window') + 1] == '16384'
def make(name, edit):
    c = json.loads(json.dumps(base))
    a = c['args']
    edit(a)
    assert int(a[a.index('--max-context') + 1]) >= 245760
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, c['layer_split'], ' '.join(a[a.index('--mtp-window'):a.index('--mtp-window') + 2]),
          ' '.join(a[a.index('--front-layers'):]))
def w8(a):
    a[a.index('--mtp-window') + 1] = '8192'
def f14(a):
    a[a.index('--front-layers') + 1] = '14'
    i = a.index('7680')
    assert a[i - 2] == '--expert-cache'
    a[i] = '7168'
for n in ('c3df-321', 'c3df-322'):
    make(n, lambda a: None)
make('c3df-32-w8', w8)
make('c3df14-32', f14)
