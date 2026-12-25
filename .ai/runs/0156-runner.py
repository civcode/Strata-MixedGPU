#!/usr/bin/env python3
"""One 0156 bench_set job in a transient user service; cooperative GPU shutdown."""
import json, os, runpy, signal, subprocess, sys, threading, time
from pathlib import Path

root = Path(__file__).resolve().parents[2]
if sys.argv[1:2] == ['--server']:
    subprocess.Popen.kill = subprocess.Popen.terminate
    sys.argv = sys.argv[2:]
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent.parent))
    sys.exit(runpy.run_path(sys.argv[0])['main']())

sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set
original_agent_dir = bench_set.pi_agent_dir
def agent_dir_without_ssh_fix(*args, **kwargs):
    dst = original_agent_dir(*args, **kwargs)
    settings = dst / 'settings.json'
    data = json.loads(settings.read_text(encoding='utf-8'))
    packages = data.get('packages', [])
    def source(entry):
        return entry.get('source', '') if isinstance(entry, dict) else entry
    kept = [entry for entry in packages if Path(source(entry)).name != 'pi-ssh-remote-autocomplete-fix']
    if len(kept) != len(packages) - 1:
        raise RuntimeError('expected exactly one pi-ssh-remote-autocomplete-fix package')
    data['packages'] = kept
    settings.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    return dst
bench_set.pi_agent_dir = agent_dir_without_ssh_fix
mode, name = sys.argv[1:3]
TASK = os.environ.get('PI_TASK', 'pi-sysgpu')      # pi-documents, pi-python, pi-web: report 0186 and later
out = root / 'out' / os.environ.get('HANDOFF', 'handoff-0156') / (mode + '-' + name)
config = Path(os.environ.get('CONFIG', root / 'out/handoff-0150/configs/nv1.json'))      # report 0183 sets its own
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
    rec = os.environ['RECORDING']
    limit = os.environ.get('REPLAY_LIMIT', '')
    opts = [f'--bench={rec}' + (f' --limit {limit}' if limit else '')]
elif mode == 'pi':
    opts = ['--pi-prompt', str(root/'.ai/runs'/TASK/'prompt.md'),
            '--pi-template', str(root/'.ai/runs'/TASK/'project'), '--pi-minutes', os.environ.get('PI_MINUTES', '30'),
            '--pi-agent-copy', 'full',
            '--pi-args=--provider strata --model qwen3.8-flash-next-iq3_xxs --no-session',
            '--pi-record', os.environ.get('PI_RECORD', str(Path.home()/'workspace/strata-local-archive/recordings'))]
else:
    raise SystemExit('invalid mode')
sys.argv = ['bench_set.py', '--out', str(out), '--serve-from-checkout', '--tool', mode,
            '--no-thp', name, '--sysprobe', *opts, f'{name}={root}:{config}']
rc = bench_set.main()
if rc == 0:
    summary = (out/'summary.md').read_text()
    if f'| {name} | 0 |' not in summary:
        rc = 2
sys.exit(rc)
