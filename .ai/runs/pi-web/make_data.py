#!/usr/bin/env python3
"""Makes the invented data of the agent task pi-web, a tool library: items, members and bookings around 16 May 2028, always the same.
Ten bookings break the rules of docs/booking-rules.md on purpose; key.md names them.

    make_data.py [FOLDER]        default: project/data beside this script
    make_data.py --check         checks the bookings there and prints those that break a rule"""
import json, random, sys
from datetime import date, timedelta
from pathlib import Path
HERE = Path(__file__).resolve().parent / 'project/data'
TODAY = date(2028, 5, 16)
CLOSED = {date(2028, 5, 25), date(2028, 6, 15)}
CATS = {'power': ('Power tools', 'Elektrowerkzeuge', 7, True), 'garden': ('Garden', 'Garten', 7, True), 'ladders': ('Ladders and transport', 'Leitern und Transport', 5, False),
        'camping': ('Camping', 'Camping', 21, True), 'party': ('Events', 'Veranstaltungen', 5, False), 'measuring': ('Measuring', 'Messgeräte', 10, False),
        'kitchen': ('Kitchen', 'Küche', 7, False)}
ITEMS = """power|Hammer drill|Schlagbohrmaschine|2|3.50|180
power|Cordless screwdriver|Akkuschrauber|3|2.50|140
power|Jigsaw|Stichsäge|1|3.00|120
power|Circular saw|Handkreissäge|1|4.50|210
power|Orbital sander|Exzenterschleifer|2|3.00|130
power|Belt sander|Bandschleifer|1|4.00|190
power|Angle grinder|Winkelschleifer|1|3.50|110
power|Tile cutter|Fliesenschneider|1|5.00|260
power|Heat gun|Heißluftpistole|1|2.00|60
power|Wet and dry vacuum cleaner|Nass- und Trockensauger|2|4.00|170
garden|Hedge trimmer|Heckenschere|2|4.00|160
garden|Lawn aerator|Vertikutierer|1|7.00|290
garden|Garden shredder|Gartenhäcksler|1|8.00|340
garden|Pressure washer|Hochdruckreiniger|2|6.00|250
garden|Chainsaw, electric|Kettensäge, elektrisch|1|6.50|230
garden|Seed spreader|Streuwagen|1|1.50|45
garden|Wheelbarrow|Schubkarre|3|1.50|80
ladders|Step ladder, 2 m|Stehleiter, 2 m|2|1.50|90
ladders|Extension ladder, 7 m|Schiebeleiter, 7 m|1|4.00|280
ladders|Hand truck|Sackkarre|2|1.50|75
ladders|Roof rack|Dachgepäckträger|1|3.50|220
ladders|Cargo bike|Lastenrad|1|12.00|3900
ladders|Moving boxes, set of 20|Umzugskartons, 20 Stück|3|2.00|50
camping|Tent for 4 people|Zelt für 4 Personen|2|5.00|320
camping|Tent for 2 people|Zelt für 2 Personen|2|3.50|190
camping|Camping stove|Campingkocher|3|1.50|55
camping|Sleeping mat|Isomatte|6|0.80|35
camping|Cool box, electric|Kühlbox, elektrisch|2|2.50|110
camping|Canoe with paddles|Kanu mit Paddeln|1|14.00|1150
party|Projector|Beamer|1|8.00|480
party|Screen, 2.4 m|Leinwand, 2,4 m|1|3.00|130
party|Party tent, 3 by 6 m|Partyzelt, 3 mal 6 m|1|10.00|260
party|Folding table|Klapptisch|6|1.00|60
party|Loudspeaker with microphone|Lautsprecher mit Mikrofon|1|7.00|390
measuring|Laser distance meter|Laser-Entfernungsmesser|1|2.00|95
measuring|Cross line laser|Kreuzlinienlaser|1|3.00|150
measuring|Electricity meter for sockets|Strommessgerät für Steckdosen|4|0.50|25
measuring|Thermal camera|Wärmebildkamera|1|9.00|620
kitchen|Dehydrator|Dörrgerät|1|2.00|85
kitchen|Juice press|Saftpresse|1|3.50|140""".split('\n')
NAMES = """Ada Brenner|Bela Kovari|Carla Winter|Dario Fenn|Edda Lohse|Farid Nasser|Greta Holm|Henrik Aust|Ivana Petric|Jonas Theis|Kira Sandow|Leon Marten|Mina Yilmaz|Nils Overbeck|Olga Renner|Paul Diekmann
Quentin Lacroix|Rosa Jimenez|Samir Haddad|Tilda Voss|Umut Aksoy|Vera Lindner|Wim de Graaf|Xenia Pappas|Yusuf Demir|Zora Klein""".replace('\n', '|').split('|')
is_open = lambda d: 1 <= d.weekday() <= 5 and d not in CLOSED          # Tuesday to Saturday
iso = lambda s: date.fromisoformat(s)

