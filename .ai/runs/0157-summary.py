#!/usr/bin/env python3
"""Reports 0157 and 0162: figures of replay runs of any config (4070 alone, R9700s alone, mixed).

    0157-summary.py OUT_DIR > summary-0157.md       (every finished run of OUT_DIR/plan.txt; figures.json beside it)

collect(OUT_DIR, NAME) gives one run's figures: start items, replay figures, events, and per physical card over the
timed part (from the warm-up's end, i.e. the summary's time minus the replay's wall time).

J/tok since 2026-12-25 (.ai/PROJECT.md): the cards in use and the CPU above its base draw, over the session time for the recorded number of tokens.
The base draw comes from an idle minute, IDLE=SYSTEM-idle.jsonl (default: report 0181's); reports up to 0180 counted every card and the whole CPU."""
import json, os, re, statistics as S, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mixed_split/tools'))
import replay_session, system_probe

ROOT = Path(__file__).resolve().parents[2]
IDLE = Path(os.environ.get('IDLE', ROOT / 'out/handoff-0181/system-idle.jsonl'))
BASE_W = system_probe.idle_cpu_w(IDLE) if IDLE.is_file() else None

CARDS = {'03:00.0': 'R9700 03:00.0', '07:00.0': 'R9700 07:00.0', '04:00.0': '4070 04:00.0'}
MIX = {'a-early': '75.7 / 24.2', 'a-middle': '34.8 / 65.0', 'a-late': '49.3 / 50.6',
       'b-early': '44.9 / 55.0', 'b-middle': '24.2 / 75.7', 'b-late': '27.6 / 72.2',
       'c-early': '51.4 / 48.5', 'c-middle': '35.0 / 65.0', 'c-late': '35.4 / 64.6'}


def pct(ref, v):
    return (v / ref - 1) * 100


def settle(ts, vs):
    """Seconds from the timed start until the fan stays within 5 points of its mean over the last two minutes."""
    last = [v for t, v in zip(ts, vs) if t >= ts[-1] - 120]
    m = S.mean(last)
    for i in range(len(vs) - 1, -1, -1):
        if abs(vs[i] - m) > 5:
            return round(ts[min(i + 1, len(ts) - 1)] - ts[0])
    return 0


