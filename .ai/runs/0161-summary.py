#!/usr/bin/env python3
"""Report 0161: the R9700s reversed in c3df14 (fan and low clock: card or position), beside report 0160's same splits.

    0161-summary.py              replays (0161 reversed, 0160 usual order), per card, starts, events
    0161-summary.py quick        the two quick benches
"""
import glob, json, re, statistics as S, sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'mixed_split/tools'))
import replay_session

O = R / 'out/handoff-0161'
RUNS = [(O, 'c3df14-32r1'), (O, 'c3df14-31r'), (O, 'c3df14-30r'), (O, 'c3df14-32r2'),
        (R / 'out/handoff-0160', 'c3df14-321'), (R / 'out/handoff-0160', 'c3df14-31'), (R / 'out/handoff-0160', 'c3df14-30'),
        (R / 'out/handoff-0160', 'c3df14-322')]
TRACES = [(O, 'tr-c3df14-32'), (O, 'tr-c3df14-32r')]
PCI = {'amd:card1:0000:03:00.0': '03:00.0', 'amd:card3:0000:07:00.0': '07:00.0', 'nvidia:0:00000000:04:00.0': '4070 04:00.0'}


def pct(ref, v):
    return f'{(v / ref - 1) * 100:+.1f}%'


def position(cfg):
    """R9700 #1 / #2 per PCI address from the config's order (HIP 0 = 03:00.0, 1 = 07:00.0; checked in the logs)."""
    order = cfg['gpu'] if cfg.get('gpu_order') == 'as_given' else sorted(cfg['gpu'])
    addr = {0: '03:00.0', 1: '07:00.0'}
    return {addr[order[0]]: '#1', addr[order[1]]: '#2'}


def settle(ts, vs):
    if not ts:
        return None
    last = [v for t, v in zip(ts, vs) if t >= ts[-1] - 120]
    m = S.mean(last)
    for i in range(len(vs) - 1, -1, -1):
        if abs(vs[i] - m) > 5:
            return round(ts[min(i + 1, len(ts) - 1)] - ts[0])
    return 0


