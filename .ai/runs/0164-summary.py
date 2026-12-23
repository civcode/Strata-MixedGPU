#!/usr/bin/env python3
"""Report 0164: 0157-summary.py's figures, the draft and gate counts of the timed part, memory per process, comparisons.

    0164-summary.py OUT_DIR > summary-0164.md"""
import importlib.util, json, re, sys
from pathlib import Path
sp = importlib.util.spec_from_file_location('s0157', Path(__file__).with_name('0157-summary.py'))
s = importlib.util.module_from_spec(sp)
sp.loader.exec_module(s)
out = Path(sys.argv[1])
names = [n for n in (out / 'plan.txt').read_text().split() if (out / f'replay-{n}' / 'finished').exists()]


def counts(n):
    """Sums over the timed requests.  The engine writes a request's pipeline and decode-timing lines before its prompt
    line and its suffix line after it; request 1 is the warm-up and is left out."""
    k, c = 0, dict.fromkeys('win spec on undone gated gate_on gate_off acc off sfx_w sfx_acc sfx_off dw dT dtok dms hits look'.split(), 0)
    def add(keys, vals):
        for a, b in zip(keys.split(), vals):
            c[a] += float(b)
    for l in (out / f'replay-{n}' / 'run-state' / n / 'engine.log').read_text(errors='replace').splitlines():
        if m := re.search(r'strata serve: prompt \d+ tokens = .*drafts accepted (\d+) of (\d+)', l):
            k += 1
            if k > 1: add('acc off', m.groups())
        elif k == 0: continue
        elif m := re.search(r'strata pipeline: (\d+) windows in .*?: (\d+) speculative, (\d+) on the path, (\d+) rolled back, (\d+) below', l):
            add('win spec on undone gated', m.groups())
        elif m := re.search(r'guess gate: .*?, (\d+) drafted on for B, (\d+) stopped', l):
            add('gate_on gate_off', m.groups())
        elif m := re.search(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms', l):
            w = float(m[1]); add('dw dT dtok dms', (w, w * float(m[2]), w * float(m[3]), w * float(m[4])))
        elif k > 1 and (m := re.search(r'suffix drafts: (\d+) windows, (\d+) of (\d+)', l)):
            add('sfx_w sfx_acc sfx_off', m.groups())
        elif k > 1 and (m := re.search(r'decode expert cache hit rate: .*?\((\d+) hits / (\d+) lookups', l)):
            add('hits look', m.groups())
    return c


runs = {n: s.collect(out, n) for n in names}
for n in names:
    runs[n]['c'] = counts(n)
(out / 'figures.json').write_text(json.dumps(runs, indent=1))
print('## Starts\n\n' + s.start_table(runs))
print('## Replays\n\n' + s.replay_table(runs))
p = lambda a, b: f'{100 * a / b:.1f}%' if b else '-'
i = lambda x: f'{x:.0f}'
print('## Drafts and gate, timed part\n\n' + s.table(
    ['Run', 'Accepted, all', 'MTP drafts', 'Lookup drafts (windows)', 'Avg T', 'Tokens / window', 'ms / window', 'Expert hits', 'Windows',
     'Guessed B launched', 'on the path', 'rolled back', 'B below theta', 'Fresh chains: on for B / stopped at A'],
    [[n, f"{i(c['acc'])} of {i(c['off'])} = {p(c['acc'], c['off'])}", f"{i(c['off'] - c['sfx_off'])}: {p(c['acc'] - c['sfx_acc'], c['off'] - c['sfx_off'])}",
      f"{i(c['sfx_off'])}: {p(c['sfx_acc'], c['sfx_off'])} ({i(c['sfx_w'])})", *(f"{c[x] / c['dw']:.2f}" if c['dw'] else '-' for x in ('dT', 'dtok', 'dms')),
      p(c['hits'], c['look']), i(c['dw']), *(i(c[x]) if c['win'] else '-' for x in ('spec', 'on', 'undone', 'gated')),
      f"{i(c['gate_on'])} / {i(c['gate_off'])}"] for n, c in ((n, r['c']) for n, r in runs.items())]))
mem = {n: json.loads((out / f'replay-{n}' / 'memory.json').read_text()) for n in names}
K = ['Rss', 'Pss', 'Pss_Anon', 'Pss_File', 'Pss_Shmem', 'Shared_Clean', 'Shared_Dirty', 'Private_Clean', 'Private_Dirty', 'Locked', 'Swap']
print('## Memory after load, MiB\n\n' + s.table(['Run', 'Process', *K, 'MemAvailable', 'arena mapping: resident'],
      [[n, x['role'], *(x['rollup_kib'].get(k, 0) // 1024 for k in K), m['meminfo_kib']['MemAvailable'] // 1024,
        ', '.join(str(b['Rss'] // 1024) for b in x['big'] if b.get('Rss', 0) > 5 << 20) or '-']
       for n, m in mem.items() for x in sorted(m['procs'], key=lambda x: x['role'])]))
for n in names:
    log = (out / f'replay-{n}' / 'run-state' / n / 'engine.log').read_text(errors='replace')
    print(f'- {n}:', '; '.join(dict.fromkeys(re.findall(r'(spec=\d+ mtp_max=\d+)|(spec_min_p=[\d.]+)|(window stream priority -?\d+)|(the MTP drafter is [^\n]{0,60})|(expert arena: [^\n]*ranges registered \(\d+ MiB\))|(drafter on CUDA-?\d)', log)
          and [''.join(t) for t in re.findall(r'(spec=\d+ mtp_max=\d+)|(spec_min_p=[\d.]+)|(window stream priority -?\d+)|(the MTP drafter is [^\n]{0,60})|(expert arena: [^\n]*ranges registered \(\d+ MiB\))|(drafter on CUDA-?\d)', log)])))
print('\n## Cards, timed part\n\n' + s.card_table(runs))
if 'g4-2' in runs:
    keys = ('dec', 'ptps', 'think', 'tool')
    v = lambda n: {k: (runs[n][k] if k in ('dec', 'ptps') else runs[n][k][0]) for k in keys}
    ref = {n: v(n) for n in names}
    ref['g4 mean'] = {k: (ref['g4-1'][k] + ref['g4-2'][k]) / 2 for k in keys}
    pairs = [('g4-2', 'g4-1')] + [(x, 'g4 mean') for x in ('g4-m2', 'g4-m2-t02', 'g4-m2-noB', 'g4-m2-noprio', 'c3r-m2')] + \
            [(x, 'g4-m2') for x in ('g4-m2-t02', 'g4-m2-noB', 'g4-m2-noprio', 'c3r-m2')] + [('nv-m2', 'nv'), ('nv-m3', 'nv'), ('r1-m3', 'r1'), ('r1-m4', 'r1')] + \
            [(x, y) for x in ('g4 mean', 'g4-m2', 'g4-m2-t02', 'g4-m2-noB', 'g4-m2-noprio', 'c3r-m2') for y in ('nv', 'nv-m2', 'nv-m3')] + \
            [('g4 mean', x) for x in ('r1', 'r1-m3', 'r1-m4')]
    print('## Comparisons\n\n' + s.table(['Pair', 'Decode', 'Prompt', 'Thinking', 'Tool calls'],
          [[f'{x} vs {y}'] + [f'{s.pct(ref[y][k], ref[x][k]):+.1f}%' for k in keys] for x, y in pairs if x in ref and y in ref]))
print('## Events\n\n' + s.events(runs))
print('## At each start\n\n' + s.table(['Run', 'Card', 'Edge / junction / mem, or core C', 'W', 'Fan %'],
      [[n, s.CARDS[a[5:]], ' / '.join(f'{c[k]:g}' for k in ('edge', 'junction', 'mem', 'temp') if k in c), c['w'], c['fan_pct']]
       for n, cs in s.snaps(out).items() for a, c in cs.items() if a[5:] in s.CARDS]))
