#!/usr/bin/env python3
"""Report 0188: the five configurations of the published benchmarks, on the engines a fresh installation built (agreed with the Human User, 2026-12-25).
Writes configs/, prints every option, and stops with exit 3 where a configuration is not what was agreed.

    0188-configs.py CLONE        needs out/handoff-0188/setup/s12.json and s11.json (what setup wrote in the clone) and report 0180's nv-live

  nv     the 4070 alone: the configuration of the recorded and replayed sessions (report 0180's nv-live)
  r9700  one whole R9700: setup's 1+1 without the 4070, vanilla setup's --prefill auto and --kv-resident 32768, and our two expert-swap improvements,
         which setup writes for 1+1 only (the Human User: "we should use the improvements whenever applicable"; the K/V stays setup's default)
  11-16  setup's 1+1, the R9700 limited to 16 GB: a reserve of 700 + 16,250 MiB (simulated)
  11-32  setup's 1+1
  12     setup's 1+2: c3df14-32"""
import copy, importlib.util, json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0188'
def load(name):
    s = importlib.util.spec_from_file_location('m' + name, R / f'.ai/runs/{name}-configs.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m
options = load('0175').options
SETUPS = ('nv', 'r9700', '11-16', '11-32', '12')
SWAPS = {'STRATA_HIP_ADAPT_KERNEL_COPY': '1', 'STRATA_MIXED_RES_PATCH': '1'}
SAME = {'--max-context': '262144', '--kv': 'int8', '--spec-min-p': '0.5'}
ONE = {**SAME, '--front-layers': '14', '--pipeline-windows': '0', '--prefill': 'auto:16384', '--spec': '4', '--kv-resident': None, '--mmap-experts': None,
       'front:--expert-cache': '7168', 'front:--vram-reserve-mib': '300'}
# what was agreed: option -> value, None = not there
WANT = {'nv':    ({**SAME, '--kv-resident': '32768', '--front-exe': None}, {}, {}),
        'r9700': ({**SAME, '--front-exe': None, '--front-layers': None, '--pipeline-windows': None, '--prefill': 'auto', '--spec': '4', '--kv-resident': '32768',
                   '--mmap-experts': None, '--vram-reserve-mib': None}, {**SWAPS, 'STRATA_MIXED_FRONT_DRAFTER': None}, {'gpu': 0}),
        '11-16': ({**ONE, '--vram-reserve-mib': '16950'}, {**SWAPS, 'STRATA_MIXED_FRONT_DRAFTER': '1'}, {'gpu': 0}),
        '11-32': ({**ONE, '--vram-reserve-mib': None}, {**SWAPS, 'STRATA_MIXED_FRONT_DRAFTER': '1'}, {'gpu': 0}),
        '12':    ({**SAME, '--front-layers': '14', '--pipeline-windows': '2', '--prefill': 'auto', '--spec': '5', '--mtp-max-t': '2', '--mtp-window': '16384', '--kv-resident': None,
                   '--mmap-experts': '', '--vram-reserve-mib': '700', 'front:--expert-cache': '7168', 'front:--vram-reserve-mib': '300'},
                  {'STRATA_MTP_STAGE0': '0', 'STRATA_MIXED_FRONT_DRAFTER': '1', 'STRATA_MIXED_C3': '1', 'STRATA_MIXED_CHAIN_GATE': '1', 'STRATA_MIXED_FRONT_PRIO': '1',
                   **dict.fromkeys(SWAPS)}, {'gpu': [0, 1], 'layer_split': '32'})}

def without_front(args):
    out, i = [], 0
    while i < len(args):
        if args[i] in ('--front-exe', '--front-layers', '--front-arg', '--pipeline-windows'):
            i += 2
        else:
            out.append(args[i]); i += 1
    return out

def make(name, src):
    c = copy.deepcopy(src)
    a = c['args'] = [str(x) for x in c['args']]
    if name == '11-16':
        i = a.index('--front-exe')
        a[i:i] = ['--vram-reserve-mib', '16950']                     # 700 (the engine's default) + 16,250
    if name == 'r9700':
        a = c['args'] = without_front(a)
        a[a.index('--prefill') + 1] = 'auto'                         # auto:16384 is for reading beside a 4070
        a += ['--kv-resident', '32768']
        c['env'].pop('STRATA_MIXED_FRONT_DRAFTER')
    if name == 'nv':
        c['env'].pop('STRATA_MIXED_CKPT_AHEAD', None)
    return c

def wrong(name, c):
    o, e, (args, env, keys) = options(c['args']), c['env'], WANT[name]
    bad = [f'{k}: {o.get(k)}, agreed {v}' for k, v in args.items() if o.get(k) != v]
    bad += [f'{k}: {e.get(k)}, agreed {v}' for k, v in {**env, 'HSA_ENABLE_SDMA': '0'}.items() if e.get(k) != v]
    bad += [f'{k}: {c.get(k)}, agreed {v}' for k, v in {**keys, 'drafting': 'mtp'}.items() if c.get(k) != v]
    if (c.get('parallel') or 1) != 1: bad.append(f"parallel: {c['parallel']}")
    return bad

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    clone = Path(sys.argv[1]).resolve()
    hip, cuda = clone / 'engine/strata', clone / 'engine-front/strata'
    if not (hip.is_file() and cuda.is_file()):
        raise SystemExit('setup has not built both engines')
    read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
    s12, s11, nv = read(O / 'setup/s12.json'), read(O / 'setup/s11.json'), read(R / 'out/handoff-0180/configs/nv-live.json')
    for n, c in (('s12', s12), ('s11', s11)):
        a = [str(x) for x in c['args']]
        if Path(c['exe']).resolve() != hip.resolve() or Path(a[a.index('--front-exe') + 1]).resolve() != cuda.resolve():
            raise SystemExit(f'{n} does not name the engines of {clone}')
    nv['exe'] = str(cuda)
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    failed = False
    for name in SETUPS:
        c = make(name, {'nv': nv, '12': s12}.get(name, s11))
        bad = wrong(name, c)
        failed |= bool(bad)
        print(f"\n## {name}{'  NOT AS AGREED' if bad else ''}\n" + ''.join(f'  !! {b}\n' for b in bad))
        print('  options:', ', '.join(f'{k} {v}'.strip() for k, v in sorted(options(c['args']).items()) if '/' not in v))
        print('  env:', ' '.join(f'{k}={v}' for k, v in sorted(c['env'].items())))
        v = c.get('vision') or {}
        print('  other:', {k: c.get(k) for k in ('gpu', 'layer_split', 'drafting', 'draft_vocab', 'parallel')}, 'picture reader on a card:', v.get('gpu'), 'on demand:', v.get('elastic', False))
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    sys.exit(3 if failed else 0)