def run(out, n, timed=True):
    d = out / f'replay-{n}'
    rd = d / 'results' / n / 'replay'
    cfg = json.loads((out / 'configs' / f'{n}.json').read_text())
    pos = position(cfg)
    sj = json.loads((rd / 'summary.json').read_text())
    wu = json.loads((rd / 'warmup.json').read_text())
    req = [json.loads(l) for l in open(rd / 'requests.jsonl') if l.strip()]
    log = (d / 'run-state' / n / 'engine.log').read_text(errors='replace')
    m = sj['metrics_phases']
    pauses = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', log)]
    fl = re.search(r'front stage started .*?: layers (\d+)-(\d+) there', log)
    host = dict((c, (int(a), int(b))) for c, a, b in re.findall(r'layer split: (CUDA\d) runs layers (\d+)-(\d+)', log))
    slots = re.findall(r'expert cache (\d+) slots', log)
    hs = dict(re.findall(r'layer split: (CUDA\d) runs layers \d+-\d+, expert cache (\d+) slots', log))
    hs.setdefault('CUDA0', slots[1])
    free = re.findall(r'(?:CUDA\d: )?(\d+) MiB of VRAM free with everything loaded', log)
    probe = dict(re.findall(r'layer split: (CUDA\d) PCIe probe ([\d.]+) GB/s', log))
    ctx = re.findall(r'context (\d+) tokens', (d / 'results' / f'{n}-server.log').read_text(errors='replace'))
    r = dict(name=n, out=out.name, pos=pos, wall=sj['wall_s'], wu=(wu['prompt_tokens'], wu['wall_s'], wu['error']),
             req=sj['requests'], errors=sj['errors'], mism=sj['prompt_mismatches'], dec=sj['engine_decode_tps'],
             acc=sj['draft_acceptance_pct'], ptps=sj['prompt_tps'], pread=sj['prompt_read'], gen=sj['generated_tokens'],
             think=(m['thinking']['tps'], m['thinking']['seconds']), tool=(m['writing tool calls']['tps'], m['writing tool calls']['seconds']),
             overall=m['overall']['tps'], pauses=(len(pauses), max(pauses) if pauses else 0, sum(pauses)),
             front=f'{fl.group(1)}-{fl.group(2)}', front_slots=f"{slots[0]}/{(int(fl.group(2)) - int(fl.group(1)) + 1) * 512}",
             host={c: f'{a}-{b}, {hs[c]}/{(b - a + 1) * 512} slots' for c, (a, b) in sorted(host.items())},
             probe=probe, free=' / '.join(free), ctx=ctx[0] if ctx else '?', low=bool(re.search(r'\bLOW\b', log)),
             nonfinite=log.count('non-finite'), linkerr=log.count('front link:'), restarts=log.count('engine started') - 1,
             serial=log.count('decodes serially'), hog=log.count('hogged'),
             winfail=sum(1 for l in log.splitlines() if re.search(r'window.*fail|fail.*window', l)), cards={})
    t0, t1 = (rd / 'warmup.json').stat().st_mtime, (rd / 'summary.json').stat().st_mtime
    sysl = [json.loads(l) for l in (d / f'system-{n}.jsonl').read_text().splitlines() if l.strip()]
    first = sysl[1]
    sysl = [x for x in sysl[1:] if t0 <= x['t'] <= t1] if timed else sysl[1:]
    r['cpu'] = round(S.mean(x['cpu'] for x in sysl), 1)
    cw = [x['cpu_w'] for x in sysl if x.get('cpu_w') is not None]
    r['cpu_w'] = round(S.mean(cw), 1) if cw else 0
    for g in sysl[0]['gpu']:
        if g['name'] not in PCI:
            continue
        ss = [next(y for y in x['gpu'] if y['name'] == g['name']) for x in sysl]
        ts = [x['t'] for x in sysl]
        val = lambda k: [y.get(k) for y in ss if y.get(k) is not None]
        jk = 'junction' if val('junction') else 'temp'
        fan = [(t, y['fan_pct']) for t, y in zip(ts, ss) if y.get('fan_pct') is not None]
        hist = {}
        for _, v in fan:
            b = int(v // 5) * 5
            hist[b] = hist.get(b, 0) + 1
        busy_clk = [y['sclk_mhz'] for y in ss if (y.get('busy') or 0) >= 50 and y.get('sclk_mhz')]
        label = PCI[g['name']]
        label = f"{label} {pos[label]}" if label in pos else label
        r['cards'][label] = dict(
            busy=round(S.mean(val('busy')), 1), w=(round(S.mean(val('w')), 1), max(val('w'))),
            j=(round(S.mean(val(jk)), 1), max(val(jk))), fan=(round(S.mean(val('fan_pct')), 1), max(val('fan_pct'))) if fan else (None, None),
            settle=settle([t for t, _ in fan], [v for _, v in fan]),
            hist=' '.join(f'{b}-{b + 5}:{100 * c / len(fan):.0f}%' for b, c in sorted(hist.items()) if 100 * c / len(fan) >= 0.5),
            clk=round(S.median(busy_clk)) if busy_clk else None,
            low=round(100 * sum(1 for c in busy_clk if c < 2600) / len(busy_clk), 1) if busy_clk else None,
            vram=max(val('vram_mib')),
            start=(next(y for y in first['gpu'] if y['name'] == g['name'])))
    tot = sum(c['w'][0] for c in r['cards'].values()) + r['cpu_w']
    r['jpt'] = round(tot * r['wall'] / r['gen'], 2)
    return r


def snaps(out):
    p = out / 'start-snapshots.jsonl'
    return {x['label']: x['cards'] for x in (json.loads(l) for l in p.read_text().splitlines() if l.strip())} if p.exists() else {}


def main():
    rows = [run(o, n) for o, n in RUNS]
    new, old = rows[:4], rows[4:]
    print('## Starts (0161, R9700s reversed)\n')
    print('| Run | R9700 #1 / #2 (PCI) | 4070 layers, slots | CUDA0 (#1) | CUDA1 (#2) | PCIe probe CUDA1 | VRAM free MiB 4070 / #1 / #2 | Context | LOW |')
    print('|---|---|---|---|---|---|---|---:|---|')
    for r in rows:
        inv = {v: k for k, v in r['pos'].items()}
        print(f"| {r['name']} ({r['out'][-4:]}) | {inv['#1']} / {inv['#2']} | {r['front']}, {r['front_slots']} | {r['host'].get('CUDA0')} | {r['host'].get('CUDA1')} | "
              f"{r['probe'].get('CUDA1', '-')} | {r['free']} | {r['ctx']} | {'yes' if r['low'] else 'no'} |")
    print('\n## Replays\n')
    print('| Run | Wall s | Warm-up tokens / s | Requests | Errors | Mismatches | Decode | Thinking (s) | Tool calls (s) | Overall | Accepted | Prompt tok/s | Read | Generated | Pauses n / longest / total ms | J/token |')
    print('|---|---:|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---:|---|---:|')
    for r in rows:
        print(f"| {r['name']} ({r['out'][-4:]}) | {r['wall']} | {r['wu'][0]:,} / {r['wu'][1]} | {r['req']} | {r['errors']} | {r['mism']} | {r['dec']} | "
              f"{r['think'][0]} ({r['think'][1]:.0f}) | {r['tool'][0]} ({r['tool'][1]:.0f}) | {r['overall']} | {r['acc']}% | {r['ptps']} | {r['pread']:,} | {r['gen']:,} | "
              f"{r['pauses'][0]} / {r['pauses'][1]} / {r['pauses'][2]} | {r['jpt']} |")
    md, mp = S.mean([new[0]['dec'], new[3]['dec']]), S.mean([new[0]['ptps'], new[3]['ptps']])
    od, op = S.mean([old[0]['dec'], old[3]['dec']]), S.mean([old[0]['ptps'], old[3]['ptps']])
    print(f"\nc3df14-32r runs: decode {new[0]['dec']} / {new[3]['dec']} ({pct(new[0]['dec'], new[3]['dec'])}), prompt {new[0]['ptps']} / {new[3]['ptps']} "
          f"({pct(new[0]['ptps'], new[3]['ptps'])}); mean {md:.2f} / {mp:.1f}. Report 0160's c3df14-32 mean {od:.2f} / {op:.1f}.")
    print('\n| Run | Decode vs c3df14-32r mean | Prompt vs c3df14-32r mean | 0160 same split: decode vs its c3df14-32 mean | prompt |')
    print('|---|---:|---:|---:|---:|')
    for a, b in zip(new, old):
        print(f"| {a['name']} | {pct(md, a['dec'])} | {pct(mp, a['ptps'])} | {pct(od, b['dec'])} | {pct(op, b['ptps'])} |")
    print('\n## Per physical card, timed part (0161 reversed, then 0160 usual order)\n')
    print('| Run | Card (position) | Busy % | W avg / peak | Junction avg / peak | Fan % avg / peak | Fan settles s | Fan histogram (5-point bands, share of the timed part) | Clock busy median | Busy time < 2,600 MHz | VRAM peak MiB |')
    print('|---|---|---:|---|---|---|---:|---|---:|---:|---:|')
    for r in rows:
        for c, v in sorted(r['cards'].items()):
            print(f"| {r['name']} ({r['out'][-4:]}) | {c} | {v['busy']} | {v['w'][0]} / {v['w'][1]} | {v['j'][0]} / {v['j'][1]} | {v['fan'][0]} / {v['fan'][1]} | "
                  f"{v['settle']} | {v['hist']} | {v['clk']} | {v['low']}% | {v['vram']:.0f} |")
    print('\n| Run | #2 minus #1 W avg | 03:00.0 W / fan avg / fan peak | 07:00.0 W / fan avg / fan peak | Whole CPU % | CPU package W | J per token |')
    print('|---|---:|---|---|---:|---:|---:|')
    for r in rows:
        by = {c.split()[0]: v for c, v in r['cards'].items()}
        p1 = next(v for c, v in r['cards'].items() if c.endswith('#1'))
        p2 = next(v for c, v in r['cards'].items() if c.endswith('#2'))
        f = lambda a: f"{by[a]['w'][0]} / {by[a]['fan'][0]} / {by[a]['fan'][1]}"
        print(f"| {r['name']} ({r['out'][-4:]}) | {p2['w'][0] - p1['w'][0]:+.1f} | {f('03:00.0')} | {f('07:00.0')} | {r['cpu']} | {r['cpu_w']} | {r['jpt']} |")
    print('\n## At each start (0161 snapshots before bench_set)\n')
    sn = snaps(O)
    print('| Run | 03:00.0: edge / junction / mem °C, W, fan % (RPM) | 07:00.0 | 4070: °C, W, fan % |')
    print('|---|---|---|---|')
    for n in list(sn):
        c = sn[n]
        a = lambda k: f"{c[k].get('edge')} / {c[k].get('junction')} / {c[k].get('mem')}, {c[k]['w']}, {c[k]['fan_pct']} ({c[k]['fan_rpm']})"
        print(f"| {n} | {a('0000:03:00.0')} | {a('0000:07:00.0')} | {c['0000:04:00.0']['temp']}, {c['0000:04:00.0']['w']}, {c['0000:04:00.0']['fan_pct']} |")
    print('\n## Traced starts (--start 45 --limit 10; never compared with the untraced runs)\n')
    for o, n in TRACES:
        if (o / f'replay-{n}' / 'results' / n / 'replay' / 'summary.json').exists():
            r = run(o, n, timed=False)
            print(f"- {n}: decode {r['dec']}, accepted {r['acc']}%, generated {r['gen']}; "
                  + '; '.join(f"{c}: busy {v['busy']}%, clock busy {v['clk']} MHz ({v['low']}% below 2,600), {v['w'][0]} W" for c, v in sorted(r['cards'].items())))
    print('\n## Events\n')
    for r in rows[:4]:
        print(f"- {r['name']}: non-finite {r['nonfinite']}, window failures {r['winfail']}, front link errors {r['linkerr']}, restarts {r['restarts']}, "
              f"pauses {r['pauses'][0]} (max {r['pauses'][1]} ms, total {r['pauses'][2]} ms), penalty serial notices {r['serial']}, hogged {r['hog']}, warm-up error {r['wu'][2]}")


def quick():
    for n in ('q-c3df14-32', 'q-c3'):
        f = glob.glob(str(O / f'quick-{n}/results/{n}/*/results.json'))
        if not f:
            continue
        r = json.load(open(f[0]))['results']
        print(f'## {n}  (failures: {len(r["failures"])})')
        print('| Length | ok | Prompt tok/s median (range) | Decode after it | Drafts accepted |')
        print('|---|---:|---|---|---|')
        for k, v in list(r['prompts'].items()) + [('chat', r['chat'])]:
            q = [x for x in v['requests'] if x.get('ok')]
            p = [x['prompt_tps'] for x in q if x.get('prompt_tps')]
            d = [x['decode_tps'] for x in q if x.get('decode_tps')]
            off, acc = sum(x.get('drafts_offered') or 0 for x in q), sum(x.get('drafts_accepted') or 0 for x in q)
            m = lambda t: f'{S.median(t):,.1f} ({min(t):,.1f}-{max(t):,.1f})' if t else '-'
            print(f"| {k} | {len(q)}/{len(v['requests'])} | {m(p) if k != 'chat' else '-'} | {m(d)} | {acc}/{off} ({100 * acc / off:.0f}%) |" if off else
                  f"| {k} | {len(q)}/{len(v['requests'])} | {m(p)} | {m(d)} | - |")
        a = r['agent']['turn_decode_tps']; c = r['chat']['decode_tps']
        print(f"chat decode {c['median']} ({c['min']}-{c['max']}), agent decode {a['median']} ({a['min']}-{a['max']}; n={a['n']})\n")


quick() if sys.argv[1:2] == ['quick'] else main()
