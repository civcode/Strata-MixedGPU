#!/usr/bin/env python3
"""One bench_set replay or quick bench (reports 0157 to 0166; HANDOFF, RECORDING, REPLAY_ARGS and QUICK_ARGS come from drive.sh) in a transient user service; cooperative GPU shutdown."""
import os, runpy, signal, subprocess, sys, threading, time
from pathlib import Path

root = Path(__file__).resolve().parents[2]
if sys.argv[1:2] == ['--server']:
    subprocess.Popen.kill = subprocess.Popen.terminate
    sys.argv = sys.argv[2:]
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent.parent))
    sys.exit(runpy.run_path(sys.argv[0])['main']())

sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set
mode, name = sys.argv[1:3]
out = root / 'out' / os.environ['HANDOFF'] / (mode + '-' + name)
config = root / 'out' / os.environ['HANDOFF'] / 'configs' / (name + '.json')
out.mkdir(parents=True, exist_ok=True)

def guard():
    since = None
    while True:
        time.sleep(1)
        try:
            line = next(s for s in Path('/proc/pressure/memory').read_text().splitlines() if s.startswith('full '))
            value = float(next(x.split('=')[1] for x in line.split() if x.startswith('avg10=')))
        except (OSError, StopIteration, ValueError):
            since = None
            continue
        now = time.monotonic()
        if value < 40:
            since = None
        elif since is None:
            since = now
        elif now - since >= 10:
            (out / 'pressure-stop.txt').write_text(f'PSI full avg10 {value:.2f}%; sent SIGINT\n')
            os.kill(os.getpid(), signal.SIGINT)
            return

def stop_group(p, name):
    for sig, grace in ((signal.SIGINT, 60), (signal.SIGTERM, 30)):
        try:
            os.killpg(p.pid, sig)
        except ProcessLookupError:
            p.poll()
            return
        end = time.monotonic() + grace
        while time.monotonic() < end:
            p.poll()
            try:
                os.killpg(p.pid, 0)
            except ProcessLookupError:
                return
            time.sleep(.5)
    raise bench_set.Interrupted(f'{name}: pi group survived cooperative stop; start nothing')
bench_set.stop_group = stop_group
original_ready = bench_set.ready
def ready(*args, **kwargs):
    try:
        return original_ready(*args, **kwargs)
    except KeyboardInterrupt:
        raise bench_set.Interrupted('interrupted during startup') from None
bench_set.ready = ready
original_popen = subprocess.Popen
def popen(args, *p, **kw):
    if list(args[1:2]) == [str(root / 'serve/server.py')]:
        args = [args[0], str(Path(__file__).resolve()), '--server', *args[1:]]
    return original_popen(args, *p, **kw)
subprocess.Popen = popen
threading.Thread(target=guard, daemon=True).start()
if mode == 'replay':
    opts = [f"--bench={os.environ['RECORDING']} {os.environ['REPLAY_ARGS']}"]   # a slice of .ai/DATA.md, with its pauses
elif mode == 'quick':
    opts = [f"--bench={os.environ['QUICK_ARGS']}"]                              # report 0166
else:
    raise SystemExit('expected replay|quick NAME')
# PLAIN (report 0184): THP as the system has it, no system probe
sys.argv = ['bench_set.py', '--out', str(out), '--serve-from-checkout', '--tool', mode,
            *([] if os.environ.get('PLAIN') else ['--no-thp', name, '--sysprobe']), *opts, f'{name}={root}:{config}']
rc = bench_set.main()
if rc == 0:
    summary = (out/'summary.md').read_text()
    if f'| {name} | 0 |' not in summary:
        rc = 2
sys.exit(rc)
