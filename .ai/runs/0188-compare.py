#!/usr/bin/env python3
"""Report 0188: the tables of the quick benchmark and of the rounds that are done.  Numbers only.

    0188-compare.py [--out OUT]          OUT: the folder with handoff-0183, -0186, -0187 and -0188 (default: out/)

A cell is the median over the rounds, with the range behind it.  The phases are tokens / seconds of the phase (phase_tps); no overall value (PROJECT.md)."""
import argparse, glob, json, re, statistics as S, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import phase_tps, replay_session as rs, system_probe as sp
ap = argparse.ArgumentParser()
ap.add_argument('--out', type=Path, default=R / 'out')
OUT = ap.parse_args().out
O = OUT / 'handoff-0188'
SETUPS = {'nv': '4070 alone', 'r9700': 'one R9700', '11-16': '1+1, 16 GB (simulated)', '11-32': '1+1, 32 GB', '12': '1+2'}
TASKS = {'cpp': 'C++', 'documents': 'Documents', 'python': 'Python', 'web': 'Web'}
PHASES = {'thinking': 'thinking', 'tool calls': 'writing tool calls', 'answering': 'answering'}

def table(head, rows):
    print('\n| ' + ' | '.join(head) + ' |\n|---|' + '---:|' * (len(head) - 1))
    for r in rows: print('| ' + ' | '.join(r) + ' |')

def cell(v, p=1):
    v = [x for x in v if x is not None]
    if not v: return '-'
    m = f'{S.median(v):,.{p}f}'
    return m if len(v) == 1 else f'{m} ({min(v):,.{p}f}-{max(v):,.{p}f})'

def live_of(task, n):
    """(recording, folder of the live session's results, its name)"""
    h, name = ('handoff-0183', f'live-{n}') if task == 'cpp' else ('handoff-0186' if task == 'documents' else 'handoff-0187', task)
    (f,) = (OUT / h / 'recordings' / name).glob('session-*.jsonl')
    return f, OUT / h / f'pi-{name}' / 'results' / name

def phases(path):
    p = phase_tps.stats_of(phase_tps.load_samples(path)).as_dict()
    return {k: ((p.get(q) or {}).get('tps'), (p.get(q) or {}).get('tokens') or 0) for k, q in PHASES.items()}

def of_run(n, task, setup):
    name = f'round{n}-{task}-{setup}'
    d = O / f'replay-{name}'
    q = d / 'results' / name / 'replay'
    if not (d / 'finished').is_file() or f'| {name} | 0 |' not in (d / 'summary.md').read_text() or not (q / 'summary.json').is_file():
        return None
    f, live = live_of(task, n)
    recs = {r['seq']: r['timings'] for r in rs.load(f) if (r.get('timings') or {}).get('predicted_ms')}      # the last request was cut off
    rows = [r for r in map(json.loads, open(q / 'requests.jsonl')) if r['seq'] in recs and r.get('prompt_ms') is not None]
    ph, was = phases(q / 'phase_samples.jsonl'), phases(live / 'phase_samples.jsonl')
    v = {f'{k} tok/s': t for k, (t, _) in ph.items()}
    v.update({f'{k}, tokens': c for k, (_, c) in ph.items()})
    pn, pms = sum(r['prompt_n'] or 0 for r in rows), sum(r['prompt_ms'] for r in rows)
    v['reading s'], v['prompts tok/s'] = pms / 1000, pn / pms * 1000
    v['new tokens'], v['live new tokens'] = pn, sum(t.get('prompt_n') or 0 for t in recs.values())
    v['live reading s'] = sum(t.get('prompt_ms') or 0 for t in recs.values()) / 1000
    v.update({f'live {k} tok/s': t for k, (t, _) in was.items()})
    v['mismatches'] = sum(r.get('prompt_matches') is False for r in rows)
    # the recorded work at this run's speeds: every setup does the same, although the model's own answers differ in length
    speed = {k: ph[k][0] or ph['thinking'][0] for k in PHASES}
    v['work min'] = (v['reading s'] + sum(c / speed[k] for k, (_, c) in was.items() if c)) / 60 if all(speed.values()) else None
    path = d / f'system-{name}.jsonl'
    test, (_, sysrows) = sp.test_of(path), sp.load(path)
    idle = O / f'system-idle-{n}.jsonl'
    base = sp.idle_cpu_w(idle) if idle.is_file() else None
    e = sp.energy(sysrows, test, base)
    v['J/tok'], v['base W'] = e and e['j_per_token'], base
    sel = [r for r in sysrows if test['t0'] <= r['t'] <= test['t1'] and not any(a <= r['t'] <= b for a, b in test['skip'])]
    snd = sp.sound_stats(sel) or {}
    v['sound median'], v['L90'], v['loudest'] = snd.get('median'), snd.get('l90'), snd.get('peak')
    v['CPU %'], v['CPU W'] = sp.avg(r.get('cpu') for r in sel), sp.avg(r.get('cpu_w') for r in sel)
    v['MemAvailable GiB'] = min(r['mem']['available'] for r in sysrows) / 1024
    v['cards'] = {}
    for card in sorted({g['name'] for r in sel for g in r['gpu']}):
        g = [x for r in sel for x in r['gpu'] if x['name'] == card]
        if max(x.get('vram_mib') or 0 for x in g) >= sp.IN_USE_MIB:
            v['cards'][card] = {'W': sp.avg(x.get('w') for x in g), 'fan %': sp.avg(x.get('fan_pct') for x in g), 'fan % peak': sp.peak(x.get('fan_pct') for x in g),
                                'hottest C': max(x.get('junction') or x.get('temp') or 0 for x in g), 'VRAM GiB peak': max(x.get('vram_mib') or 0 for x in g) / 1024}
    engine = (d / f'run-state/{name}/engine.log').read_text(errors='replace')
    both = engine + (d / f'results/{name}-server.log').read_text(errors='replace')
    p = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', engine)]
    v['events'] = f"{len(p)} / {sum(p) / 1000:.1f} s; " + ', '.join(str(len(re.findall(x, both, re.I))) for x in ('non-finite', 'window never finished', 'front link:|link error'))
    return v