def next_open(d):
    d += timedelta(days=1)
    while not is_open(d): d += timedelta(days=1)
    return d

def faults(bookings, items, members):
    """The rules a booking breaks; of two bookings that do not fit together the later one (by its number) is wrong."""
    I, M, out, good = {i['id']: i for i in items}, {m['id']: m for m in members}, {}, []
    for b in sorted(bookings, key=lambda b: b['id']):
        i, m, a, z, why = I.get(b['item']), M.get(b['member']), iso(b['from']), iso(b['to']), []
        if not m: why.append('unknown member')
        if not i: why.append('unknown item')
        if z < a: why.append('ends before it begins')
        elif i and m:
            cat = CATS[i['category']]
            if not is_open(a) or not is_open(z): why.append('begins or ends on a closed day')
            if (z - a).days + 1 > cat[2]: why.append(f'longer than {cat[2]} days')
            if (a - iso(b['booked_on'])).days > 90: why.append('more than 90 days in advance')
            if i['repair_until'] and a <= iso(i['repair_until']) and z >= TODAY: why.append('the item is being repaired')
            free = lambda g: next_open(iso(g['to'])) if cat[3] else iso(g['to'])        # with a check: not free on the next open day either
            block = lambda g, h: iso(g['from']) <= (next_open(iso(h['to'])) if cat[3] else iso(h['to']))
            same = [g for g in good if g['item'] == b['item'] and block(g, b) and block(b, g)]
            days = [a + timedelta(days=k) for k in range((free(b) - a).days + 1)]
            if max(sum(iso(g['from']) <= d <= free(g) for g in same) for d in days) >= i['copies']: why.append('no copy is free')
            days = [a + timedelta(days=k) for k in range((z - a).days + 1)]
            limit = 2 if m['type'] == 'basic' else 5
            if max(sum(g['member'] == b['member'] and iso(g['from']) <= d <= iso(g['to']) for g in good) for d in days) >= limit: why.append(f'more than {limit} items at the same time')
        if why: out[b['id']] = why
        else: good.append(b)
    return out

