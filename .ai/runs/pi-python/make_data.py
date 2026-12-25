#!/usr/bin/env python3
"""Makes the invented measurements of the agent task pi-python: one week of a cold store, 20 to 26 March 2028, always the same.
The errors in the data are put in on purpose; key.md names them.

    make_data.py [FOLDER]        default: project/data beside this script"""
import csv, math, random, sys
from datetime import datetime, timedelta
from pathlib import Path
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'project/data'
out.mkdir(parents=True, exist_ok=True)
START, DAYS, STEP = datetime(2028, 3, 20), 7, 10
N = DAYS * 24 * 60 // STEP
T = [START + timedelta(minutes=STEP * i) for i in range(N)]
at = lambda d, h, m=0: ((d - 20) * 1440 + h * 60 + m) // STEP          # index of a time (UTC)
LOGGERS = [('L01', 'Freezer A', 'freezer', -26, -18, 'C', 'UTC'), ('L02', 'Freezer B', 'freezer', -26, -18, 'C', 'UTC'),
           ('L03', 'Chill room', 'chill', 2, 7, 'C', 'local'), ('L04', 'Dairy', 'chill', 2, 6, 'F', 'UTC'),
           ('L05', 'Ripening room', 'ripening', 12, 15, 'C', 'UTC'), ('L06', 'Loading dock', 'ambient', '', '', 'C', 'UTC')]
BASE = {'L01': (-22, .25, 82), 'L02': (-21.5, .25, 80), 'L03': (4.4, .2, 88), 'L04': (4.0, .2, 86), 'L05': (13.4, .15, 92)}

def series(name, rng):
    t, h = [], []
    for i, x in enumerate(T):
        day = math.sin((x.hour + x.minute / 60 - 9) / 24 * 2 * math.pi)
        if name == 'L06':
            t.append(8 + 5 * day + .35 * (x.day - 20) + rng.gauss(0, .3)); h.append(68 - 14 * day + rng.gauss(0, 1.5))
        else:
            b, s, hum = BASE[name]
            t.append(b + .3 * day + rng.gauss(0, s)); h.append(hum + rng.gauss(0, 1.2))
    if name in ('L01', 'L02'):                                      # defrosting every 8 hours: 20 minutes warm, no alarm
        for i in range(0, N, 48):
            k = i + (6 if name == 'L01' else 21)
            t[k], t[k + 1] = -16.2 + rng.gauss(0, .2), -16.9 + rng.gauss(0, .2)
    return t, h

def rise(t, start, n, top):                                         # a slow rise above the limit and back
    for k in range(n):
        t[start + k] = top[0] + (top[1] - top[0]) * math.sin(math.pi * (k + .5) / n)

rows = {}
for name, *_ in LOGGERS:
    rng = random.Random('cold store ' + name)
    t, h = series(name, rng)
    if name == 'L01': rise(t, at(23, 1, 30), 14, (-17.4, -11.8))    # 23 March 01:30 to 03:50, 14 readings: compressor failure
    if name == 'L03': rise(t, at(24, 12, 0), 5, (7.4, 9.1))         # 24 March 12:00 to 12:50 UTC, 5 readings
    if name == 'L04': rise(t, at(21, 9, 0), 3, (6.3, 6.9))          # 30 minutes only: not longer than 30, no excursion
    r = [[T[i], t[i], h[i], 3.62 - .00012 * i] for i in range(N)]
    if name == 'L05':
        for i in range(at(22, 20), at(23, 5)): r[i][1] = 13.52      # 9 hours the same value
        for i in (200, 201, 455, 690): r[i][1] = 'ERR'
    if name == 'L04':
        for i in range(N): r[i][3] = 3.31 - .00045 * i              # falls under 2.90 V
    rows[name] = r

