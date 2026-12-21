#!/usr/bin/env python3
"""Report 0154: start items per replay from the engine log (the front's lines come first in each log).

    0154-starts.py OUT_DIR NAME...
"""
import re, sys
from pathlib import Path

out = Path(sys.argv[1])
print('| Run | Front layers | Host split | Drafter | Front slots (of its layers) | Host slots | 4070 free / #1 / #2 MiB | Front prefill_cap | LOW |')
print('|---|---|---|---|---|---|---|---|---|')
for n in sys.argv[2:]:
    log = (out / f'replay-{n}' / 'run-state' / n / 'engine.log').read_text(errors='replace')
    fl = re.search(r'front stage started .*?: layers (\d+-\d+) there', log)
    host = re.findall(r'layer split: (CUDA\d) runs layers (\d+-\d+)', log)
    drafter = '4070' if 'the MTP drafter is here' in log else 'R9700 #2'
    slots = re.findall(r'expert cache (\d+) slots', log)
    prefilled = re.findall(r'pre-filled (\d+) of (\d+) slots', log)
    profiled = re.findall(r'expert cache (\d+) slots \([\d.]+ GiB\), (\d+) of its (\d+) profiled pairs', log)
    free = re.findall(r'(?:(CUDA\d): )?(\d+) MiB of VRAM free with everything loaded', log)
    cap = re.findall(r'^INFO .*?prefill_cap=(\d+)', log, re.M)
    low = 'LOW' in log and 'LOW: requests may stall' in log
    a, b = (int(x) for x in fl.group(1).split('-'))
    print(f"| {n} | {fl.group(1)} | {', '.join(f'{c} {l}' for c, l in host)} | {drafter} | {slots[0]} of {(b - a + 1) * 512} "
          f"| {', '.join(slots[1:])}; {profiled} | {' / '.join(f for _, f in free)} | {cap[0] if cap else '-'} | {'yes' if low else 'no'} |")
