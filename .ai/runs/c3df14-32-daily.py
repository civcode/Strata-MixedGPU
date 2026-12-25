#!/usr/bin/env python3
"""c3df14-32 for the Human User's own work (2026-12-25: "how can i start c3df14-32 for my own work").  Writes strata-iq3_xxs-c3df14-32.json into this checkout:
the options, environment and engines of the tested configuration, checked by 0187-runner.py, with the port, address, keys and picture reader of his own
configuration, which is only read.  Prints which engine options differ from his own, and the command to start it.

    c3df14-32-daily.py [OWN_CONFIG]        default: strata-iq3_xxs-mixed-maxperf.json in this checkout
    c3df14-32-daily.py [OWN_CONFIG] --replace      writes it again"""
import json, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
MINE = ('port', 'host', 'api_key', 'vision', 'cwd', 'fit_max_tokens', 'reasoning_budget_tokens', 'anthropic_thinking', 'engine_silence_s')
argv = [x for x in sys.argv[1:] if x != '--replace']
own_path = Path(argv[0] if argv else R / 'strata-iq3_xxs-mixed-maxperf.json').expanduser().resolve()
out = R / 'strata-iq3_xxs-c3df14-32.json'
if own_path == out:
    raise SystemExit('name your own configuration, not the one this script writes')
if out.exists() and '--replace' not in sys.argv:
    raise SystemExit(f'{out.name} exists already; --replace writes it again')
own = json.loads(own_path.read_text(encoding='utf-8-sig'))
c = runpy.run_path(str(here.with_name('0187-runner.py')), run_name='config')['c3df']()

def options(args):
    """{option: value}; the front stage's own options as front:--name"""
    o, i, front = {}, 0, []
    while i < len(args):
        if args[i] == '--front-arg':
            front.append(args[i + 1]); i += 2
        elif i + 1 < len(args) and not str(args[i + 1]).startswith('--'):
            o[args[i]] = str(args[i + 1]); i += 2
        else:
            o[args[i]] = 'on'; i += 1
    return {**o, **{f'front:{k}': v for k, v in (options(front).items() if front else ())}}

for k in MINE:
    if k in own:
        c[k] = own[k]
    elif k in ('vision', 'engine_silence_s'):                      # not the benchmark's either
        c.pop(k, None)
c['cwd'] = own.get('cwd') or str(R)
c['log'] = str(R / 'strata-iq3_xxs-c3df14-32.log')
port = c.get('port') or 8081
a, b = options([str(x) for x in own.get('args') or []]), options([str(x) for x in c['args']])
print('\nengine options: yours -> c3df14-32')
for k in sorted(set(a) | set(b)):
    if a.get(k) != b.get(k):
        print(f"  {k}: {a.get(k, '-')} -> {b.get(k, '-')}")
print('environment: yours -> c3df14-32')
e, f = own.get('env') or {}, c['env']
for k in sorted(set(e) | set(f)):
    if e.get(k) != f.get(k):
        print(f"  {k}: {e.get(k, '-')} -> {f.get(k, '-')}")
for k in ('layer_split', 'drafting', 'draft_vocab'):
    if own.get(k) != c.get(k):
        print(f"  {k}: {own.get(k, '-')} -> {c.get(k, '-')}")
out.write_text(json.dumps(c, indent=2) + '\n', encoding='utf-8')
print(f'\nwritten: {out.name}; {own_path.name} is unchanged\n\nstart it in this folder (Ctrl-C stops it):\n\n  .venv/bin/python serve/server.py --engine strata --config {out.name} --port {port}')
