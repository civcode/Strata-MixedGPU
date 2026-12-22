#!/usr/bin/env python3
"""Report 0155: the quick benches of c3d and c3: prompt tok/s, decode after the prompt and drafts per length."""
import glob, json, statistics as S, sys
out = sys.argv[1]
res = {}
for n in ('c3d', 'c3'):
    r = json.load(open(glob.glob(f'{out}/quick-{n}/results/{n}/*/results.json')[0]))['results']
    row = {}
    for k, v in list(r['prompts'].items()) + [('chat', r['chat'])]:
        q = [x for x in v['requests'] if x.get('ok')]
        p = [x['prompt_tps'] for x in q if x.get('prompt_tps')]
        d = [x['decode_tps'] for x in q if x.get('decode_tps')]
        row[k] = dict(ok=len(q), n=len(v['requests']), p=p, d=d,
                      off=sum(x.get('drafts_offered') or 0 for x in q), acc=sum(x.get('drafts_accepted') or 0 for x in q),
                      gen=sum(x.get('generated_tokens') or 0 for x in q))
    row['chat_med'] = r['chat']['decode_tps']
    row['agent'] = r['agent']['turn_decode_tps']
    row['failures'] = r['failures']
    res[n] = row
m = lambda t: f'{S.median(t):,.1f} ({min(t):,.1f}-{max(t):,.1f})' if t else '-'
print('| Config | Length | ok | Prompt tok/s, median (range) | Decode after it | Drafts accepted / offered | Generated |')
print('|---|---|---:|---|---|---|---:|')
for n, row in res.items():
    for k in ('4K', '16K', '32K', '64K', '128K', 'chat'):
        c = row[k]
        a = f"{c['acc']} / {c['off']} ({100 * c['acc'] / c['off']:.0f}%)" if c['off'] else '-'
        print(f"| {n} | {k} | {c['ok']}/{c['n']} | {m(c['p']) if k != 'chat' else '-'} | {m(c['d'])} | {a} | {c['gen']} |")
print()
for n, row in res.items():
    a = row['agent']
    print(f"{n}: chat decode {row['chat_med']['median']} ({row['chat_med']['min']}-{row['chat_med']['max']}; n={row['chat_med']['n']}), "
          f"agent decode {a['median']} ({a['min']}-{a['max']}; n={a['n']}), failures {len(row['failures'])}")
print()
pct = lambda a, b: f'{(a / b - 1) * 100:+.1f}%'
for k in ('4K', '16K', '32K', '64K', '128K'):
    print(f"c3d / c3 {k} prompt: {pct(S.median(res['c3d'][k]['p']), S.median(res['c3'][k]['p']))}")
print(f"c3d / c3 chat: {pct(res['c3d']['chat_med']['median'], res['c3']['chat_med']['median'])}, "
      f"agent: {pct(res['c3d']['agent']['median'], res['c3']['agent']['median'])}")
