#!/usr/bin/env python3
"""Report 0163: the replays of session-0156c's middle slice (--start 45 --limit 34), MTP draft settings for c3df14-32:
start items, replay figures, per-phase drafts, comparisons with the two ref runs, energy per token, and per physical card over the timed part (warm-up end to summary).

    0158-summary.py OUT_DIR [NAMES...]      (default: ref1 s3 s4 s5 s6 p05 w32 ref2)
"""
import json, re, statistics as S, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mixed_split/tools'))
import replay_session

out = Path(sys.argv[1])
names = sys.argv[2:] or ['ref1', 's3', 's4', 's5', 's6', 'p05', 'w32', 'ref2']
CARD = {'amd:card1:0000:03:00.0': 'R9700 #1 03:00.0', 'amd:card3:0000:07:00.0': 'R9700 #2 07:00.0',
        'nvidia:0:00000000:04:00.0': '4070 04:00.0'}
SNAP = {'0000:03:00.0': 'R9700 #1', '0000:07:00.0': 'R9700 #2', '0000:04:00.0': '4070'}
snaps = {}
sp = out / 'start-snapshots.jsonl'
if sp.exists():
    for l in sp.read_text().splitlines():
        if l.strip():
            x = json.loads(l)
            snaps[x['label']] = x['cards']


def pct(ref, v):
    return f'{(v / ref - 1) * 100:+.1f}%'


def settle(ts, vs):
    """Seconds from the timed start until the fan stays within 5 points of its mean over the last two minutes."""
    if not ts:
        return None
    last = [v for t, v in zip(ts, vs) if t >= ts[-1] - 120]
    m = S.mean(last)
    for i in range(len(vs) - 1, -1, -1):
        if abs(vs[i] - m) > 5:
            return round(ts[min(i + 1, len(ts) - 1)] - ts[0], 0)
    return 0.0


def tpw(log):
    """Tokens per verify window, weighted over the requests' decode-timing lines."""
    w = re.findall(r'decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window', log)
    n = sum(int(a) for a, _, _ in w)
    return (round(sum(int(a) * float(t) for a, t, _ in w) / n, 3), round(sum(int(a) * float(k) for a, _, k in w) / n, 3)) if n else (None, None)


def phase_acc(req):
    """Drafts accepted in requests that are mostly thinking / mostly tool calls (by stream chunks)."""
    out = {}
    for x in req:
        ph = x.get('phases') or {}
        r, t = ph.get('reasoning', {}).get('chunks', 0), ph.get('tool_calls', {}).get('chunks', 0)
        if not (x.get('draft_n') and r + t):
            continue
        k = 'thinking' if r >= t else 'tool calls'
        a = out.setdefault(k, [0, 0, 0])
        a[0] += x['draft_accepted']; a[1] += x['draft_n']; a[2] += 1
    return {k: (round(100 * a / b, 1), n) for k, (a, b, n) in out.items()}


