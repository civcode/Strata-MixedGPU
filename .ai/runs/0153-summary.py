#!/usr/bin/env python3
"""0153: the replays of session-0151 (engine decode, phases, prompt, drafts, pipeline and gate counts, power while decoding).

    0153-summary.py OUT_DIR [NAMES...]      (default names: c31 c3d1 c3ds1 c3ds2 c3d2 c32)
    0153-summary.py OUT_DIR --trace-power NAMES...
"""
import bisect, json, re, statistics as S, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mixed_split/tools'))
import replay_session

out = Path(sys.argv[1])
names = sys.argv[2:] or ['c31', 'c3d1', 'c3ds1', 'c3ds2', 'c3d2', 'c32']
PIPE = re.compile(r'strata pipeline: (\d+) windows in (\d+) ms \(([\d.]+) ms/window\): (\d+) speculative, (\d+) on the path, '
                  r'(\d+) rolled back, (\d+) below the gate')
GATE = re.compile(r'(\d+) drafted on for B, (\d+) stopped at A.s drafts')
PAUSE = re.compile(r'paused the GPU for (\d+) ms')


def pct(a, b):
    return f'{(b / a - 1) * 100:+.2f}%' if a and b else '-'


def probe_stats(phase_path, system_path):
    # Align the /metrics collector's relative clock to wall time at its final flushed sample.
    ps = [json.loads(l) for l in phase_path.read_text().splitlines() if l.strip()]
    off = phase_path.stat().st_mtime - ps[-1]['t'] if ps else 0
    ends = [x['t'] for x in ps]
    sysl = [json.loads(l) for l in system_path.read_text().splitlines() if l.strip()]
    acc, vram, mem, swap = {}, {}, [], []
    interval = sysl[0]['interval_s']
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
    def avg(values):
        valid = [v for v in values if v is not None]
        return round(S.mean(valid), 1) if valid else None
    power = {k: {c: (avg(w for w, _ in v), avg(b for _, b in v), round(len(v) * interval, 2))
                 for c, v in a.items()} for k, a in acc.items()}
    return dict(power=power, vram=vram, mem_min=min(mem), swap_peak=max(swap))


if names[0] == '--trace-power':
    for n in names[1:]:
        d = out / n
        print(n, probe_stats(d / 'phase_samples.jsonl', d / f'system-{n}.jsonl'))
    sys.exit(0)


rows = {}
for n in names:
    d = out / f'replay-{n}'
    rd = d / 'results' / n / 'replay'
    if not (rd / 'requests.jsonl').exists():
        continue
    s = replay_session.summarise(rd)
    sj = json.loads((rd / 'summary.json').read_text())
    info = json.loads((rd.parent / 'engine.json').read_text())
    req = [json.loads(l) for l in open(rd / 'requests.jsonl') if l.strip()]
    log = (d / 'run-state' / n / 'engine.log').read_text(errors='replace')
    p = PIPE.findall(log)
    g = GATE.findall(log)
    pauses = [int(x) for x in PAUSE.findall(log)]
    m = s['metrics_phases'] or {}
    r = dict(
        wall_s=sj['wall_s'], requests=s['requests'], gen=s['generated_tokens'],
        dec=s['engine_decode_tps'], acc=s['draft_acceptance_pct'],
        think=m.get('thinking', {}).get('tps'), answer=m.get('answering', {}).get('tps'),
        tool=m.get('writing tool calls', {}).get('tps'), overall=m.get('overall', {}).get('tps'),
        think_s=m.get('thinking', {}).get('seconds'), tool_s=m.get('writing tool calls', {}).get('seconds'),
        answer_s=m.get('answering', {}).get('seconds'),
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
        c3line=('mixed decode pipeline (STRATA_MIXED_C3=1)' in log), serial=log.count('decodes serially'),
        split=re.findall(r'layer split: layers [^\n]*|layer split: CUDA\d runs layers [^,\n]*', log)[:3],
        free=re.findall(r'(?:CUDA\d: )?\d+ MiB of VRAM free with everything loaded', log), info=re.findall(r'^INFO .*?(prefill_cap=\d+)', log, re.M),
        kv=info.get('kv_resident'), drafting=info.get('drafting'), hog=log.count('hogged'),
    )
    r.update(probe_stats(rd / 'phase_samples.jsonl', d / f'system-{n}.jsonl'))
    rows[n] = r