def f(x, d): return x if isinstance(x, str) else f'{x:.{d}f}'
for name, room, kind, lo, hi, unit, clock in LOGGERS:
    lines = []
    for i, (x, t, h, b) in enumerate(rows[name]):
        if name == 'L02' and at(22, 14, 20) <= i < at(22, 18): continue           # 22 readings missing
        if name == 'L02' and i in (150, 151, 610, 903): t = 85.0                  # the sensor's start value
        if name == 'L04' and i < at(24, 10): t = t * 9 / 5 + 32                   # Fahrenheit until the update on 24 March 10:00
        if name == 'L03': x += timedelta(hours=1 if x < datetime(2028, 3, 26, 1) else 2)
        ts = x.strftime('%d.%m.%Y %H:%M') if name == 'L03' else x.strftime('%Y-%m-%dT%H:%M:%SZ')
        v = [ts, f(t, 2), f(h, 1), f(b, 3)]
        lines.append([s.replace('.', ',') if name == 'L03' and k else s for k, s in enumerate(v)])
    if name == 'L06':
        lines[300:300] = [list(x) for x in lines[288:300]]                        # 12 readings twice
        lines[700:730], lines[730:760] = lines[730:760], lines[700:730]           # two blocks in the wrong order
        lines[800][1] = ''; lines[801][1] = ''
    with open(out / f'readings-{name}.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, delimiter=';' if name == 'L03' else ',', lineterminator='\n')
        w.writerow(['time', 'temperature', 'humidity', 'battery']); w.writerows(lines)
with open(out / 'loggers.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh, lineterminator='\n')
    w.writerow(['logger', 'room', 'kind', 'limit_low', 'limit_high', 'unit', 'clock']); w.writerows(LOGGERS)
rng = random.Random('cold store doors')
with open(out / 'doors.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh, lineterminator='\n'); w.writerow(['room', 'opened', 'closed'])
    ev = []
    for room, per_day in (('Freezer A', 9), ('Freezer B', 7), ('Chill room', 16), ('Dairy', 12), ('Ripening room', 4)):
        for d in range(DAYS):
            for k in range(per_day):
                a = START + timedelta(days=d, hours=6, seconds=int((k + rng.random() * .7) / per_day * 13 * 3600))
                ev.append([room, a, a + timedelta(seconds=int(20 + rng.expovariate(1 / 70)))])
    ev.append(['Chill room', datetime(2028, 3, 24, 11, 48, 10), datetime(2028, 3, 24, 12, 41, 30)])       # why the chill room got warm
    ev.append(['Dairy', datetime(2028, 3, 25, 19, 30, 5), None])                                         # never closed
    ev.sort(key=lambda e: (e[1], e[0]))
    z = lambda x: x.strftime('%Y-%m-%dT%H:%M:%SZ') if x else ''
    w.writerows([r, z(a), z(b)] for r, a, b in ev)
rng = random.Random('cold store energy')
with open(out / 'energy.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh, lineterminator='\n'); w.writerow(['hour', 'room', 'meter_kwh'])
    m = {'Freezer A': 41250.0, 'Freezer B': 39870.5, 'Chill room': 18204.2, 'Dairy': 9921.7, 'Ripening room': 99990.4}
    use = {'Freezer A': 4.1, 'Freezer B': 3.9, 'Chill room': 2.2, 'Dairy': 1.6, 'Ripening room': .9}
    for i in range(DAYS * 24 + 1):
        x = START + timedelta(hours=i)
        for room in m:
            w.writerow([x.strftime('%Y-%m-%dT%H:00Z'), room, f'{m[room] % 100000:.1f}'])                 # five digits: the meter starts again at 0
            q = use[room] * (1 + .15 * math.sin((x.hour - 9) / 24 * 2 * math.pi) + rng.gauss(0, .05))
            if room == 'Freezer A' and datetime(2028, 3, 23, 1) <= x < datetime(2028, 3, 23, 4): q = .2  # the compressor stood still
            m[room] = round(m[room] + q, 1)