rows, cards = {}, {}
for n in names:
    d = out / f'replay-{n}'
    rd = d / 'results' / n / 'replay'
    if not (rd / 'summary.json').exists():
        continue
    s = replay_session.summarise(rd)
    sj = json.loads((rd / 'summary.json').read_text())
    wu = json.loads((rd / 'warmup.json').read_text())
    req = [json.loads(l) for l in open(rd / 'requests.jsonl') if l.strip()]
    log = (d / 'run-state' / n / 'engine.log').read_text(errors='replace')
    m = sj['metrics_phases']
    fl = re.search(r'front stage started .*?: layers (\d+)-(\d+) there', log)
    a, b = int(fl.group(1)), int(fl.group(2))
    host = re.findall(r'layer split: (CUDA\d) runs layers (\d+)-(\d+)', log)
    slots = re.findall(r'expert cache (\d+) slots', log)
    host_slots = {c: sl for c, sl in re.findall(r'layer split: (CUDA\d) runs layers \d+-\d+, expert cache (\d+) slots', log)}
    host_slots.setdefault('CUDA0', slots[1])   # the first host card's cache: the host's 'expert cache N slots' line
    free = re.findall(r'(?:CUDA\d: )?(\d+) MiB of VRAM free with everything loaded', log)
    ctx = re.findall(r'context (\d+) tokens', (d / 'results' / f'{n}-server.log').read_text(errors='replace'))
    pauses = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', log)]
    rows[n] = dict(
        wall=sj['wall_s'], wu_tok=wu['prompt_tokens'], wu_s=wu['wall_s'], wu_err=wu['error'], req=sj['requests'],
        errors=sj['errors'], mism=sj['prompt_mismatches'], dec=sj['engine_decode_tps'], acc=sj['draft_acceptance_pct'],
        ptps=sj['prompt_tps'], pread=sj['prompt_read'], gen=sj['generated_tokens'],
        think=(m['thinking']['tps'], m['thinking']['seconds']), tool=(m['writing tool calls']['tps'], m['writing tool calls']['seconds']),
        overall=m['overall']['tps'], max_ctx=max(x['prompt_tokens'] for x in req),
        front=f'{a}-{b}', host=', '.join(f'{c} {x}-{y}' for c, x, y in host),
        drafter='4070' if 'the MTP drafter is here' in log else 'R9700 #2',
        front_slots=f'{slots[0]} of {(b - a + 1) * 512}',
        host_slots=' / '.join(f"{host_slots.get(c, '?')} of {(int(y) - int(x) + 1) * 512}" for c, x, y in sorted(host)),
        free=' / '.join(free), ctx=ctx[0] if ctx else '?',
        low='yes' if 'LOW' in log and re.search(r'\bLOW\b', log) else 'no',
        nonfinite=log.count('non-finite'), hog=log.count('hogged'), serial=log.count('decodes serially'),
        winfail=sum(1 for l in log.splitlines() if re.search(r'window.*fail|fail.*window', l)),
        pauses=(len(pauses), max(pauses) if pauses else 0), linkerr=log.count('front link:'),
        restarts=log.count('engine started') - 1, pause_total=sum(pauses),
        settings=' '.join(re.findall(r'\b(?:spec|mtp_max|spec_min_p)=[\d.]+', (re.findall(r'^INFO .*', log, re.M) or [''])[0])),
        tpw=tpw(log), phase_acc=phase_acc(req),
        mtp_window=re.search(r'--mtp-window (\d+)', log).group(1),
        kv_vram='whole in VRAM' if 'keeping it in VRAM' in log else 'ring over a pinned host copy',
        drafter_mib=(re.findall(r'the MTP drafter is here \((\d+) MiB\)', log) or ['-'])[0],
        draft_layer=(re.findall(r'draft layer loaded, (\d+) MiB of VRAM', log) or ['-'])[0])
    if n not in snaps:   # no snapshot before this start: the system probe's first sample (before the engine loads)
        first = json.loads((d / f'system-{n}.jsonl').read_text().splitlines()[1])
        snaps[n] = {g['name'].split(':', 2)[2][-12:]: {'edge': g.get('temp'), 'junction': g.get('junction'), 'mem': g.get('mem_temp'),
                    'w': g.get('w'), 'fan_pct': g.get('fan_pct'), 'fan_rpm': g.get('fan_rpm')} if g['name'].startswith('amd')
                    else {'temp': g.get('temp'), 'w': g.get('w'), 'fan_pct': g.get('fan_pct')} for g in first['gpu']}
        snaps[n]['probe'] = True
    # the timed part: from the warm-up's end to the summary
    t0, t1 = (rd / 'warmup.json').stat().st_mtime, (rd / 'summary.json').stat().st_mtime
    sysl = [json.loads(l) for l in (d / f'system-{n}.jsonl').read_text().splitlines() if l.strip()][1:]
    sysl = [x for x in sysl if t0 <= x['t'] <= t1]
    rows[n]['cpu'] = round(S.mean(x['cpu'] for x in sysl), 1)
    cw = [x['cpu_w'] for x in sysl if x.get('cpu_w') is not None]
    rows[n]['cpu_w'] = (round(S.mean(cw), 1), round(max(cw), 1)) if cw else None
    rows[n]['mem_min'] = min(x['mem']['available'] for x in sysl)
    rows[n]['swap'] = max(x['mem']['swap_used'] for x in sysl)
    for g in sysl[0]['gpu']:
        if g['name'] not in CARD:
            continue
        ss = [next(y for y in x['gpu'] if y['name'] == g['name']) for x in sysl]
        ts = [x['t'] for x in sysl]
        val = lambda k: [y.get(k) for y in ss if y.get(k) is not None]
        mean = lambda k: round(S.mean(val(k)), 1) if val(k) else None
        peak = lambda k: max(val(k)) if val(k) else None
        jk = 'junction' if val('junction') else 'temp'
        fan = [(t, y['fan_pct']) for t, y in zip(ts, ss) if y.get('fan_pct') is not None]
        busy_clk = [y['sclk_mhz'] for y in ss if (y.get('busy') or 0) >= 50 and y.get('sclk_mhz')]
        cards[(n, CARD[g['name']])] = dict(
            busy=mean('busy'), w=(mean('w'), peak('w')), j=(mean(jk), peak(jk)), mem=peak('mem_temp'),
            fan=(mean('fan_pct'), peak('fan_pct')), rpm=(mean('fan_rpm'), peak('fan_rpm')),
            settle=settle([t for t, _ in fan], [v for _, v in fan]), clk=round(S.median(busy_clk)) if busy_clk else None)