for n, r in rows.items():
    print(f'## {n}')
    for k, v in r.items():
        print(f'  {k}: {v}')


print('\n| Run | Wall s | Decode tok/s | Thinking tok/s (s) | Answering tok/s (s) | Tool calls tok/s (s) | Overall tok/s | Prompt tok/s | Drafts accepted | Generated |')
print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for n, r in rows.items():
    f = lambda a, b: f"{r[a]} ({r[b]:.1f})" if r.get(a) is not None and r.get(b) is not None else (str(r[a]) if r.get(a) is not None else '-')
    print(f"| {n} | {r['wall_s']:.1f} | {r['dec']} | {f('think', 'think_s')} | {f('answer', 'answer_s')} | {f('tool', 'tool_s')} | {r['overall']} | {r['prompt_tps']} | {r['acc']}% | {r['gen']} |")
print('\n| Run | Windows | Speculative | On path | Rolled back | Below theta | Gate on | Gate stopped |')
print('|---|---:|---:|---:|---:|---:|---:|---:|')
for n, r in rows.items():
    print(f"| {n} | {r['windows']} | {r['spec']} | {r['onpath']} | {r['undo']} | {r['below']} | {r['gate_on'] if r['gate_on'] is not None else '-'} | {r['gate_off'] if r['gate_off'] is not None else '-'} |")
cfg = {}
for n in rows:
    cfg.setdefault(re.sub(r'[12]$', '', n), []).append(n)
mean = lambda c, k: S.mean(rows[n][k] for n in cfg[c])
print('\n| Config | Decode values; mean | spread | Prompt values; mean | spread |')
print('|---|---|---:|---|---:|')
for c, ns in cfg.items():
    d = [rows[n]['dec'] for n in ns]; p = [rows[n]['prompt_tps'] for n in ns]
    sp = lambda v: f"{(max(v) - min(v)) / S.mean(v) * 100:.2f}%" if len(v) > 1 else '-'
    print(f"| {c} | {', '.join(map(str, d))}; {S.mean(d):.2f} | {sp(d)} | {', '.join(map(str, p))}; {S.mean(p):.1f} | {sp(p)} |")
REF = {'m (0152)': (143.11, 1694.7), '2x (0152)': (133.00, 1511.9)}
def apart(a, b, k):
    va = [rows[n][k] for n in cfg[a]]; vb = [rows[n][k] for n in cfg[b]]
    return 'yes' if max(va) < min(vb) or max(vb) < min(va) else 'no'
print('\n| Comparison | Decode (ranges apart?) | Prompt (ranges apart?) |')
print('|---|---:|---:|')
for a, b in (('c3d', 'c3'), ('c3ds', 'c3'), ('c3ds', 'c3d')):
    if a in cfg and b in cfg:
        print(f"| {a} / {b} | {pct(mean(b, 'dec'), mean(a, 'dec'))} ({apart(a, b, 'dec')}) | {pct(mean(b, 'prompt_tps'), mean(a, 'prompt_tps'))} ({apart(a, b, 'prompt_tps')}) |")
for a in cfg:
    for b, (d, p) in REF.items():
        print(f"| {a} / {b} | {pct(d, mean(a, 'dec'))} | {pct(p, mean(a, 'prompt_tps'))} |")
print('\n| Run | 4070 W / % | R9700 #1 W / % | R9700 #2 W / % | Peak VRAM MiB | MemAvailable min MiB | Swap peak MiB | Pauses (n / max ms) |')
print('|---|---|---|---|---|---:|---:|---|')
for n, r in rows.items():
    pw = r['power'].get('decoding', {})
    cell = lambda c: ' / '.join(str(x) for x in pw.get(c, ('-', '-'))[:2])
    names_ = sorted(pw, key=lambda c: (not c.startswith('nvidia'), c))
    print(f"| {n} | {' | '.join(cell(c) for c in names_)} | {r['vram']} | {r['mem_min']} | {r['swap_peak']} | {r['pauses']} |")