def make():
    rng = random.Random('tool library')
    items = []
    for n, l in enumerate(ITEMS, 1):
        c, en, de, copies, fee, value = l.split('|')
        items.append({'id': f'T{n:02}', 'category': c, 'name_en': en, 'name_de': de, 'copies': int(copies), 'fee_per_day': float(fee), 'value': int(value), 'repair_until': None})
    items[7]['repair_until'], items[31]['repair_until'] = '2028-05-27', '2028-06-02'
    members = [{'id': f'M{n:02}', 'name': x, 'type': 'plus' if n % 3 == 0 else 'basic', 'since': str(date(2022, 1, 1) + timedelta(days=rng.randrange(2200))), 'unpaid': 0.0} for n, x in enumerate(NAMES, 1)]
    members[4]['unpaid'], members[13]['unpaid'], members[20]['unpaid'] = 27.5, 6.0, 20.0
    book, days = [], [date(2028, 3, 1) + timedelta(days=k) for k in range(120)]
    def add(m, i, a, z, on, status, back=None, **more):
        book.append({'id': f'B{len(book) + 1:03}', 'member': m, 'item': i, 'from': str(a), 'to': str(z), 'booked_on': str(on), 'status': status, 'returned_on': back and str(back), **more})
    while len(book) < 90:
        i, m, a = rng.choice(items), rng.choice(members), rng.choice(days)
        z = a + timedelta(days=rng.randrange(CATS[i['category']][2]))
        on = min(a - timedelta(days=rng.randrange(1, 25)), TODAY - timedelta(days=rng.randrange(0, 5)))
        if m['unpaid'] > 20 and z >= TODAY: continue
        add(m['id'], i['id'], a, z, on, 'returned' if z < TODAY else 'out' if a <= TODAY else 'reserved', z if z < TODAY else None)
        if faults(book, items, members): book.pop()
    past = [b for b in book if b['status'] == 'returned']
    for b, late in zip(rng.sample(past, 8), (1, 1, 2, 3, 3, 4, 6, 9)):                                # returned late, that breaks no booking rule
        d = iso(b['to'])
        for _ in range(late): d = next_open(d)
        if d < TODAY: b['returned_on'] = str(d)
    for b in sorted(past, key=lambda b: b['to'])[-3:]: b.update(status='out', returned_on=None)       # overdue today
    D = lambda m, d: date(2028, m, d)
    res = [b for b in book if b['status'] == 'reserved']
    one = {i['id'] for i in items if i['copies'] == 1}
    q = next(b for b in res if b['item'] in one and (iso(b['to']) - iso(b['from'])).days >= 2)
    k = next(b for b in res if b['item'] in one and CATS[next(i for i in items if i['id'] == b['item'])['category']][3] and b is not q)
    add('M06', q['item'], iso(q['from']), iso(q['from']), D(5, 15), 'reserved')                       # overlap
    n = next_open(iso(k['to'])); add('M09', k['item'], n, n, D(5, 15), 'reserved')                    # no day for the check
    add('M12', 'T19', D(7, 4), D(7, 11), D(5, 12), 'reserved')                                        # 8 days, 5 allowed
    add('M15', 'T24', D(7, 9), D(7, 15), D(5, 12), 'reserved')                                        # begins on a Sunday
    add('M18', 'T08', D(5, 24), D(5, 26), D(5, 13), 'reserved')                                       # in repair
    add('M99', 'T17', D(7, 5), D(7, 6), D(5, 13), 'reserved')                                         # unknown member
    add('M03', 'T33', D(7, 8), D(7, 6), D(5, 13), 'reserved')                                         # ends before it begins
    add('M24', 'T29', D(8, 22), D(8, 26), D(5, 10), 'reserved')                                       # 104 days in advance
    add('M27', 'T41', D(7, 5), D(7, 6), D(5, 13), 'reserved')                                         # neither member nor item exist
    for i in ('T26', 'T27', 'T37'): add('M02', i, D(7, 18), D(7, 20), D(5, 14), 'reserved')           # the third of a basic member
    waiting = [{'item': q['item'], 'member': m, 'since': s} for m, s in (('M11', '2028-05-12T16:40'), ('M21', '2028-05-12T10:05'), ('M05', '2028-05-11T09:30'))]
    return items, members, book, waiting

if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
        out.mkdir(parents=True, exist_ok=True)
        items, members, book, waiting = make()
        cats = [{'id': c, 'name_en': v[0], 'name_de': v[1], 'max_days': v[2], 'check_after_return': v[3]} for c, v in CATS.items()]
        rows = lambda x: '[\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in x) + '\n]\n'
        for name, x in (('categories', cats), ('items', items), ('members', members), ('bookings', book), ('waiting-list', waiting)):
            (out / f'{name}.json').write_text(rows(x), encoding='utf-8')
    else: out = HERE
    load = lambda n: json.loads((out / f'{n}.json').read_text(encoding='utf-8'))
    bad = faults(load('bookings'), load('items'), load('members'))
    for b in load('bookings'):
        if b['id'] in bad: print(b['id'], b['member'], b['item'], b['from'], b['to'], '|', '; '.join(bad[b['id']]))
    late = [b['id'] for b in load('bookings') if b['status'] == 'out' and iso(b['to']) < TODAY]
    print(len(load('bookings')), 'bookings,', len(bad), 'break a rule; overdue:', late, '; returned late:', [b['id'] for b in load('bookings') if b['returned_on'] and b['returned_on'] > b['to']])
