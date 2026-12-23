#!/usr/bin/env python3
"""Report 0162: the settled configurations, all on report 0155's builds (aea8877ab), each at 262,144 of context.
r1 is report 0152's 2x with one card: no layer split, no --pipeline-windows (it needs two stages), and without
--mmap-experts: 2x can use it because its cards hold every expert, one card cannot, and reading the missing ones
through the file cache costs prompt speed (report 0118); so the experts are in a RAM arena, as in nv and g4."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0162'
HIP, CUDA = (str(R / f'out/handoff-0155/{b}/strata') for b in ('hip', 'cuda'))
SRC = {'nv1': '0150/configs/nv1', 'r1': '0152/configs/2x', 'g4': '0150/configs/g41', 'g4-32': '0150/configs/g41',
       '2x': '0152/configs/2x', 'c3-34': '0158/configs/c3-34', 'c3df14-32': '0160/configs/c3df14-321', 'nv2': '0150/configs/nv1'}
(O / 'configs').mkdir(parents=True, exist_ok=True)
for name, src in SRC.items():
    c = json.loads((R / f'out/handoff-{src}.json').read_text())
    a = c['args']
    c['exe'] = CUDA if name.startswith('nv') else HIP
    if '--front-exe' in a:
        a[a.index('--front-exe') + 1] = CUDA
    if name == 'g4-32':
        i = a.index('--vram-reserve-mib')          # the host's (first); the front's own follows as --front-arg pairs
        assert a[i + 1] == '16550'
        a[i + 1] = '300'                           # report 0147's 32 GB configs
    if name == 'r1':
        c['gpu'] = 0
        del c['layer_split']
        a.remove('--mmap-experts')
        i = a.index('--pipeline-windows')
        del a[i:i + 2]
    assert int(a[a.index('--max-context') + 1]) >= 245760 and c['drafting'] == 'mtp'
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
(O / 'plan.txt').write_text('\n'.join(SRC) + '\n')
print(' '.join(SRC))
