#!/usr/bin/env python3
"""Report 0160: c3df14 with layer split 32, 31, 30 (from report 0159's c3df14-32)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0160'
base = json.loads((R / 'out/handoff-0159/configs/c3df14-32.json').read_text())
for name, split in (('c3df14-321', '32'), ('c3df14-31', '31'), ('c3df14-30', '30'), ('c3df14-322', '32')):
    c = json.loads(json.dumps(base))
    assert int(c['args'][c['args'].index('--max-context') + 1]) >= 245760
    c['layer_split'] = split
    c['cwd'] = str(O / 'run-state' / name)
    c['log'] = str(O / 'run-state' / name / 'engine.log')
    c['env']['HSA_ENABLE_SDMA'] = '0'
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    print(name, split)
