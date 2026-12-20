#!/usr/bin/env python3
"""Run handoff 0135 sequentially with bench_set in a transient user service."""
import os, signal, sys, threading, time
from pathlib import Path
root = Path(__file__).resolve().parents[2]
out = root / 'out/handoff-0135'
sys.path.insert(0, str(root/'mixed_split/tools'))
import bench_set


def stop_group(p, name):
    for sig, grace in ((signal.SIGINT, 60), (signal.SIGTERM, 30)):
        try: os.killpg(p.pid, sig)
        except ProcessLookupError:
            p.poll(); return
        end = time.monotonic() + grace
        while time.monotonic() < end:
            p.poll()
            try: os.killpg(p.pid, 0)
            except ProcessLookupError: return
            time.sleep(.5)
    raise bench_set.Interrupted(f'{name}: process group survived cooperative stop; start nothing')
bench_set.stop_group = stop_group


def guard():
    consecutive = 0
    while True:
        time.sleep(1)
        try:
            line = next(s for s in Path('/proc/pressure/memory').read_text().splitlines() if s.startswith('full '))
            value = float(next(x.split('=')[1] for x in line.split() if x.startswith('avg10=')))
        except (OSError, StopIteration, ValueError): continue
        consecutive = consecutive + 1 if value >= 40 else 0
        if consecutive >= 10:
            (out/'pressure-stop.txt').write_text(f'PSI full avg10 {value:.2f}%; sent SIGINT\n')
            os.kill(os.getpid(), signal.SIGINT); return

original_ready = bench_set.ready

def ready(*args, **kwargs):
    try: return original_ready(*args, **kwargs)
    except KeyboardInterrupt: raise bench_set.Interrupted('interrupted during startup')
bench_set.ready = ready


def runset(label, names, tool, extra):
    for name in names:
        spec = f'{name}={root}:{out}/configs/{name}.json'
        sys.argv = ['bench_set.py','--out',str(out/label/name),'--serve-from-checkout','--tool',tool,
                    '--no-thp',name,'--sysprobe',*extra,spec]
        rc = bench_set.main()
        summary = (out/label/name/'summary.md').read_text() if (out/label/name/'summary.md').exists() else ''
        print(f'{label}/{name} exit={rc}\n{summary}',flush=True)
        if rc: return rc
        if '| 0 |' not in summary or '| normal |' not in summary: return 2
    return 0

threading.Thread(target=guard, daemon=True).start()
names = ['fl15-sep','fl17-sep']
# --long adds only 32K; 64K and 128K are not selected.
rc = runset('quick', names, 'quick', ['--bench','--runs 1 --long'])
if rc: sys.exit(rc)
piargs = ['--pi-prompt',str(root/'.ai/runs/pi-sysgpu/prompt.md'),
          '--pi-template',str(root/'.ai/runs/pi-sysgpu/project'),'--pi-minutes','10',
          '--pi-args','--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session']
rc = runset('pi',names,'pi',piargs)
if rc: sys.exit(rc)
(out/'completed').write_text('completed\n')