def hist(vs):
    """Share of the samples per 5-point band of fan duty, {lower edge: percent}."""
    out = {}
    for v in vs:
        out[int(v // 5) * 5] = out.get(int(v // 5) * 5, 0) + 1
    return {k: round(100 * n / len(vs), 1) for k, n in sorted(out.items())}


def starts(log, eng):
    """Layer plan per card, slots, free VRAM and drafter, by engine device: front (4070), CUDA0, CUDA1."""
    fl = re.search(r'front stage started .*?: layers (\d+)-(\d+) there', log)
    host = {c: (int(a), int(b)) for c, a, b in re.findall(r'layer split: (CUDA\d) runs layers (\d+)-(\d+)', log)}
    slots = {c: int(s) for c, s in re.findall(r'layer split: (CUDA\d) runs layers \d+-\d+, expert cache (\d+) slots', log)}
    slots['CUDA0'] = eng['expert_slots_primary']
    free = {c or 'CUDA0': int(v) for c, v in re.findall(r'strata serve: (?:(CUDA\d): )?(\d+) MiB of VRAM free with everything loaded', log)}
    free['CUDA0'] = eng['vram_free_mib']
    first = int(fl.group(2)) + 1 if fl else 0
    host.setdefault('CUDA0', (first, 47))
    out = {}
    if fl:
        info = re.search(r'^INFO .*', log, re.M).group(0)
        g = lambda k: int(re.search(rf'\b{k}=(\d+)', info).group(1))
        a, b = int(fl.group(1)), int(fl.group(2))
        out['front'] = dict(layers=f'{a}-{b}', slots=g('expert_slots'), all=(b - a + 1) * 512, free=g('vram_free_mib'))
    for c in sorted(host):
        a, b = host[c]
        out[c] = dict(layers=f'{a}-{b}', slots=slots.get(c), all=(b - a + 1) * 512, free=free.get(c))
    out['served_by_cpu'] = sum(max(0, v['all'] - v['slots']) for v in out.values())
    front_dr = 'the MTP drafter is here' in log
    out['drafter'] = 'front (4070)' if front_dr else (re.findall(r'drafter on (CUDA-?\d)', log) or ['the only card' if len(host) == 1 and not fl else '?'])[0]
    return out


def pauses_of(log, warm):
    """(ms of the warm-up's pauses, [ms of the timed requests' pauses]).  The engine writes a request's pause line after
    its prompt line, so a line belongs to the last prompt line above it; the warm-up is the first request."""
    k, w, t = 0, 0, []
    for l in log.splitlines():
        if re.search(r'strata serve: prompt \d+ tokens = ', l):
            k += 1
        x = re.search(r'paused the GPU for (\d+) ms', l)
        if x and warm and k <= 1:
            w += int(x.group(1))
        elif x:
            t.append(int(x.group(1)))
    return w, t


def collect(out, n):
    d = out / f'replay-{n}'
    rd = d / 'results' / n / 'replay'
    sj = json.loads((rd / 'summary.json').read_text())
    s = replay_session.summarise(rd)
    eng = json.loads((d / 'results' / n / 'engine.json').read_text())
    wu = json.loads((rd / 'warmup.json').read_text()) if (rd / 'warmup.json').exists() else {}
    req = [json.loads(l) for l in open(rd / 'requests.jsonl') if l.strip()]
    log = (d / 'run-state' / n / 'engine.log').read_text(errors='replace')
    slog = (d / 'results' / f'{n}-server.log').read_text(errors='replace')
    m = sj['metrics_phases']
    ph = lambda k: (m[k]['tps'], round(m[k]['seconds'], 1), m[k].get('tokens'))
    wu_pause, pauses = pauses_of(log, bool(wu))
    t1 = (rd / 'summary.json').stat().st_mtime
    t0 = t1 - sj['wall_s'] - (sj.get('untimed_s') or 0)      # --as-live: its untimed requests lie between the timed ones
    r = dict(
        start=starts(log, eng), context=eng['context'], drafting=eng['drafting'], pool=eng['pool_workers'],
        kv_resident=eng['kv_resident'], arena_mib=eng['arena_mib'],
        minutes=(float((re.search(r'\| ' + re.escape(n) + r' \| \d+ \| ([\d.]+)', (d / 'summary.md').read_text()) or [0, 0])[1])),
        after=re.search(r'\| ' + re.escape(n) + r' \| \d+ \| [\d.]+ \| (.*) \|', (d / 'summary.md').read_text()).group(1),
        wall=sj['wall_s'], wu_tok=wu.get('prompt_tokens'), wu_s=wu.get('wall_s'), wu_err=wu.get('error'),
        req=s['requests'], errors=sj['errors'], mism=s['prompt_mismatches'], dec=s['engine_decode_tps'],
        acc=s['draft_acceptance_pct'], ptps=s['prompt_tps'], pmed=s['prompt_tps_median'], pread=s['prompt_read'],
        gen=s['generated_tokens'], dec_s=s['decode_seconds'], prompt_s=s['prompt_seconds'], ttft=s['ttft_median_s'],
        think=ph('thinking'), answer=ph('answering'), tool=ph('writing tool calls'), overall=m['overall']['tps'],
        max_prompt=max(x['prompt_tokens'] or 0 for x in req),
        low=re.findall(r'WARNING: only (\d+) MiB of VRAM free', log) + re.findall(r'.*\bLOW\b.*', log),
        nonfinite=len(re.findall(r'non-finite', log)), hogged=log.count('hogged'),
        winfail=[l[:200] for l in log.splitlines() if re.search(r'window.*(?:fail|timed out)|(?:fail|timed out).*window', l)],
        linkerr=log.count('front link:'), restarts=log.count('engine started') - 1,
        serial=log.count('decodes serially'), overflow=log.count('OVERFLOW'),
        pauses=(len(pauses), max(pauses, default=0), sum(pauses)), wu_pause=wu_pause,
        psi=(d / 'pressure-stop.txt').exists(), reader_warn=len(re.findall(r'WARNING', log + slog)))
    sysl = [json.loads(l) for l in (d / f'system-{n}.jsonl').read_text().splitlines() if l.strip()][1:]
    sysl = [x for x in sysl if t0 <= x['t'] <= t1]
    mean = lambda v: round(S.mean(v), 1) if v else None
    some = lambda f: [y for y in (f(x) for x in sysl) if y is not None]
    r['cpu'] = (mean(some(lambda x: x['cpu'])), max(some(lambda x: x['cpu'])))
    r['cpu_w'] = mean(some(lambda x: x.get('cpu_w')))
    r['mem_min'] = min(x['mem']['available'] for x in sysl)
    r['used'] = (mean([x['mem']['used'] for x in sysl]), max(x['mem']['used'] for x in sysl))
    r['swap'] = max(x['mem']['swap_used'] for x in sysl)
    grp = ('engine', 'front', 'server', 'vision')
    r['pss'] = max((sum((x['procs'].get(g) or {}).get('pss') or 0 for g in grp) for x in sysl
                    if any((x['procs'].get(g) or {}).get('pss') for g in grp)), default=None)
    r['rss'] = max(sum((x['procs'].get(g) or {}).get('rss') or 0 for g in grp) for x in sysl)
    r['cards'] = {}
    for g in sysl[0]['gpu']:
        addr = g['name'][-7:]
        if addr not in CARDS:
            continue
        ss = [(x['t'], y) for x in sysl for y in x['gpu'] if y['name'] == g['name']]
        val = lambda k: [y[k] for _, y in ss if y.get(k) is not None]
        fan = [(t, y['fan_pct']) for t, y in ss if y.get('fan_pct') is not None]
        jk = 'junction' if val('junction') else 'temp'
        clk = [y['sclk_mhz'] for _, y in ss if (y.get('busy') or 0) >= 50 and y.get('sclk_mhz')]
        r['cards'][addr] = dict(busy=mean(val('busy')), w=mean(val('w')), w_peak=max(val('w')), j=mean(val(jk)),
                                j_peak=max(val(jk)), fan=mean(val('fan_pct')), fan_peak=max(val('fan_pct')),
                                rpm=mean(val('fan_rpm')), rpm_peak=max(val('fan_rpm'), default=None),
                                vram=max(val('vram_mib')), settle=settle([t for t, _ in fan], [v for _, v in fan]),
                                hist=hist([v for _, v in fan]), clk=round(S.median(clk)) if clk else None)
    r['cards_w'] = round(sum(c['w'] for c in r['cards'].values()), 1)
    st = replay_session.session_time(rd, s)
    r['j_token'] = system_probe.joules_per_token({a: c['w'] for a, c in r['cards'].items()}, {a: c['vram'] for a, c in r['cards'].items()}, r['cpu_w'], BASE_W,
                                                 st['reading'] + st['tokens'] / st['rate'] + st['rest'], st['tokens']) if st else None
    return r


def snaps(out):
    sp = out / 'start-snapshots.jsonl'
    return {x['label']: x['cards'] for x in (json.loads(l) for l in sp.read_text().splitlines() if l.strip())} if sp.exists() else {}


def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] +
                     ['| ' + ' | '.join('-' if v is None else str(v) for v in r) + ' |' for r in rows]) + '\n'