print('## Starts\n')
print('| Run | 4070 layers | Host split | Drafter | 4070 slots (of its layers) | #1 / #2 slots (of their layers) | VRAM free MiB 4070 / #1 / #2 | Context | Max prompt | LOW |')
print('|---|---|---|---|---|---|---|---:|---:|---|')
for n, r in rows.items():
    print(f"| {n} | {r['front']} | {r['host']} | {r['drafter']} | {r['front_slots']} | {r['host_slots']} | {r['free']} | {r['ctx']} | {r['max_ctx']} | {r['low']} |")

print('\n## Replays\n')
print('| Run | Wall s | Warm-up tokens / s | Requests | Errors | Mismatches | Decode tok/s | Thinking tok/s (s) | Tool calls tok/s (s) | Overall | Drafts accepted | Prompt tok/s | Tokens read | Generated |')
print('|---|---:|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---:|')
for n, r in rows.items():
    print(f"| {n} | {r['wall']} | {r['wu_tok']:,} / {r['wu_s']} | {r['req']} | {r['errors']} | {r['mism']} | {r['dec']} | "
          f"{r['think'][0]} ({r['think'][1]:.0f}) | {r['tool'][0]} ({r['tool'][1]:.0f}) | {r['overall']} | {r['acc']}% | {r['ptps']} | {r['pread']:,} | {r['gen']:,} |")
ref = [n for n in ('ref1', 'ref2') if n in rows]
if ref:
    md, mp = S.mean(rows[n]['dec'] for n in ref), S.mean(rows[n]['ptps'] for n in ref)
    if len(ref) == 2:
        a, b = rows['ref1'], rows['ref2']
        print(f"\nref runs: decode {a['dec']} / {b['dec']} ({pct(a['dec'], b['dec'])} last vs first), "
              f"prompt {a['ptps']} / {b['ptps']} ({pct(a['ptps'], b['ptps'])}); mean {md:.2f} / {mp:.1f}")
    print('\n| Run | Decode vs ref mean | Prompt vs ref mean |')
    print('|---|---:|---:|')
    for n, r in rows.items():
        print(f"| {n} | {pct(md, r['dec'])} | {pct(mp, r['ptps'])} |")

