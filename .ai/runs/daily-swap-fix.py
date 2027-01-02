#!/usr/bin/env python3
"""The Human User's own configurations on report 0204's AMD engine, which copies a parked conversation back to the R9700s through page-locked memory.
For every configuration named it writes a second one, NAME-fixed.json, with a log of its own; the file it reads is not changed, so it stays the way back.

    daily-swap-fix.py [CONFIG.json ...] [--replace]      default: the newest IQ3_XXS one (-awake, -new or without), strata-ud-iq4_xs, strata-q2_0-1plus2 and strata-ud-q4_k_xl, with and without -7-layers, as far as they are there

A configuration from before the settings were renamed (.ai/SETTING_NAMES.md) also gets the new names and report 0198's NVIDIA engine, because the older one knows only the old names.
It needs out/handoff-0204/hip and out/handoff-0198/clone: keep both folders."""
import copy, json, re, runpy, sys
from pathlib import Path
here = Path(__file__).resolve()
R = here.parents[2]
HIP, TESTED = R / 'out/handoff-0204/hip/strata', R / 'out/handoff-0203/configs/switch.json'
names = [x for x in sys.argv[1:] if x != '--replace']
if any(x.startswith('-') for x in names): sys.exit(__doc__)
if not names:
    first = next((n for s in ('-awake', '-new', '') if (R / (n := f'strata-iq3_xxs-c3df14-32{s}.json')).is_file()), None)
    names = [n for n in (first, 'strata-ud-iq4_xs.json', 'strata-q2_0-1plus2.json', 'strata-ud-q4_k_xl.json', 'strata-ud-q4_k_xl-7-layers.json') if n and (R / n).is_file()]
if not names: sys.exit('no configuration found. Name yours: daily-swap-fix.py FILE.json')
if not HIP.is_file() or b'swap check (' not in HIP.read_bytes(): sys.exit(f"{HIP.relative_to(R)}: missing, or not report 0204's engine")
if not TESTED.is_file(): sys.exit(f'missing: {TESTED.relative_to(R)}')
t = json.loads(TESTED.read_text())['args']
FRONT = Path(t[t.index('--front-exe') + 1])
if not FRONT.is_file(): sys.exit(f'missing: {FRONT}')
RENAMED = dict(re.findall(r'^\| `(\w+)` \| `(\w+)` \|$', (R / '.ai/SETTING_NAMES.md').read_text(), re.M))
if len(RENAMED) != 13: sys.exit('.ai/SETTING_NAMES.md: 13 renamed settings expected')
libraries = runpy.run_path(str(here.with_name('0189-configs.py')), run_name='x')['libraries']
short = lambda v: str(v).replace(str(R) + '/', '')
failed = False
for name in names:
    old_path = R / name
    new_path = old_path.with_name(old_path.stem + '-fixed.json')
    def no(why):
        global failed; failed = True; print(f'{name}: not written, {why}\n')
    if not old_path.is_file(): no('it is not in this folder'); continue
    if old_path.stem.endswith('-fixed'): no('it has the new engine already'); continue
    if new_path.exists() and '--replace' not in sys.argv: no(f'{new_path.name} exists already; --replace writes it again'); continue
    c = copy.deepcopy(json.loads(old_path.read_text(encoding='utf-8-sig')))
    a, e = c.get('args') or [], c.get('env') or {}
    if '--front-exe' not in a or e.get('HSA_ENABLE_SDMA') != '0': no('it is no split configuration with HSA_ENABLE_SDMA=0'); continue
    if both := [k for k, n in RENAMED.items() if k in e and n in e]: no('old and new name of the same setting: ' + ', '.join(both)); continue
    i, changed = a.index('--front-exe') + 1, [f"AMD engine: {short(c['exe'])} -> {short(HIP)}"]
    if [k for k in e if k in RENAMED] or b'STRATA_MIXED_DRAFT_GATE' not in Path(a[i]).expanduser().read_bytes():
        changed.append(f'NVIDIA engine: {short(a[i])} -> {short(FRONT)}'); a[i] = str(FRONT)
    changed += [f'{k} -> {RENAMED[k]} = {v}' for k, v in e.items() if k in RENAMED]
    e = {RENAMED.get(k, k): v for k, v in e.items()}
    if e.pop('STRATA_MIXED_PINNED_RESTORE', None) is not None: changed.append('STRATA_MIXED_PINNED_RESTORE removed')
    if missing := [k for k, v in libraries(HIP, c.get('lib_dirs') or []).items() if v == 'not found']: no('a library is not found: ' + ', '.join(missing)); continue
    c['exe'], c['env'], c['log'] = str(HIP), e, str(new_path.with_suffix('.log'))
    new_path.write_text(json.dumps(c, indent=2) + '\n', encoding='utf-8')
    print(f'written: {new_path.name}; {name} is unchanged\n  ' + '\n  '.join(changed))
    print(f"  start: .venv/bin/python serve/server.py --engine strata --config {new_path.name} --port {c.get('port') or 8081}\n")
sys.exit(failed)