def start_table(runs):
    rows = []
    for n, r in runs.items():
        s = r['start']
        dev = [k for k in ('front', 'CUDA0', 'CUDA1') if k in s]
        rows.append([n, ' / '.join(f"{k} {s[k]['layers']}" for k in dev), s['drafter'],
                     ' / '.join(f"{s[k]['slots']} of {s[k]['all']}" for k in dev), s['served_by_cpu'],
                     ' / '.join(str(s[k]['free']) for k in dev), r['context'], r['max_prompt'], r['pool'], r['kv_resident'],
                     ', '.join(sorted(set(r['low']))) or 'no'])
    return table(['Run', 'Layers', 'Drafter', 'Slots of its layers\' experts', 'Experts without a slot', 'VRAM free MiB', 'Context',
                  'Longest prompt', 'Pool workers', 'K/V resident', 'Low-VRAM warning (MiB)'], rows)


def replay_table(runs):
    f = lambda t: f'{t[0]} ({t[1]:.0f})' if t[1] else '-'
    return table(['Run', 'Wall s', 'Warm-up tokens / s', 'Requests', 'Errors', 'Mismatches', 'Decode tok/s', 'Thinking (s)', 'Tool calls (s)',
                  'Answering (s)', 'Overall', 'Accepted %', 'Prompt tok/s', 'median', 'Tokens read', 'Generated'],
                 [[n, r['wall'], f"{r['wu_tok']:,} / {r['wu_s']}" if r['wu_tok'] else '-', r['req'], r['errors'], r['mism'], r['dec'],
                   f(r['think']), f(r['tool']), f(r['answer']), r['overall'], r['acc'], r['ptps'], r['pmed'], f"{r['pread']:,}",
                   f"{r['gen']:,}"] for n, r in runs.items()])


