#!/usr/bin/env python3
"""Report 0161: report 0160's c3df14 splits with the R9700s reversed ("gpu": [1, 0], "gpu_order": "as_given"),
the two traced starts (usual and reversed order) and the quick-bench configs (c3df14-32, 0155's c3)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0161'
base = json.loads((R / 'out/handoff-0160/configs/c3df14-321.json').read_text())
c3 = json.loads((R / 'out/handoff-0155/configs/c3.json').read_text())
def make(name, src, split=None, rev=False, trace=False):
    c = json.loads(json.dumps(src))
    assert int(c['args'][c['args'].index('--max-context') + 1]) >= 245760 and c['drafting'] == 'mtp'
    if split:
        c['layer_split'] = split
    if rev:
        c['gpu'] = [1, 0]
        c['gpu_order'] = 'as_given'
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    if trace:
        c['env']['STRATA_PIPELINE_DEBUG'] = '1'
        c['env']['STRATA_PIPELINE_TRACE'] = str(O / 'traces' / f'{name}.trace')
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, c['layer_split'], c['gpu'], c.get('gpu_order'), 'trace' if trace else '')
make('c3df14-32r1', base, '32', True)
make('c3df14-31r', base, '31', True)
make('c3df14-30r', base, '30', True)
make('c3df14-32r2', base, '32', True)
make('tr-c3df14-32', base, '32', False, True)
make('tr-c3df14-32r', base, '32', True, True)
make('q-c3df14-32', base, '32')
make('q-c3', c3)