# ---- the quick benchmark
print('# Quick benchmark: whole prompts, fresh, three each, thinking off')
Q = {}
for s in SETUPS:
    g = glob.glob(f'{O}/quick-{s}/results/{s}/*/results.json')
    if g: Q[s] = json.load(open(sorted(g)[-1]))['results']
if Q:
    sizes = sorted({k for r in Q.values() for k in r['prompts']}, key=lambda k: int(re.sub(r'\D', '', k)))
    ok = lambda s, k: [x for x in ((Q[s]['prompts'].get(k) or {}).get('requests') or []) if x.get('ok')]
    print('\nPrompt reading, tok/s'); table(['Length', *(SETUPS[s] for s in Q)], [[k, *(cell([x['prompt_tps'] for x in ok(s, k)], 0) for s in Q)] for k in sizes])
    print('\nFirst token, s'); table(['Length', *(SETUPS[s] for s in Q)], [[k, *(cell([x['ttft_s'] for x in ok(s, k)], 2) for s in Q)] for k in sizes])
    print('\nDecode, tok/s (very short answers)')
    a = lambda s: Q[s].get('agent', {}).get('turn_decode_tps') or {}
    table(['', *(SETUPS[s] for s in Q)], [['chat', *(cell([x['decode_tps'] for x in Q[s]['chat']['requests'] if x.get('decode_tps')]) for s in Q)],
                                         ['agent turns', *(f"{a(s)['median']} ({a(s)['min']}-{a(s)['max']})" if a(s) else '-' for s in Q)],
                                         ['failed requests', *(str(len(Q[s].get('failures') or [])) for s in Q)]])

