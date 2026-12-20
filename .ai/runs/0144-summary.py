#!/usr/bin/env python3
"""Summarize report 0144's bench_set outputs (split timing, quick bench, resources). Tokens: 0144-tokens.py."""
import collections
import json
from pathlib import Path
import re
from statistics import median
import sys

root = Path(sys.argv[1])


def rates(n):
    p, = (root/n/'results'/n).glob('*/results.json')
    r = json.loads(p.read_text())['results']
    assert not r['failures']
    return [r['prompts'][k]['prompt_tps']['median'] for k in ('4K', '16K', '32K')] + [
        r['chat']['decode_tps']['median'], r['agent']['turn_decode_tps']['median']]


def timing(n):
    log = (root/n/'run-state'/n/'engine.log').read_text(errors='replace')
    requests = re.split(r'^strata decode timing: ', log, flags=re.M)[1:]
    replays = 9 if (root/n/'tokens.jsonl').exists() else 0
    suite = requests[len(requests) - 12 - replays:len(requests) - replays]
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
        pats = [('hip', r'stage 0 GPU ([\d.]+) ms \((\d+)\)'),
                ('ready', r'ready word ([\d.]+) ms ' + ('' if serial else 'per window ') + r'\((\d+)\)'),
                ('cuda kept', r'; GPU ([\d.]+) ms \((\d+)\)' if serial else r'; GPU ([\d.]+) ms for the (\d+) kept'),
                ('chain GPU (4070)', r'chain GPU ([\d.]+) ms \((\d+)\)'),
                ('MtpDraft (front)', r'the MtpDraft call ([\d.]+) ms \((\d+)\)')]
        if serial:
            pats.append(('commit', r'link commit ([\d.]+) ms \((\d+)\)'))
            m = re.search(r'\+ draft ([\d.]+)', req)
            if m:
                add('draft (host view)', m.group(1), num)
        else:
            pats.append(('cuda undone', r'kept, ([\d.]+) ms for the (\d+) a wrong'))
        for k, pat in pats:
            m = re.search(pat, req)
            if m:
                add(k, *m.groups())
        for k, op in [('PlCommit', 'PlCommit'), ('PlUndo', 'PlUndo'), ('PlRun', 'PlRun'), ('rows copy', 'drafter window rows to shared memory'),
                      ('MtpChain', 'MtpChain'), ('MtpDraft', 'MtpDraft'), ('chain launch->last output', 'chain launch to its last output')]:
            for cnt, val in re.findall(re.escape(op) + r' (\d+) x ([\d.]+) ms', req):
                add(k, val, cnt)
    out = {k: round(sums[k]/v, 3) for k, v in counts.items() if v}
    print(n, out, 'ms/token', round(sums['wall']/sums['tokens'], 3))


for p in sorted(root.glob('*-trace/finished')):
    timing(p.parent.name)
modes = ('pipe', 'pipe-fd')
if all((root/(m+'-r3')/'finished').exists() for m in modes):
    s0143 = Path(str(root).replace('0144', '0143'))
    for m in modes:
        samples = list(zip(*(rates(m+s) for s in ('', '-r2', '-r3'))))
        print(m, [(median(x), min(x), max(x)) for x in samples])
    a = list(zip(*(rates('pipe'+s) for s in ('', '-r2', '-r3'))))
    b = list(zip(*(rates('pipe-fd'+s) for s in ('', '-r2', '-r3'))))
    print('pipe-fd vs pipe %', [(round(100*(median(y)/median(x)-1), 1), min(y) > max(x) or max(y) < min(x)) for x, y in zip(a, b)])
    if (s0143/'serial-r3'/'finished').exists():
        global_root = root
        sr = [json.loads(next((s0143/n/'results'/n).glob('*/results.json')).read_text())['results'] for n in ('serial', 'serial-r2', 'serial-r3')]
        ser = list(zip(*([r['prompts'][k]['prompt_tps']['median'] for k in ('4K', '16K', '32K')] + [r['chat']['decode_tps']['median'], r['agent']['turn_decode_tps']['median']] for r in sr)))
        for name, x in (('pipe', a), ('pipe-fd', b)):
            print(name, 'vs 0143 serial %', [(round(100*(median(y)/median(s)-1), 1), min(y) > max(s) or max(y) < min(s)) for s, y in zip(ser, x)])
for p in sorted(root.glob('*/finished')):
    d = p.parent
    log = (d/'run-state'/d.name/'engine.log').read_text(errors='replace')
    rows = [json.loads(s) for s in (d/('system-'+d.name+'.jsonl')).read_text().splitlines()]
    samples = [r for r in rows if 'gpu' in r and 'mem' in r]
    vram = [round(max(g['vram_mib'] for r in samples for g in r['gpu'] if g['name'].startswith(kind) and g.get('vram_mib') is not None)) for kind in ('amd:', 'nvidia:')]
    pauses = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', log)]
    bad = len(re.findall(r'non-finite|never finished|pipelined decode:|drafter chain failed', log))
    print(d.name, 'VRAM AMD/NV', vram, 'slots', re.findall(r'expert cache (\d+) slots', log), 'pauses', len(pauses), max(pauses, default=0),
          'errors', bad, 'available/swap', min(r['mem']['available'] for r in samples), max(r['mem']['swap_used'] for r in samples))
