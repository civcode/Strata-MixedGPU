#!/usr/bin/env python3
"""Checks key.md against the documents: every quotation is in the document it names, the numbers run without a gap, and the main sums are right.

    check_key.py          run it after every change of the documents"""
import re
from pathlib import Path
H = Path(__file__).resolve().parent
flat = lambda s: re.sub(r'\s+', ' ', s)
docs = {p.name[:2]: flat(p.read_text(encoding='utf-8')) for p in (H / 'project/documents').glob('*.md')}
bad, quotes, rows, traps = [], 0, [], []
for line in (H / 'key.md').read_text(encoding='utf-8').splitlines():
    cells = [c.strip() for c in re.split(r'(?<!\\)\|', line)]
    if len(cells) < 6 or not re.fullmatch(r'T?\d+', cells[1]):
        continue
    (traps if cells[1][0] == 'T' else rows).append(int(cells[1].lstrip('T')))
    found = re.findall(r'\[(\d\d)\] "((?:[^"\\]|\\.)+)"', cells[3])
    if not found:
        bad.append(f'{cells[1]}: no quotation')
    for doc, q in found:
        quotes += 1
        if flat(q.replace('\\|', '|').replace('\\"', '"')) not in docs[doc]:
            bad.append(f'{cells[1]}: not in {doc}: {q}')
for n, l in (('rows', rows), ('traps', traps)):
    if l != list(range(1, len(l) + 1)): bad.append(f'{n} are not numbered 1 to {len(l)}')

num = lambda s: float(s.replace(',', ''))
def positions(doc):
    """{item: (stated total, sum of its positions, [positions whose product is wrong])}"""
    out, text = {}, (next((H / 'project/documents').glob(f'{doc}-*.md'))).read_text(encoding='utf-8')
    for part in re.split(r'(?=### Item \d)', text)[1:]:
        p = re.findall(r'^\| (\d\.\d\d) \| .*? \| .*? \| ([\d,.]+) \| ([\d,.]+) \| ([\d,.]+) \|$', part, re.M)
        out[int(part[9])] = (num(re.search(r'Total of item \d: \*\*([\d,]+)', part)[1]), round(sum(num(x[3]) for x in p), 2), [x[0] for x in p if abs(num(x[1]) * num(x[2]) - num(x[3])) > .011])
    return out
for doc, total, faulty in (('05', 1986400, ['5.04']), ('06', 1894250, []), ('07', 2058900, [])):
    p = positions(doc)
    if sum(v[0] for v in p.values()) != total: bad.append(f'{doc}: the items add up to {sum(v[0] for v in p.values())}, not {total}')
    bad += [f'{doc}, item {k}: positions {v[1]}, stated {v[0]}' for k, v in p.items() if v[0] != v[1]]
    if [x for v in p.values() for x in v[2]] != faulty: bad.append(f'{doc}: wrong products {[x for v in p.values() for x in v[2]]}, expected {faulty}')
for what, a, b in (('contract and changes, gross', (1986400 + 96700 + 58400 + 17900) * 1.19, 2569686), ('invoice', 141170 + 61476 + 86070 + 39870 + 55289 + 28125, 412000), ('not begun', 86070 + 55289 + 28125, 169484),
                   ('asbestos', 40 * 284.41, 11376.4), ('payment plan', 1986400 * .12, 238368), ('library', 12 * 4210 + (67400 + 9600) * .84 * 1.19 + 11500 * 1.19 + 6240, 147414.2),
                   ('hours', 6 + 9 + 11 + 5 + 4 + 7 + 8 + 10 + 12 + 14, 86), ('hours not signed', 9 + 8 + 10 + 12 + 14, 53)):
    if abs(a - b) > .5: bad.append(f'{what}: {a:.2f}, key {b}')
words = sum(len(p.read_text(encoding='utf-8').split()) for p in (H / 'project/documents').glob('*.md'))
print(f'{len(docs)} documents, {words:,} words; {len(rows)} contradictions, {len(traps)} traps, {quotes} quotations')
print('\n'.join(bad) or 'all found, all sums right')
raise SystemExit(bool(bad))