# ---- the rounds
V = {(n, t, s): v for n in (1, 2, 3) for t in TASKS for s in SETUPS if (v := of_run(n, t, s))}
print(f'\n# Agent tasks: {len(V)} of 60 replays')
get = lambda t, s, k: [V[n, t, s][k] for n in (1, 2, 3) if (n, t, s) in V]
for t, title in TASKS.items():
    have = [s for s in SETUPS if get(t, s, 'reading s')]
    if not have: continue
    print(f"\n## {title}{' (rounds 1, 2, 3 replay three different sessions)' if t == 'cpp' else ''}")
    rows = [[lab, *(cell(get(t, s, k), p) for s in have)] for lab, k, p in (
        ('thinking, tok/s', 'thinking tok/s', 1), ('tool calls, tok/s', 'tool calls tok/s', 1))]
    few = min(min(get(t, s, 'answering, tokens')) for s in have) < 1000
    rows.append(['answering, tok/s', *(('fewer than 1,000 tokens' if few else cell(get(t, s, 'answering tok/s'))) for s in have)])
    rows += [[lab, *(cell(get(t, s, k), p) for s in have)] for lab, k, p in (
        ('Prompts, average of all, tok/s', 'prompts tok/s', 0), ('reading, s', 'reading s', 1), ('the recorded work, minutes (calculated)', 'work min', 1), ('J/tok\\*', 'J/tok', 2),
        ('sound, median dB(A)', 'sound median', 1), ('sound, L90', 'L90', 1), ('sound, loudest', 'loudest', 1))]
    table(['', *(SETUPS[s] for s in have)], rows)
    if 'nv' in have and len(have) > 1:
        print('\nAgainst the 4070 alone (per round, then the median)')
        def against(s, k, sign=1):
            r = [100 * ((V[n, t, s][k] / V[n, t, 'nv'][k]) ** sign - 1) for n in (1, 2, 3) if (n, t, s) in V and (n, t, 'nv') in V and V[n, t, s][k] and V[n, t, 'nv'][k]]
            return '-' if not r else f'{S.median(r):+.0f}%' + (f' ({min(r):+.0f} to {max(r):+.0f})' if len(r) > 1 else '')
        o = [s for s in have if s != 'nv']
        table(['', *(SETUPS[s] for s in o)], [['thinking', *(against(s, 'thinking tok/s') for s in o)], ['tool calls', *(against(s, 'tool calls tok/s') for s in o)],
                                              ['prompts', *(against(s, 'prompts tok/s') for s in o)], ['time for the recorded work', *(against(s, 'work min') for s in o)]])
bases = sorted({n: v['base W'] for (n, _, _), v in V.items() if v['base W']}.items())
if bases: print('\n' + sp.jtok_note(round(S.median(b for _, b in bases), 1)) + ' Per round: ' + ', '.join(f'{b:.1f} W' for _, b in bases) + '.')

print('\n## Machine, over all tasks and rounds')
for s in SETUPS:
    r = [v for (n, t, x), v in V.items() if x == s]
    if not r: continue
    print(f"\n{SETUPS[s]}: CPU {cell([v['CPU %'] for v in r])} %, {cell([v['CPU W'] for v in r])} W; lowest MemAvailable {min(v['MemAvailable GiB'] for v in r):.1f} GiB")
    names = sorted({c for v in r for c in v['cards']})
    keys = ('W', 'fan %', 'fan % peak', 'hottest C', 'VRAM GiB peak')
    table(['card', *keys], [[c, *(cell([v['cards'][c][k] for v in r if c in v['cards']], 1 if 'GiB' in k else 0) for k in keys)] for c in names])

print('\n## 1+2: the replay beside the live session\n\nThe C++ and documents sessions ran with split 31, Python and web with split 32.')
rows = []
for (n, t, s), v in sorted(V.items()):
    if s == '12' and all(v.get(k) for k in ('live thinking tok/s', 'live tool calls tok/s', 'live reading s')):
        d = lambda k: f"{v['live ' + k]:,.1f} / {v[k]:,.1f} ({100 * (v[k] / v['live ' + k] - 1):+.1f}%)"
        rows.append([f'{TASKS[t]}, round {n}', d('thinking tok/s'), d('tool calls tok/s'), d('reading s'), f"{100 * (v['new tokens'] / v['live new tokens'] - 1):+.1f}%"])
if rows: table(['live / replay', 'thinking tok/s', 'tool calls tok/s', 'reading s', 'new tokens'], rows)

print('\n## Every run')
table(['run', 'thinking', 'tool calls', 'reading s', 'J/tok', 'prompt mismatches', 'pauses; non-finite, window, link'],
      [[f'{n} {t} {s}', cell([v['thinking tok/s']]), cell([v['tool calls tok/s']]), cell([v['reading s']]), cell([v['J/tok']], 2), str(v['mismatches']), v['events']] for (n, t, s), v in V.items()])
