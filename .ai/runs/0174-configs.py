#!/usr/bin/env python3
"""Report 0174, the night run on report 0173's builds with the read ahead past checkpoints on: 13 against 14 layers on the 4070 in 1+2; 14 to 17
front layers in 1+1 at 16 GB; nv, 1+1 at 16 and 32 GB and c3df14-32 on the nine slices.  From report 0171's configs.
Writes configs/, plan.txt (MODE NAME, in order) and runs.json (what 0174-runner.py replays), and prints what each config changes."""
import copy, json
from pathlib import Path
R = Path(__file__).resolve().parents[2]
O = R / 'out/handoff-0174'
S11, S12, NV = '11-1', '12', 'nv-1'
FILES = {'a': 'session-20261222T121205Z.jsonl', 'b': 'session-20261222T125524Z.jsonl', 'c': 'session-20261222T132715Z.jsonl'}
SLICES = {('a', 'early'): (0, 27), ('a', 'middle'): (35, 30), ('a', 'late'): (66, 42),       # .ai/DATA.md
          ('b', 'early'): (0, 54), ('b', 'middle'): (60, 59), ('b', 'late'): (110, 73),
          ('c', 'early'): (0, 41), ('c', 'middle'): (45, 34), ('c', 'late'): (75, 56)}
DEV = ('a', 'late')
L = lambda k: {'front-layers': k}
#        name            mode      from  change                                                slice
PLAN = [('q12-14',      'quick',  S12, {}, None),
        ('q12-13',      'quick',  S12, {**L(13), 'front-slots': 13 * 512, 'split': '31'}, None),
        ('d12-14-1',    'replay', S12, {}, DEV),
        ('d12-13',      'replay', S12, {**L(13), 'front-slots': 13 * 512, 'split': '31'}, DEV),
        ('d12-14-2',    'replay', S12, {}, DEV),
        ('q11-15',      'quick',  S11, {}, None)]
PLAN += [(f'q11-{k}',   'quick',  S11, L(k), None) for k in (14, 16, 17)]
PLAN += [('d11-15-1',   'replay', S11, {}, DEV)]
PLAN += [(f'd11-{k}',   'replay', S11, L(k), DEV) for k in (14, 16, 17)]
PLAN += [('d11-15-2',   'replay', S11, {}, DEV)]
NINE = [('nv', NV, {}), ('11-16', S11, {}), ('11-32', S11, {'reserve': 300}), ('12', S12, {})]
# late first: if the night is cut short, whole rounds over the three recordings are there
PLAN += [(f'{r}-{s}-{n}', 'replay', src, ch, (r, s)) for s in ('late', 'middle', 'early') for r in 'abc' for n, src, ch in NINE]

def host(a, key):
    """index of the host's own option (not one passed on with --front-arg)"""
    hits = [i for i, x in enumerate(a) if x == key and (i == 0 or a[i - 1] != '--front-arg')]
    assert len(hits) == 1, (key, hits)
    return hits[0]

def front(a, key):
    """index of a --front-arg option's value, or None: --front-arg KEY --front-arg VALUE"""
    hits = [i + 3 for i in range(len(a) - 3) if a[i] == a[i + 2] == '--front-arg' and a[i + 1] == key]
    assert len(hits) < 2, (key, hits)
    return hits[0] if hits else None

if __name__ == '__main__':
    (O / 'configs').mkdir(parents=True, exist_ok=True)
    runs = {}
    for name, mode, src, ch, where in PLAN:
        old = json.loads((R / f'out/handoff-0171/configs/{src}.json').read_text())
        c = copy.deepcopy(old)
        a, e = c['args'], c['env']
        c['exe'] = str(R / 'out/handoff-0173' / ('cuda' if src == NV else 'hip') / 'strata')
        if src == NV:
            e.pop('STRATA_MIXED_CKPT_AHEAD', None)
        else:
            a[host(a, '--front-exe') + 1] = str(R / 'out/handoff-0173/cuda/strata')
            e['STRATA_MIXED_CKPT_AHEAD'] = '1'
        if 'front-layers' in ch:
            a[host(a, '--front-layers') + 1] = str(ch['front-layers'])
        if src == S11:                                   # 1+1: the 4070 fills itself with the experts of its layers
            assert front(a, '--expert-cache') is None and a[host(a, '--vram-reserve-mib') + 1] == '16550'
            assert old['args'][host(old['args'], '--front-layers') + 1] == '15'
            assert e['STRATA_MIXED_RES_PATCH'] == '1' and e['STRATA_HIP_ADAPT_KERNEL_COPY'] == '1'
        if src == S12:
            assert c['layer_split'] == '32' and a[front(a, '--expert-cache')] == '7168'
        if 'front-slots' in ch:
            a[front(a, '--expert-cache')] = str(ch['front-slots'])
        if 'split' in ch:
            c['layer_split'] = ch['split']
        if 'reserve' in ch:
            a[host(a, '--vram-reserve-mib') + 1] = str(ch['reserve'])      # the whole 32 GB card, as report 0162's g4-32
        if mode == 'quick':
            e['STRATA_SPLIT_TIMING'] = '1'
        assert e['HSA_ENABLE_SDMA'] == '0' and c['drafting'] == 'mtp' and a[host(a, '--max-context') + 1] == '262144'
        c['cwd'] = str(O / 'run-state' / name)
        c['log'] = str(O / 'run-state' / name / 'engine.log')
        (O / 'configs' / f'{name}.json').write_text(json.dumps(c, indent=2) + '\n')
        if where:
            runs[name] = {'file': FILES[where[0]], 'args': '--start %d --limit %d' % SLICES[where]}
        print(f'{mode} {name}: from 0171 {src};', [(x, y) for x, y in zip(old['args'], a) if x != y and 'handoff' not in x],
              '' if c.get('layer_split') == old.get('layer_split') else f"layer_split {c['layer_split']}", runs.get(name, {}).get('args', ''))
    assert len(PLAN) == len({p[0] for p in PLAN})
    (O / 'plan.txt').write_text('\n'.join(f'{m} {n}' for n, m, *_ in PLAN) + '\n')
    (O / 'runs.json').write_text(json.dumps(runs, indent=1) + '\n')
    print(len(PLAN), 'runs')
