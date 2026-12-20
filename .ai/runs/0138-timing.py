#!/usr/bin/env python3
"""Summarize request-level timing lines from handoff 0138's fixed quick suite.

The suite issues four warmup requests, three chat requests, two prompt probes,
six agent requests, then one 32K prompt probe. Mixed-split window counts can
include prompt checkpoint windows; preserve and report their own denominators.
"""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[2] / 'out/handoff-0138/quick'
number = r'([0-9]+(?:\.[0-9]+)?)'
dec = re.compile(r'strata decode timing: (\d+) windows, avg T ' + number + r', ' + number +
                 r' tokens/window, ' + number + r' ms/window = adapt wait ' + number + r' \+ verify ' + number +
                 r'.*?\+ commit/emit ' + number + r' \+ draft ' + number + r' \+ adapt join ' + number + r' \+ other ' + number)
mixed = re.compile(r'per window since the last report: (\d+) windows; link run ' + number + r' ms, link commit ' + number +
                   r' ms \((\d+)\), first local stage.s wait for the front stage.s ready word ' + number + r' ms \((\d+)\); (.*)')
stages = re.compile(r'stage (\d+) GPU ' + number + r' ms \((\d+)\)')
front = re.compile(r'front stage timing .*per window since the last request(?: \(at the link.s end\))?: (\d+) windows; GPU ' + number + r' ms \((\d+)\)')

for name in ['ser', 'pl', 'ser-w4', 'pl-w4']:
    records = []
    for line in (root / name / 'run-state' / name / 'engine.log').read_text().splitlines():
        d = dec.search(line)
        if d:
            vals = list(map(float, d.groups()))
            records.append({'n': vals[0], 'tokens': vals[2], 'total': vals[3], 'adapt': vals[4], 'verify': vals[5],
                            'commit': vals[6], 'draft': vals[7], 'join': vals[8], 'other': vals[9]})
        if not records:
            continue
        m = mixed.search(line)
        if m:
            n, link, lc, lcn, wait, wn, rest = m.groups()
            records[-1]['mixed'] = (int(n), float(link), float(lc), int(lcn), float(wait), int(wn),
                                    [(int(i), float(v), int(c)) for i,v,c in stages.findall(rest)])
        f = front.search(line)
        if f:
            records[-1]['front'] = (int(f.group(3)), float(f.group(2)))
    assert len(records) == 16, (name, len(records))
    for part, subset in [('chat', records[4:7]), ('agent', records[9:15])]:
        n = sum(r['n'] for r in subset)
        def avg(k): return sum(r[k] * r['n'] for r in subset) / n
        def mixavg(which, value):
            samples = [value(r['mixed']) for r in subset if 'mixed' in r]
            count = sum(c for c, v in samples)
            return (sum(c*v for c,v in samples)/count if count else 0, count)
        frontn = sum(r['front'][0] for r in subset if 'front' in r)
        frontms = sum(r['front'][0]*r['front'][1] for r in subset if 'front' in r) / frontn
        link = mixavg('link', lambda x:(x[0],x[1])); wait = mixavg('wait', lambda x:(x[5],x[4]))
        local = []
        for i in range(2 if name.startswith('pl') else 1):
            local.append(mixavg('stage', lambda x: next(((c,v) for j,v,c in x[6] if j == i), (0,0))))
        print(name, part, 'decode_windows', int(n), 'tok/w', round(avg('tokens'),3), 'total', round(avg('total'),3),
              'verify', round(avg('verify'),3), 'draft', round(avg('draft'),3), 'commit', round(avg('commit'),3),
              'adaptwait+join+other', round(avg('adapt')+avg('join')+avg('other'),3),
              'front', (round(frontms,3),frontn), 'link', (round(link[0],3),link[1]),
              'ready', (round(wait[0],3),wait[1]), 'local', [(round(v,3),c) for v,c in local])
