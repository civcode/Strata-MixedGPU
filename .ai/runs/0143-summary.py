#!/usr/bin/env python3
"""Summarize report 0143's bench_set outputs. Use 0142-analyze.py for token comparisons."""
import collections
import json
from pathlib import Path
import re
from statistics import median
import sys

root = Path(sys.argv[1])
modes = ('serial', 'pipe', 'force')


def rates(n):
    p, = (root/n/'results'/n).glob('*/results.json')
    r = json.loads(p.read_text())['results']
    assert not r['failures']
    return [r['prompts'][k]['prompt_tps']['median'] for k in ('4K', '16K', '32K')] + [
        r['chat']['decode_tps']['median'], r['agent']['turn_decode_tps']['median']]


def timing(n):
    log = (root/n/'run-state'/n/'engine.log').read_text(errors='replace')
    # End with nine token replays. In the speed suite: 3 chat, 2 prompt, 6 agent, 1 long prompt.
    # Startup probes may vary. Each request's split report follows its decode line.
    requests = re.split(r'^strata decode timing: ', log, flags=re.M)[1:]
    suite = requests[-21:-9]
    assert len(suite) == 12
    sums, counts = collections.Counter(), collections.Counter()
    def add(key, val, num):
        sums[key] += float(val)*int(num)
        counts[key] += int(num)
    serial = n.startswith('serial')
    for req in suite[:3] + suite[6:11]:
        num, tok, ms = re.match(r'(\d+) windows, avg T [\d.]+, ([\d.]+) tokens/window, ([\d.]+) ms/window', req).groups()
        add('wall', ms, num)
        add('tokens', tok, num)
        for k, pat in [('hip', r'stage 0 GPU ([\d.]+) ms \((\d+)\)'),
                       ('ready', r'ready word ([\d.]+) ms '+('' if serial else 'per window ')+r'\((\d+)\)'),
                       ('kept', r'; GPU ([\d.]+) ms \((\d+)\)' if serial else r'; GPU ([\d.]+) ms for the (\d+) kept')]:
            add(k, *re.search(pat, req).groups())
        if serial:
            add('commit', *re.search(r'link commit ([\d.]+) ms \((\d+)\)', req).groups())
        else:
            add('undone', *re.search(r'kept, ([\d.]+) ms for the (\d+) a wrong', req).groups())
            for k, op in [('commit', 'PlCommit'), ('undo', 'PlUndo'), ('run', 'PlRun')]:
                for num, val in re.findall(op+r' (\d+) x ([\d.]+) ms', req):
                    add(k, val, num)
    print(n, {k:round(sums[k]/v, 3) for k,v in counts.items() if v}, 'ms/token', round(sums['wall']/sums['tokens'], 3))


for mode in modes:
    if (root/(mode+'-trace')/'finished').exists():
        timing(mode+'-trace')
if all((root/(m+'-r3')/'finished').exists() for m in modes):
    for m in modes:
        samples = list(zip(*(rates(m+s) for s in ('', '-r2', '-r3'))))
        if m == 'serial':
            base = samples
        print(m, [(median(x), min(x), max(x), round(100*(median(x)/median(b)-1), 1),
                   min(x)>max(b) or max(x)<min(b)) for x,b in zip(samples,base)])
for p in sorted(root.glob('*/finished')):
    d = p.parent
    log = (d/'run-state'/d.name/'engine.log').read_text(errors='replace')
    rows = [json.loads(s) for s in (d/('system-'+d.name+'.jsonl')).read_text().splitlines()]
    samples = [r for r in rows if 'gpu' in r and 'mem' in r]
    vram = [round(max(g['vram_mib'] for r in samples for g in r['gpu'] if g['name'].startswith(kind) and g.get('vram_mib') is not None)) for kind in ('amd:', 'nvidia:')]
    pauses = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', log)]
    print(d.name, 'VRAM AMD/NV', vram, 'slots', re.findall(r'expert cache (\d+) slots', log), 'pauses', pauses,
          'available/swap', min(r['mem']['available'] for r in samples), max(r['mem']['swap_used'] for r in samples))
