#!/usr/bin/env python3
"""Report 0181: does the sound level arrive in the benchmark data?  60 s with the GPUs idle, then 25 requests of the agent-session slice with 1+2
(report 0180's config 12-live), then sound and fans side by side.  Writes out/handoff-0181/sound.md.

    0181-sound.py            the whole test, about 5 minutes
    0181-sound.py table      only the tables again"""
import json, os, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import system_probe as sp
O = R / 'out/handoff-0181'
IDLE, LOAD = O / 'system-idle.jsonl', O / 'replay-12-sound/system-12-sound.jsonl'

def beside(path, step=30):
    head, rows = sp.load(path)
    cards = sorted({g['name'] for r in rows for g in r['gpu']})
    out, t0 = [], rows[0]['t']
    for k in range(int((rows[-1]['t'] - t0) // step) + 1):
        part = [r for r in rows if k * step <= r['t'] - t0 < (k + 1) * step]
        s = sp.sound_stats(part) or {}
        gpu = lambda c, key: sp.avg(g.get(key) for r in part for g in r['gpu'] if g['name'] == c)
        out.append([k * step, s.get('readings', 0), s.get('leq'), s.get('l90'), s.get('peak')] + [f"{gpu(c, 'fan_pct')} / {gpu(c, 'w')}" for c in cards])
    return sp.table(['from s', 'readings', 'average dB', 'L90', 'loudest'] + [f'{c}: fan % / W' for c in cards], out)

def tables():
    text = sp.report({'idle': str(IDLE), '1+2': str(LOAD)}).split('### GPUs')[0]
    text += '\n### idle\n\n' + beside(IDLE) + '\n\n### 1+2, with loading\n\n' + beside(LOAD) + '\n'
    (O / 'sound.md').write_text(text)
    print(text)

if __name__ == '__main__':
    if sys.argv[1:] == ['table']:
        raise SystemExit(tables())
    c = json.loads((R / 'out/handoff-0180/configs/12-live.json').read_text())
    assert c['env']['HSA_ENABLE_SDMA'] == '0' and Path(c['exe']).is_file()
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    c['cwd'] = str(O / 'run-state')
    c['log'] = str(O / 'run-state/engine.log')
    (O / 'configs/12-sound.json').write_text(json.dumps(c, indent=2) + '\n')
    IDLE.unlink(missing_ok=True)                          # the probe appends
    LOAD.unlink(missing_ok=True)
    p = subprocess.Popen([sys.executable, str(R / 'mixed_split/tools/system_probe.py'), 'sample', '--out', str(IDLE)])
    try:
        p.wait(60)
    except subprocess.TimeoutExpired:
        p.terminate()                                     # only the probe, no GPU process
        p.wait()
    if not sp.sound_stats(sp.load(IDLE)[1]):
        raise SystemExit('no sound level in the idle minute: nothing started on the GPUs')
    rc = subprocess.call([sys.executable, str(R / '.ai/runs/0175-runner.py'), 'replay', '12-sound'],
                         env={**os.environ, 'HANDOFF': 'handoff-0181', 'REPLAY_EXTRA': '--limit 25 --as-live'})
    tables()
    raise SystemExit(rc)
