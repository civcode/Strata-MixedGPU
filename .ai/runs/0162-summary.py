#!/usr/bin/env python3
"""Report 0162: the settled configurations on one slice, from 0157-summary.py's figures.   0162-summary.py OUT_DIR"""
import importlib.util, json, re, sys
from pathlib import Path
sp = importlib.util.spec_from_file_location('s0157', Path(__file__).with_name('0157-summary.py'))
s = importlib.util.module_from_spec(sp)
sp.loader.exec_module(s)

out = Path(sys.argv[1])
runs = {n: s.collect(out, n) for n in (out / 'plan.txt').read_text().split() if (out / f'replay-{n}' / 'finished').exists()}


def cpu_share(n):
    """Host time in CPU experts as a share of the decode window, weighted over the decode-timing lines."""
    log = (out / f'replay-{n}' / 'run-state' / n / 'engine.log').read_text(errors='replace')
    w = [(int(a), float(b), float(c)) for a, b, c in
         re.findall(r'decode timing: (\d+) windows,.*?([\d.]+) ms/window.*?\bCPU ([\d.]+)', log)]
    t = sum(a * b for a, b, _ in w)
    return round(100 * sum(a * c for a, _, c in w) / t, 1) if t else None


for n in runs:
    runs[n]['cpu_share'] = cpu_share(n)
(out / 'figures.json').write_text(json.dumps(runs, indent=1))
print('## Starts\n\n' + s.start_table(runs))
print('## Replays\n\n' + s.replay_table(runs))
g = lambda x: f'{x / 1024:.1f}'
print('## RAM, CPU, power\n\n' + s.table(
    ['Run', 'MemAvailable min GB', 'Used avg / peak GB', 'PSS peak GB', 'RSS peak GB', 'Swap peak MiB', 'CPU % avg / peak', 'CPU W',
     'CPU experts, share of the window %', 'Cards W: 4070 / 03 / 07', 'Cards W', 'J/token', 'VRAM peak GB: 4070 / 03 / 07'],
    [[n, g(r['mem_min']), f"{g(r['used'][0])} / {g(r['used'][1])}", g(r['pss']), g(r['rss']), r['swap'], f"{r['cpu'][0]} / {r['cpu'][1]}",
      r['cpu_w'], r['cpu_share'], ' / '.join(f"{r['cards'][a]['w']:.0f}" for a in ('04:00.0', '03:00.0', '07:00.0')), r['cards_w'], r['j_token'],
      ' / '.join(g(r['cards'][a]['vram']) for a in ('04:00.0', '03:00.0', '07:00.0'))] for n, r in runs.items()]))
print('## Fans\n\n' + s.table(['Run', 'Card', 'Fan % avg / peak', 'Histogram (5-point bands)'],
      [[n, s.CARDS[a], f"{c['fan']} / {c['fan_peak']}", ', '.join(f'{k}-{k + 5}: {v:.0f}%' for k, v in c['hist'].items() if v >= 1)]
       for n, r in runs.items() for a, c in r['cards'].items() if c['busy'] > 1.5]))
print('## Cards\n\n' + s.card_table(runs))
nv = [runs[n] for n in ('nv1', 'nv2') if n in runs]
if len(nv) == 2:
    ref = {'nv mean': {k: sum(x[k] for x in nv) / 2 for k in ('dec', 'ptps')}, **runs}
    ph = lambda r, k: r[k][0]
    mean_ph = {k: sum(x[k][0] for x in nv) / 2 for k in ('think', 'tool')}
    rows = []
    for x, y in [('nv2', 'nv1'), ('g4', 'nv mean'), ('g4', 'r1'), ('g4-32', 'nv mean'), ('g4-32', 'r1'), ('g4-32', 'g4'), ('r1', 'nv mean'),
                 ('2x', 'r1'), ('c3-34', '2x'), ('c3-34', 'r1'), ('c3df14-32', '2x'), ('c3df14-32', 'r1'), ('c3df14-32', 'c3-34')]:
        p = lambda k: (mean_ph[k] if y == 'nv mean' else ref[y][k][0])
        rows.append([f'{x} vs {y}'] + [f'{s.pct(b, a):+.1f}%' for a, b in ((ref[x]['dec'], ref[y]['dec']), (ref[x]['ptps'], ref[y]['ptps']),
                    (ref[x]['think'][0], p('think')), (ref[x]['tool'][0], p('tool')))])
    print('## Comparisons\n\n' + s.table(['Pair', 'Decode', 'Prompt', 'Thinking', 'Tool calls'], rows))
print('## Events\n\n' + s.events(runs))
print('## At each start\n\n' + s.table(['Run', 'Card', 'Edge / junction / mem, or core C', 'W', 'Fan %', 'RPM'],
      [[n, s.CARDS[a[5:]], ' / '.join(f'{c[k]:g}' for k in ('edge', 'junction', 'mem', 'temp') if k in c), c['w'], c['fan_pct'], c.get('fan_rpm')]
       for n, cs in s.snaps(out).items() for a, c in cs.items() if a[5:] in s.CARDS]))
