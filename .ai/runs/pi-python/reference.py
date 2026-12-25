#!/usr/bin/env python3
"""The right figures for the agent task pi-python, computed from the files alone by docs/evaluation-rules.md, to check the agent's work.
It never gets this file.

    reference.py [DATA]          default: project/data beside this script"""
import csv, math, statistics as S, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'project/data'
STEP, EXPECTED = timedelta(minutes=10), 7 * 144

def utc(s, local):
    if not local:
        return datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')
    x = datetime.strptime(s, '%d.%m.%Y %H:%M')
    return x - timedelta(hours=2 if x >= datetime(2028, 3, 26, 3) else 1)

def num(s):
    try:
        return float(s.replace(',', '.'))
    except ValueError:
        return None

def pct(v, q):
    v = sorted(v); k = (len(v) - 1) * q; i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)

def room(l):
    raw = list(csv.reader(open(D / f"readings-{l['logger']}.csv", encoding='utf-8'), delimiter=';' if l['clock'] == 'local' else ','))[1:]
    r = [(utc(x[0], l['clock'] == 'local'), num(x[1]), num(x[2]), num(x[3])) for x in raw]
    f = {'lines': len(r), 'errors': sum(x[1] is None or x[1] == 85 for x in r), 'out of order': sum(b[0] < a[0] for a, b in zip(r, r[1:]))}
    f['duplicates'] = len(r) - len(set(r))
    r = sorted(set(r), key=lambda x: x[0])
    assert len({x[0] for x in r}) == len(r)
    v = [(t, x) for t, x, *_ in r if x is not None and x != 85]
    unit = l['unit']
    if unit == 'F':                                                # the jump after which the logger writes Celsius
        k = next((i for i in range(1, len(v)) if abs(v[i][1] - v[i - 1][1]) > 20), len(v))
        f['unit changes at'] = v[k][0] if k < len(v) else None
        v = [(t, (x - 32) * 5 / 9 if i < k else x) for i, (t, x) in enumerate(v)]
    f['gaps'] = [(a, b) for (a, _), (b, _) in zip(v, v[1:]) if b - a > timedelta(minutes=15)]
    frozen, i = set(), 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and round(v[j + 1][1], 2) == round(v[i][1], 2): j += 1
        if v[j][0] - v[i][0] + STEP >= timedelta(hours=3):
            frozen |= set(range(i, j + 1)); f['frozen'] = (v[i][0], v[j][0], j - i + 1)
        i = j + 1
    v = [x for i, x in enumerate(v) if i not in frozen]
    y = [x for _, x in v]
    f.update({'valid': len(y), 'coverage %': 100 * len(y) / EXPECTED, 'min': min(y), 'max': max(y), 'mean': S.mean(y), 'median': S.median(y), 'sd': S.stdev(y),
              'p5': pct(y, .05), 'p95': pct(y, .95)})
    dh = 83144 / 8.3144
    f['MKT'] = dh / -math.log(S.mean(math.exp(-dh / (x + 273.15)) for x in y)) - 273.15
    f['battery, lowest'] = min(x[3] for x in r)
    if l['limit_low']:
        lo, hi = float(l['limit_low']), float(l['limit_high'])
        off = [(t, max(lo - x, x - hi, 0)) for t, x in v]
        f['short'] = 0; f['excursions'] = []
        for q in runs_of(off):
            n = len(q) * 10
            if n <= 30: f['short'] += 1; continue
            top = max(d for _, d in q)
            sev = 'critical' if n > 120 or top > 5 else 'minor' if n <= 60 and top <= 2 else 'major'
            f['excursions'].append((q[0][0], q[-1][0], n, round(top, 2), round(sum(d for _, d in q) * 10, 1), sev))
    return f

def runs_of(off):
    out, cur = [], []
    for t, d in off:
        if d == 0:
            if cur: out.append(cur)
            cur = []
        elif cur and t - cur[-1][0] > timedelta(minutes=30):       # at most 20 minutes missing between two readings
            out.append(cur); cur = [(t, d)]
        else:
            cur.append((t, d))
    return out + ([cur] if cur else [])

for l in csv.DictReader(open(D / 'loggers.csv', encoding='utf-8')):
    print(f"\n{l['logger']} {l['room']}")
    for k, v in room(l).items():
        show = lambda x: x.strftime('%d %H:%M') if isinstance(x, datetime) else f'{x:.2f}' if isinstance(x, float) else '; '.join(map(show, x)) if isinstance(x, (list, tuple)) else str(x)
        print(f'  {k}: {show(v)}')
use, last = defaultdict(float), {}
for r in csv.DictReader(open(D / 'energy.csv', encoding='utf-8')):
    x = float(r['meter_kwh'])
    if r['room'] in last: use[r['room']] += (x - last[r['room']]) % 100000
    last[r['room']] = x
print('\nenergy of the week, kWh:', {k: round(v, 1) for k, v in use.items()})
doors = list(csv.DictReader(open(D / 'doors.csv', encoding='utf-8')))
print('door openings:', dict(Counter(d['room'] for d in doors)), '| never closed:', [(d['room'], d['opened']) for d in doors if not d['closed']])
