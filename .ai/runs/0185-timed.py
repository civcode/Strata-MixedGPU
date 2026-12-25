#!/usr/bin/env python3
"""Report 0185: per request against live, and the timed part of each run (the window J/tok uses): sound, cards, pauses, memory.  Numbers only."""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import replay_session as rs, system_probe as sp
runs = {f'live-{i}': (R / f'out/handoff-0183/pi-live-{i}', f'live-{i}') for i in '123'}
runs.update({f'real-{i}': (R / f'out/handoff-0185/replay-real-{i}', f'real-{i}') for i in '123'})

print('| session | new tokens live / replay | reading s live / replay | prompt mismatches | answers over 2x recorded |\n|---|---|---|---:|---:|')
for i in '123':
    (f,) = (R / f'out/handoff-0183/recordings/live-{i}').glob('session-*.jsonl')
    live = {r['seq']: r['timings'] for r in rs.load(f) if (r.get('timings') or {}).get('predicted_ms')}
    d, n = runs[f'real-{i}']
    q = [r for r in map(json.loads, open(d / f'results/{n}/replay/requests.jsonl')) if r['seq'] in live]
    a, b = sum(t['prompt_n'] for t in live.values()), sum(r['prompt_n'] for r in q)
    s, t = sum(x['prompt_ms'] for x in live.values()) / 1000, sum(r['prompt_ms'] for r in q) / 1000
    print(f"| {i} | {a:,} / {b:,} ({100 * (b / a - 1):+.1f}%) | {s:.1f} / {t:.1f} ({100 * (t / s - 1):+.1f}%) | "
          f"{sum(r.get('prompt_matches') is False for r in q)} | {sum(r['predicted_n'] > 2 * live[r['seq']]['predicted_n'] for r in q)} |")

print('\n| run | timed s | median dB(A) | L90 | loudest | 03:00 W, fan avg/peak %, hottest C | 07:00 | 4070 | min MemAvailable MiB | pauses n / s | non-finite, window, link |\n|---|' + '---:|' * 10)
for k, (d, n) in runs.items():
    path = d / f'system-{n}.jsonl'
    test, (_, rows) = sp.test_of(path), sp.load(path)
    sel = [r for r in rows if test['t0'] <= r['t'] <= test['t1'] and not any(x <= r['t'] <= y for x, y in test['skip'])]
    snd = sp.sound_stats(sel)
    cards = []
    for name in sorted({g['name'] for r in sel for g in r['gpu']}):
        g = [x for r in sel for x in r['gpu'] if x['name'] == name]
        if max(x.get('vram_mib') or 0 for x in g) < sp.IN_USE_MIB:
            continue
        hot = max(x.get('junction') or x.get('temp') or 0 for x in g)
        fan = [x['fan_pct'] for x in g if x.get('fan_pct') is not None]
        cards.append((0 if ':03:00' in name else 1 if ':07:00' in name else 2, f"{sp.avg(x.get('w') for x in g)}, {sp.avg(fan)}/{max(fan)}, {hot:.0f}"))
    log = (d / f'run-state/{n}/engine.log').read_text(errors='replace') + (d / f'results/{n}-server.log').read_text(errors='replace')
    engine = (d / f'run-state/{n}/engine.log').read_text(errors='replace')
    pauses = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', engine)]
    bad = [len(re.findall(p, log, re.I)) for p in ('non-finite', 'window never finished', 'front link:|link error')]
    mem = min(r['mem'].get('available', 0) for r in rows) if 'available' in rows[0]['mem'] else None
    print(f"| {k} | {sum(r['dt'] for r in sel):.0f} | {snd['median']} | {snd['l90']} | {snd['peak']} | " + ' | '.join(c for _, c in sorted(cards)) +
          f" | {mem} | {len(pauses)} / {sum(pauses) / 1000:.2f} | {bad[0]}, {bad[1]}, {bad[2]} |")
    if mem is None:
        print('mem keys', list(rows[0]['mem']))
