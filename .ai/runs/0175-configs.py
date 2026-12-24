#!/usr/bin/env python3
"""Report 0175: the configs setup writes (out/handoff-0175/setup/s12.json and s11.json, copied from the clone) against the tested ones of report 0174,
all on the engines that setup built in the clone; and three agents at once with a 12 GB conversation cache.
Prints every option and variable in which setup's config and the tested one differ.

    0175-configs.py CLONE"""
import copy, json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0175'
#        name    mode       from
PLAN = [('t12',  'replay',  R / 'out/handoff-0174/configs/b-late-12.json'),
        ('s12',  'replay',  O / 'setup/s12.json'),
        ('t11',  'replay',  R / 'out/handoff-0174/configs/b-late-11-32.json'),
        ('s11',  'replay',  O / 'setup/s11.json'),
        ('m2x',  'clients', R / 'out/handoff-0172/configs/2x.json'),
        ('m12',  'clients', R / 'out/handoff-0174/configs/b-late-12.json')]

def options(args):
    """{option: value}; the front stage's own options as front:--name"""
    out, i, front = {}, 0, []
    while i < len(args):
        if args[i] == '--front-arg':
            front.append(args[i + 1]); i += 2
        elif i + 1 < len(args) and not args[i + 1].startswith('--'):
            out[args[i]] = args[i + 1]; i += 2
        else:
            out[args[i]] = ''; i += 1
    return {**out, **{f'front:{k}': v for k, v in (options(front).items() if front else ())}}

def differ(a, b):
    return [f'{k}: tested {a.get(k, "-")}, setup {b.get(k, "-")}' for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]

if __name__ == '__main__':
    clone = Path(sys.argv[1]).resolve()
    hip, cuda = clone / 'engine/strata', clone / 'engine-front/strata'
    assert hip.is_file() and cuda.is_file(), 'setup has not built both engines'
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    made = {}
    for name, mode, src in PLAN:
        c = copy.deepcopy(json.loads(src.read_text()))
        a, e = c['args'], c['env']
        if name.startswith('s'):                         # as setup wrote it
            assert Path(c['exe']).resolve() == hip and Path(a[a.index('--front-exe') + 1]).resolve() == cuda
            assert e['STRATA_MIXED_FRONT_DRAFTER'] == '1'
        else:
            c['exe'] = str(hip)
            if '--front-exe' in a:
                a[a.index('--front-exe') + 1] = str(cuda)
            e.pop('STRATA_MIXED_CKPT_AHEAD', None)       # on by default now
        if mode == 'clients':
            assert '--conversation-cache-mib' not in a
            i = a.index('--front-exe') if '--front-exe' in a else len(a)
            a[i:i] = ['--conversation-cache-mib', '12288']
        assert e['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and c.get('parallel', 1) == 1
        assert a[a.index('--max-context') + 1] == '262144'
        made[name] = c
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
    for t, s in (('t12', 's12'), ('t11', 's11')):
        T, S = made[t], made[s]
        print(f'\n{s} against {t}:')
        for x in differ(options(T['args']), options(S['args'])) + differ(T['env'], S['env']) + differ(
                *({k: str(c.get(k)) for k in ('layer_split', 'gpu', 'drafting', 'draft_vocab')} | {'vision on the GPU': str((c.get('vision') or {}).get('gpu'))} for c in (T, S))):
            print('  ', x)
    (O / 'plan.txt').write_text('\n'.join(f'{m} {n}' for n, m, _ in PLAN) + '\n')
