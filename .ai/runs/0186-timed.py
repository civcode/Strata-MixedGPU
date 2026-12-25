#!/usr/bin/env python3
"""Report 0186: sound and cards in the test window (the one J/tok uses), this run beside report 0183's live sessions.  Numbers only."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import system_probe as sp

runs = {f'C++ {i}': R / f'out/handoff-0183/pi-live-{i}/system-live-{i}.jsonl' for i in '123'}
runs['documents'] = R / 'out/handoff-0186/pi-documents/system-documents.jsonl'
print('| run | timed s | median dB(A) | L90 | loudest | 03:00 W, fan avg/peak %, hottest C | 07:00 | 4070 |\n|---|' + '---:|' * 7)
for name, path in runs.items():
    test, (_, rows) = sp.test_of(path), sp.load(path)
    sel = [r for r in rows if test['t0'] <= r['t'] <= test['t1']]
    s = sp.sound_stats(sel)
    cards = {}
    for card in {g['name'] for r in sel for g in r['gpu']}:
        g = [x for r in sel for x in r['gpu'] if x['name'] == card]
        if max(x.get('vram_mib') or 0 for x in g) >= sp.IN_USE_MIB:
            fan = [x['fan_pct'] for x in g if x.get('fan_pct') is not None]
            key = 0 if ':03:00' in card else 1 if ':07:00' in card else 2
            cards[key] = f"{sp.avg(x.get('w') for x in g)}, {sp.avg(fan)}/{max(fan)}, {max(x.get('junction') or x.get('temp') or 0 for x in g):.0f}"
    print(f"| {name} | {test['t1'] - test['t0']:.0f} | {s['median']} | {s['l90']} | {s['peak']} | " + ' | '.join(cards[k] for k in sorted(cards)) + ' |')