print('\n## Per card, timed part\n')
print('| Run | Card | Busy % | W avg / peak | Junction avg / peak °C | Mem peak °C | Fan % avg / peak | RPM avg / peak | Fan settles after s | Clock busy MHz |')
print('|---|---|---:|---|---|---:|---|---|---:|---:|')
for (n, c), v in cards.items():
    f = lambda t: ' / '.join('-' if x is None else f'{x:g}' for x in t)
    print(f"| {n} | {c} | {v['busy']} | {f(v['w'])} | {f(v['j'])} | {v['mem'] if v['mem'] is not None else '-'} | {f(v['fan'])} | {f(v['rpm'])} | "
          f"{v['settle'] if v['settle'] is not None else '-'} | {v['clk'] or '-'} |")
print('\n| Run | R9700 #2 W avg minus #1 | #2 / #1 W avg | Peak fan #2 % | Whole CPU % | CPU package W avg / peak | MemAvailable min MiB | Swap peak MiB |')
print('|---|---:|---:|---:|---:|---|---:|---:|')
for n, r in rows.items():
    w1, w2 = cards[(n, 'R9700 #1 03:00.0')]['w'][0], cards[(n, 'R9700 #2 07:00.0')]['w'][0]
    print(f"| {n} | {w2 - w1:+.1f} | {w2 / w1:.2f} | {cards[(n, 'R9700 #2 07:00.0')]['fan'][1]} | {r['cpu']} | "
          f"{' / '.join(map(str, r['cpu_w'])) if r['cpu_w'] else '-'} | {r['mem_min']} | {r['swap']} |")

print('\n## Energy per generated token (estimate: three cards plus CPU package, average W over the timed part x wall s / generated)\n')
print('| Run | Cards W | CPU package W | Total W | Wall s | Generated | J per token |')
print('|---|---:|---:|---:|---:|---:|---:|')
for n, r in rows.items():
    cw = sum(v['w'][0] for (m, _), v in cards.items() if m == n)
    tot = cw + (r['cpu_w'][0] if r['cpu_w'] else 0)
    print(f"| {n} | {cw:.1f} | {r['cpu_w'][0] if r['cpu_w'] else '-'} | {tot:.1f} | {r['wall']} | {r['gen']:,} | {tot * r['wall'] / r['gen']:.2f} |")
print('\n## Drafter\n')
for n, r in rows.items():
    print(f"- {n}: {r['settings']}, window {r['mtp_window']}, K/V {r['kv_vram']}, drafter total {r['drafter_mib']} MiB, 4070 free {r['free'].split(' / ')[0]} MiB; "
          f"avg T {r['tpw'][0]}, tokens/window {r['tpw'][1]}; accepted by request kind {r['phase_acc']}")
print('\n## At each start (snapshot before bench_set; * = the system probe first sample)\n')
print('| Run | Card | Edge / junction / mem °C | W | Fan % / RPM |')
print('|---|---|---|---:|---|')
for n in rows:
    for addr, c in SNAP.items():
        v = snaps.get(n, {}).get(addr)
        if v:
            temps = ' / '.join(str(v.get(k, '-')) for k in (('edge', 'junction', 'mem') if 'edge' in v else ('temp',)))
            print(f"| {n}{'*' if snaps[n].get('probe') else ''} | {c} {addr[5:]} | {temps} | {v['w']} | {v.get('fan_pct')} / {v.get('fan_rpm', '-')} |")

print('\n## Events\n')
for n, r in rows.items():
    print(f"- {n}: non-finite {r['nonfinite']}, window failures {r['winfail']}, front link errors {r['linkerr']}, engine restarts {r['restarts']}, "
          f"pauses {r['pauses'][0]} (max {r['pauses'][1]} ms, total {r['pause_total']} ms), serial-decode (penalty) notices {r['serial']}, hogged {r['hog']}, warm-up error {r['wu_err']}")
