#!/usr/bin/env python3
"""Report 0184: does our benchmark environment slow the engine down?  The agent-session slice, greedy, --as-live.

    0184-runner.py SETUP-ENV-N      SETUP: set (setup's 1+2, report 0180's 12-live) or usr (the Human User's own configuration, a copy)
                                    ENV:   bench (as in every report: THP off for the server, system_probe.py) or plain (THP as the system has it, no probe;
                                           only the Human User's phase script, which every replay runs)
                                    N:     1 or 2
The memory-pressure watchdog of 0157-runner.py runs in both; it reads one line a second."""
import json, os, re, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
O = R / 'out/handoff-0184'
PLAN = ['set-bench-1', 'set-plain-1', 'usr-bench-1', 'usr-plain-1', 'set-plain-2', 'set-bench-2', 'usr-plain-2', 'usr-bench-2']

def config(name):
    src = R / 'out/handoff-0180/configs/12-live.json' if name.startswith('set') else Path(os.environ.get('USER_CONFIG', R / 'strata-iq3_xxs-mixed-maxperf.json'))
    c = json.loads(src.read_text(encoding='utf-8-sig'))
    a = c['args']
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and Path(c['exe']).is_file() and Path(a[a.index('--front-exe') + 1]).is_file()
    n = int(a[a.index('--prompt-cache') + 1]) if '--prompt-cache' in a else 6
    assert n >= 3, 'the pinned state needs --prompt-cache 3 or more'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')      # bench_set.py gives its copy its own cwd and log

if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) == 2 else ''
    if name not in PLAN:
        raise SystemExit(__doc__ + '\n\nOrder: ' + ' '.join(PLAN))
    config(name)
    rec = Path(os.environ.get('RECORDINGS', '~/workspace/strata-local-archive/recordings')).expanduser() / 'session-20261222T125524Z.jsonl'
    if not rec.is_file():
        raise SystemExit(f'no recording {rec.name}')
    plain = '-plain-' in name
    os.environ.update(HANDOFF='handoff-0184', RECORDING=str(rec), REPLAY_ARGS='--start 110 --limit 73 --as-live' + (' --sample-s 0' if plain else ''))
    os.environ.pop('PLAIN', None)
    if plain:
        os.environ['PLAIN'] = '1'
    sys.argv = [sys.argv[0], 'replay', name]
    runpy.run_path(str(here.with_name('0157-runner.py' if plain else '0164-runner.py')), run_name='__main__')