def card_table(runs):
    return table(['Run', 'Card', 'Busy %', 'W avg / peak', 'Junction avg / peak', 'Fan % avg / peak', 'RPM avg / peak', 'Fan settles s',
                  'VRAM peak MiB', 'Clock busy'],
                 [[n, CARDS[a], c['busy'], f"{c['w']} / {c['w_peak']}", f"{c['j']} / {c['j_peak']}", f"{c['fan']} / {c['fan_peak']}",
                   f"{c['rpm'] or '-'} / {c['rpm_peak'] or '-'}", c['settle'], c['vram'], c['clk']]
                  for n, r in runs.items() for a, c in r['cards'].items()])


def events(runs):
    return table(['Run', 'After-run check', 'Non-finite', 'Window failures', 'Link errors', 'Restarts', 'Pauses, timed part: n / longest / total ms', 'Pauses in the warm-up ms',
                  'Serial (penalty)', 'hogged', 'K/V OVERFLOW lines', 'PSI stop', 'MemAvailable min', 'Swap peak', 'CPU % avg / peak', 'CPU W', 'J/tok\\*'],
                 [[n, r['after'], r['nonfinite'], len(r['winfail']), r['linkerr'], r['restarts'], ' / '.join(map(str, r['pauses'])),
                   r['wu_pause'], r['serial'], r['hogged'], r['overflow'], r['psi'], r['mem_min'], r['swap'], f"{r['cpu'][0]} / {r['cpu'][1]}", r['cpu_w'],
                   '-' if r['j_token'] is None else f"{r['j_token']:.2f}"] for n, r in runs.items()]) + (f'\n{system_probe.jtok_note(BASE_W)}\n' if BASE_W is not None else '')


