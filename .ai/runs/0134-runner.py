#!/usr/bin/env python3
"""Detached handoff 0134 bench_set orchestration, with memory and process safeguards."""
import json, os, signal, subprocess, sys, threading, time
from pathlib import Path
root = Path(__file__).resolve().parents[2]
out = root / 'out/handoff-0134'
sys.path.insert(0, str(root / 'mixed_split/tools'))
import bench_set, phase_probe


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
        consecutive = consecutive + 1 if value >= 30 else 0
        if consecutive >= 3:
            (out / 'pressure-stop.txt').write_text(f'PSI full avg10 {value:.2f}%; sent SIGINT\n')
            os.kill(os.getpid(), signal.SIGINT); return

original_ready = bench_set.ready
current = None

def ready(*args, **kwargs):
    try: ok = original_ready(*args, **kwargs)
    except KeyboardInterrupt: raise bench_set.Interrupted('interrupted during startup')
    if ok:
        kb = int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
        amd = int(Path('/sys/class/drm/card1/device/mem_info_vram_used').read_text()) / 1048576
        try:
            nv = subprocess.check_output(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], text=True).strip()
        except (OSError, subprocess.CalledProcessError) as e: nv = f'unavailable: {e}'
        record = {'run':current, 'MemAvailable_KiB':kb, 'host_vram_used_MiB':amd, 'nvidia_vram_used_MiB':nv}
        with (out / 'ready.jsonl').open('a') as f: f.write(json.dumps(record)+'\n')
        print('ready:',record,flush=True)
        if kb < 4*1024*1024: raise bench_set.Interrupted('MemAvailable below 4 GiB at ready')
    return ok
bench_set.ready = ready


def runset(label, names, tool, extra):
    global current
    # One main call per run: preserves run attribution for ready telemetry and checks every result.
    for name, base in names:
        current = name
        spec = f'{name}={root}:{out}/configs/{base}.json'
        sys.argv = ['bench_set.py', '--out', str(out/label/name), '--serve-from-checkout', '--tool', tool,
                    '--no-thp', name, *extra, spec]
        rc = bench_set.main()
        summary = (out/label/name/'summary.md').read_text() if (out/label/name/'summary.md').exists() else ''
        print(f'{label}/{name} exit={rc}\n{summary}',flush=True)
        if rc: return rc
        if '| 0 |' not in summary or '| normal |' not in summary:
            print('Run failed; stopping this set rather than using incomplete data',flush=True)
            return 2
    return 0

threading.Thread(target=guard, daemon=True).start()
names = ['fl15','fl16','fl17']
rc = runset('start', [(n,n) for n in names], 'quick', ['--bench','--runs 1','--sysprobe'])
if rc: sys.exit(rc)
rc = runset('quick', [(n,n) for n in names], 'quick', ['--bench','--runs 3 --long 64k,128k','--sysprobe'])
if rc: sys.exit(rc)
piargs = ['--sysprobe','--pi-prompt',str(root/'.ai/runs/pi-sysgpu/prompt.md'),
          '--pi-template',str(root/'.ai/runs/pi-sysgpu/project'),'--pi-minutes','15',
          '--pi-args','--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session']
for label, rounds in [('pi-first',range(1,2)),('pi-rest',range(2,4))]:
    rc = runset(label, [(f'{n}-{r}',n) for r in rounds for n in names], 'pi', piargs)
    if rc: sys.exit(rc)
    if label == 'pi-first':
        counts = {}
        for n in names:
            p = out/label/(n+'-1')/'results'/(n+'-1')/'phases.jsonl'
            polls, _ = phase_probe.load(p) if p.exists() else ([],None)
            counts[n] = sum(phase_probe.phase_name(x.get('phase')) is not None for x in polls)
        (out/'first-round-check.json').write_text(json.dumps(counts,indent=2)+'\n')
        if not all(counts.values()): print('missing writing phase',counts,flush=True); sys.exit(4)
(out/'completed').write_text('completed\n')
