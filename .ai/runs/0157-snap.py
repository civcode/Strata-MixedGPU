#!/usr/bin/env python3
"""Reports 0157, 0162: one snapshot of every card (AMD hwmon, nvidia-smi) as a JSON line, just before each replay starts.

    0157-snap.py LABEL >> start-snapshots.jsonl
"""
import glob, json, subprocess, sys, time
from pathlib import Path
out = {'label': sys.argv[1], 't': time.time(), 'cards': {}}
for dev in sorted(glob.glob('/sys/class/drm/card*/device')):
    d = Path(dev)
    if not (d / 'vendor').exists() or (d / 'vendor').read_text().strip() != '0x1002' or not glob.glob(f'{dev}/hwmon/hwmon*'):
        continue
    h = Path(glob.glob(f'{dev}/hwmon/hwmon*')[0])
    rd = lambda f: (h / f).read_text().strip() if (h / f).exists() else None
    v = {}
    for t in glob.glob(f'{h}/temp*_label'):
        v[Path(t).read_text().strip()] = int(Path(t.replace('_label', '_input')).read_text()) / 1000
    pw = rd('power1_average') or rd('power1_input')
    v['w'] = int(pw) / 1e6 if pw else None
    v['fan_rpm'] = int(rd('fan1_input')) if rd('fan1_input') else None
    v['fan_pct'] = round(int(rd('pwm1')) / 255 * 100, 1) if rd('pwm1') else None
    busy = d / 'gpu_busy_percent'
    v['busy'] = int(busy.read_text()) if busy.exists() else None
    out['cards'][d.resolve().name] = v
q = subprocess.run(['nvidia-smi', '--query-gpu=pci.bus_id,temperature.gpu,fan.speed,power.draw,utilization.gpu',
                    '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=30).stdout
for line in q.strip().splitlines():
    b, t, f, w, u = [x.strip() for x in line.split(',')]
    out['cards'][b.lower()[4:]] = {'temp': float(t), 'fan_pct': float(f), 'w': float(w), 'busy': float(u)}
print(json.dumps(out))