def main():
    out = Path(sys.argv[1])
    plan = (out / 'plan.txt').read_text().split()
    runs = {n: collect(out, n) for n in plan if (out / f'replay-{n}' / 'results' / n / 'replay' / 'summary.json').exists()
            and (out / f'replay-{n}' / 'finished').exists()}
    (out / 'figures.json').write_text(json.dumps(runs, indent=1))
    print(f'{len(runs)} of {len(plan)} runs\n\n## Starts\n\n' + start_table(runs))
    print('## Replays\n\n' + replay_table(runs))
    pairs = {'1+1': ('g4', 'nv'), '1+2': ('c3df14-32', '2x')}
    diff = {p: {} for p in pairs}
    for p, (x, ref) in pairs.items():
        for s in MIX:
            a, b = runs.get(f'{s}-{x}'), runs.get(f'{s}-{ref}')
            if a and b:
                diff[p][s] = (pct(b['dec'], a['dec']), pct(b['ptps'], a['ptps']))
    print('## Per slice\n\n' + table(['Slice', 'Thinking / tool calls %', 'g4 vs nv: decode', 'prompt', 'c3df14-32 vs 2x: decode', 'prompt'],
          [[s, MIX[s]] + [f'{diff[p][s][i]:+.1f}%' if s in diff[p] else '-' for p in pairs for i in (0, 1)] for s in MIX]))
    med = {}
    for p in pairs:
        v = list(diff[p].values())
        if not v:
            continue
        med[p] = tuple(S.median(x[i] for x in v) for i in (0, 1))
        print(f"- {p}: median decode {med[p][0]:+.2f}%, prompt {med[p][1]:+.2f}%; range decode {min(x[0] for x in v):+.1f} to "
              f"{max(x[0] for x in v):+.1f}, prompt {min(x[1] for x in v):+.1f} to {max(x[1] for x in v):+.1f} ({len(v)} slices)")
        for label, keys in [('recording', 'abc'), ('segment', ('early', 'middle', 'late'))]:
            for k in keys:
                w = [x for s, x in diff[p].items() if k in s.split('-')]
                if w:
                    print(f"  - {label} {k}: decode {', '.join(f'{x[0]:+.1f}' for x in w)} (median {S.median(x[0] for x in w):+.1f}); "
                          f"prompt {', '.join(f'{x[1]:+.1f}' for x in w)} (median {S.median(x[1] for x in w):+.1f})")
    print('\n## Slice rule (handoff 0162)\n')
    mm = [n for n, r in runs.items() if r['mism']]
    print(f'1. prompt mismatches: {mm or "none"}')
    ok2 = True
    rows = []
    for c in ('nv', 'g4', '2x', 'c3df14-32'):
        a, b = runs.get(f'c-middle-{c}'), runs.get(f'c-middle2-{c}')
        if a and b:
            sp = pct(a['dec'], b['dec'])
            sp_max = abs(a['dec'] - b['dec']) / min(a['dec'], b['dec']) * 100
            ok2 &= sp_max <= 3
            rows.append([c, a['dec'], b['dec'], f'{sp:+.2f}%', a['ptps'], b['ptps'], f"{pct(a['ptps'], b['ptps']):+.2f}%"])
        else:
            ok2 = False
    print('2. spread on c-middle:\n\n' + table(['Config', 'Decode 1', 'Decode 2', 'Difference', 'Prompt 1', 'Prompt 2', 'Difference'], rows))
    if len(med) == 2:
        rows, cand = [], {}
        for s in MIX:
            if any(s not in diff[p] for p in pairs):
                continue
            dd = [abs(diff[p][s][i] - med[p][i]) for p in pairs for i in (0, 1)]
            inside = all(dd[k] <= (3 if k % 2 == 0 else 10) for k in range(4))
            score = sum(dd[k] / (3 if k % 2 == 0 else 10) for k in range(4))
            if inside:
                cand[s] = score
            rows.append([s, *(f'{x:.2f}' for x in dd), 'yes' if inside else 'no', f'{score:.3f}'])
        print('3. distance to the medians, points:\n\n' + table(['Slice', '1+1 decode', '1+1 prompt', '1+2 decode', '1+2 prompt', 'meets (3)', 'Sum'], rows))
        full = len(runs) == len(plan)
        concl = full and not mm and ok2 and bool(cand)
        best = min(cand.values()) if cand else None
        tied = [s for s, v in cand.items() if abs(v - best) < 1e-9] if cand else []
        pick = ('c-middle' if 'c-middle' in tied else tied[0]) if concl else 'c-middle'
        print(f'conclusive: {concl} (all runs {full}, no mismatches {not mm}, spread {ok2}, candidates {sorted(cand, key=cand.get)}); slice for 0162: {pick}')
    print('\n## Cards, timed part\n\n' + card_table(runs))
    print('## Events and machine\n\n' + events(runs))
    print('## At each start (snapshot before the start)\n\n' + table(['Run', 'Card', 'Temperature (edge / junction / mem, or core)', 'W', 'Fan %'],
          [[n, CARDS[a[5:]], ' / '.join(str(c[k]) for k in ('edge', 'junction', 'mem', 'temp') if k in c), c['w'], c['fan_pct']]
           for n, cs in snaps(out).items() for a, c in cs.items() if a[5:] in CARDS]))


if __name__ == '__main__':
    main()
