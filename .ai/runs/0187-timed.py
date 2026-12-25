#!/usr/bin/env python3
"""Report 0187: the test window (the one J/tok uses) of reports 0186 and 0187: sound, cards, VRAM, pauses, memory, engine events.  Numbers only."""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import system_probe as sp

runs = {'documents': ('handoff-0186', 'documents'), 'python': ('handoff-0187', 'python'), 'web': ('handoff-0187', 'web')}
data = {}
for k, (h, n) in runs.items():
    d = R / 'out' / h / f'pi-{n}'
    path = d / f'system-{n}.jsonl'
    test, (_, rows) = sp.test_of(path), sp.load(path)
    data[k] = d, n, test, rows, [r for r in rows if test['t0'] <= r['t'] <= test['t1']]

order = lambda name: 0 if ':03:00' in name else 1 if ':07:00' in name else 2
print('| run | timed s | median dB(A) | L90 | loudest | 03:00 W, fan avg/peak %, hottest C | 07:00 | 4070 |\n|---|' + '---:|' * 7)
for k, (d, n, test, rows, sel) in data.items():
    s, cells = sp.sound_stats(sel), []
    for card in sorted({g['name'] for r in sel for g in r['gpu']}, key=order):
        g = [x for r in sel for x in r['gpu'] if x['name'] == card]
        if max(x.get('vram_mib') or 0 for x in g) >= sp.IN_USE_MIB:
            fan = [x['fan_pct'] for x in g if x.get('fan_pct') is not None]
            cells.append(f"{sp.avg(x.get('w') for x in g)}, {sp.avg(fan)}/{max(fan)}, {max(x.get('junction') or x.get('temp') or 0 for x in g):.0f}")
    print(f"| {k} | {test['t1'] - test['t0']:.0f} | {s['median']} | {s['l90']} | {s['peak']} | " + ' | '.join(cells) + ' |')

print('\n| VRAM MiB in the test, average / peak | 03:00 | 07:00 | 4070 |\n|---|---:|---:|---:|')
for k, (d, n, test, rows, sel) in data.items():
    cells = []
    for card in sorted({g['name'] for r in sel for g in r['gpu']}, key=order):
        v = [x['vram_mib'] for r in sel for x in r['gpu'] if x['name'] == card and x.get('vram_mib') is not None]
        if max(v) >= sp.IN_USE_MIB:
            cells.append(f'{sum(v) / len(v):,.0f} / {max(v):,.0f}')
    print(f'| {k} | ' + ' | '.join(cells) + ' |')

print('\n| run | pauses n / s | non-finite | window failures | link errors | thinking budget reached | min MemAvailable MiB |\n|---|' + '---:|' * 6)
for k, (d, n, test, rows, sel) in data.items():
    engine = (d / f'run-state/{n}/engine.log').read_text(errors='replace')
    both = engine + (d / f'results/{n}-server.log').read_text(errors='replace')
    p = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', engine)]
    count = lambda pattern: len(re.findall(pattern, both, re.I))
    print(f"| {k} | {len(p)} / {sum(p) / 1000:.2f} | {count('non-finite')} | {count('window never finished')} | {count('front link:|link error')} | "
          f"{count('thinking budget reached')} | {min(r['mem']['available'] for r in rows):,.0f} |")
