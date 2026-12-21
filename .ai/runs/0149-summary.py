#!/usr/bin/env python3
"""0149: the five replays (engine decode, phases, prompt, drafts, pipeline and gate counts, power while decoding).

    0149-summary.py OUT_DIR [NAMES...]      (default names: c3r c3n g2 g4 g6)
"""
import bisect, json, os, re, statistics as S, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mixed_split/tools'))
import replay_session

out = Path(sys.argv[1])
names = sys.argv[2:] or ['c3r', 'c3n', 'g2', 'g4', 'g6']
PIPE = re.compile(r'strata pipeline: (\d+) windows in (\d+) ms \(([\d.]+) ms/window\): (\d+) speculative, (\d+) on the path, '
                  r'(\d+) rolled back, (\d+) below the gate')
GATE = re.compile(r'drafted on for B (\d+) times, stopped at A.s drafts (\d+) times')
PAUSE = re.compile(r'paused the GPU for (\d+) ms')


def pct(a, b):
    return f'{(b / a - 1) * 100:+.1f}%' if a and b else '-'


rows = {}
for n in names:
    d = out / f'replay-{n}'
    rd = d / 'results' / n / 'replay'
    if not (rd / 'requests.jsonl').exists():
        continue
    s = replay_session.summarise(rd)
    sj = json.loads((rd / 'summary.json').read_text()) if (rd / 'summary.json').exists() else {}
    req = [json.loads(l) for l in open(rd / 'requests.jsonl') if l.strip()]
    log = (d / 'run-state' / n / 'engine.log').read_text(errors='replace')
    p = PIPE.findall(log)
    g = GATE.findall(log)
    pauses = [int(x) for x in PAUSE.findall(log)]
    m = s['metrics_phases'] or {}
    r = dict(
        wall_min=round(sj.get('wall_s', 0) / 60, 2), requests=s['requests'], gen=s['generated_tokens'],
        dec=s['engine_decode_tps'], acc=s['draft_acceptance_pct'],
        think=m.get('thinking', {}).get('tps'), answer=m.get('answering', {}).get('tps'),
        tool=m.get('writing tool calls', {}).get('tps'), overall=m.get('overall', {}).get('tps'),
        think_s=m.get('thinking', {}).get('seconds'), tool_s=m.get('writing tool calls', {}).get('seconds'),
        prompt_tps=round(sum(x['prompt_n'] or 0 for x in req) / (sum(x['prompt_ms'] or 0 for x in req) / 1000), 1),
        prompt_med=S.median([x['prompt_tok_s'] for x in req if x['prompt_tok_s']]),
        prompt_read=sum(x['prompt_n'] or 0 for x in req),
        cached=sum(x['cached_tokens'] or 0 for x in req), errors=sum(1 for x in req if x['error']),
        mism=s['prompt_mismatches'],
        windows=sum(int(x[0]) for x in p), spec=sum(int(x[3]) for x in p), onpath=sum(int(x[4]) for x in p),
        undo=sum(int(x[5]) for x in p), below=sum(int(x[6]) for x in p), pipe_ms=sum(int(x[1]) for x in p), preq=len(p),
        gate_on=sum(int(a) for a, _ in g) if g else None, gate_off=sum(int(b) for _, b in g) if g else None,
        nonfinite=len(re.findall(r'non-finite', log)), winfail=[l for l in log.splitlines() if 'fail' in l and 'mlock failed' not in l],
        pauses=(len(pauses), max(pauses) if pauses else 0),
        drafter='RTX 4070' if 'the MTP drafter is here' in log else 'R9700',
        slots=re.findall(r'expert cache (\d+) slots', log),
        prio=(re.findall(r'window stream priority [^\n]*', log) or ['-'])[0],
    )
    # power and utilisation while decoding: the probe's samples inside a /metrics generating interval
    ps = [json.loads(l) for l in open(rd / 'phase_samples.jsonl') if l.strip()]
    off = os.path.getmtime(rd / 'phase_samples.jsonl') - ps[-1]['t']
    ends = [x['t'] for x in ps]
    sysl = [json.loads(l) for l in open(d / f'system-{n}.jsonl') if l.strip()]
    acc, vram, mem, swap = {}, {}, [], []
    for x in sysl[1:]:
        mem.append(x['mem']['available'])
        swap.append(x['mem']['swap_used'])
        for gg in x['gpu']:
            vram[gg['name']] = max(vram.get(gg['name'], 0), gg.get('vram_mib') or 0)
        t = x['t'] - off
        i = bisect.bisect_left(ends, t)
        ph = ps[i]['phase'] if i < len(ps) and ps[i]['t'] - ps[i]['seconds'] - 0.01 <= t else None
        if ph is None:
            continue
        for key in (ph, 'decoding'):
            a = acc.setdefault(key, {})
            for gg in x['gpu']:
                a.setdefault(gg['name'], []).append((gg['w'], gg['busy']))
    r['power'] = {k: {c: (round(S.mean(w for w, _ in v if w is not None), 1), round(S.mean(b for _, b in v if b is not None), 1),
                          round(len(v) * 0.25)) for c, v in a.items()} for k, a in acc.items()}
    r['vram'] = vram
    r['mem_min'], r['swap_peak'] = min(mem), max(swap)
    rows[n] = r

for n, r in rows.items():
    print(f'## {n}')
    for k, v in r.items():
        print(f'  {k}: {v}')

print('\n| Config | Wall min | Engine decode tok/s | Thinking | Answering | Tool calls | Overall (/metrics) | Prompt tok/s (sum) | Drafts accepted % |')
print('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for n, r in rows.items():
    print(f"| `{n}` | {r['wall_min']} | {r['dec']} | {r['think']} | {r['answer']} | {r['tool']} | {r['overall']} | {r['prompt_tps']} | {r['acc']} |")
print('\n| Config | Windows | Speculative | On the path | Rolled back | Below theta | Gate: drafted on | Gate: stopped |')
print('|---|---:|---:|---:|---:|---:|---:|---:|')
for n, r in rows.items():
    print(f"| `{n}` | {r['windows']} | {r['spec']} | {r['onpath']} | {r['undo']} | {r['below']} | {r['gate_on'] if r['gate_on'] is not None else '-'} | {r['gate_off'] if r['gate_off'] is not None else '-'} |")
cols = ('dec', 'think', 'tool', 'answer', 'overall', 'prompt_tps')
print('\n| Comparison | ' + ' | '.join(cols) + ' |')
print('|---|' + '---:|' * len(cols))
for base in ('c3r', 'c3n'):
    for n in rows:
        if n in ('c3r', base) or base not in rows or (base == 'c3r' and n == 'c3r'):
            continue
        print(f'| `{n}` / `{base}` | ' + ' | '.join(pct(rows[base][c], rows[n][c]) for c in cols) + ' |')
