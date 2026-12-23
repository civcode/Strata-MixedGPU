#!/usr/bin/env python3
"""Report 0166: where a serial window's time goes, from the engine's decode-timing lines of the timed part (weighted by
windows).   0166-window-time.py ENGINE_LOG..."""
import re, sys
from pathlib import Path
KEYS = ['ms/window', 'adapt wait', 'verify', 'GPU-reach wait', 'per-layer host', 'draft', 'adapt join']
print('| Run | Windows | avg T | tokens | ' + ' | '.join(KEYS) + ' |\n|' + '---|' * (len(KEYS) + 4))
for f in sys.argv[1:]:
    k, w, s = 0, 0, dict.fromkeys(['T', 'tok', *KEYS], 0.0)
    for l in Path(f).read_text(errors='replace').splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l):
            k += 1
        m = re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = (.*)', l)
        if k and m:                       # request 1 is the warm-up: its timing line comes before its prompt line
            n = int(m[1]); w += n
            s['T'] += n * float(m[2]); s['tok'] += n * float(m[3]); s['ms/window'] += n * float(m[4])
            for x in KEYS[1:]:
                v = re.search(r'\b' + x + r' ([\d.]+)', m[5])
                s[x] += n * float(v[1]) if v else 0
    print(f"| {Path(f).parent.name} | {w} | " + ' | '.join(f'{v / w:.2f}' for v in s.values()) + ' |')
