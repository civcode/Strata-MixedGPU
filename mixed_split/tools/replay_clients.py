#!/usr/bin/env python3
"""Several recorded agent sessions replayed at the same time against one Strata server: a multi-client load.

    replay_clients.py run OUT_DIR --client NAME=RECORDING:START[:LIMIT] [--client ...] [--minutes 10] [--url URL]
        [--no-pauses] [--sampling greedy|recorded]
    replay_clients.py compare RUN_NAME=OUT_DIR[:ENGINE_LOG] [...] [--markdown FILE]

Each client is one recording (record_proxy.py) from its request START on, sent as replay_session.py sends it: recorded
bodies, greedy, capped at the recorded length, the agent's own pauses between requests.  With `"parallel": 1` the server
answers one request at a time, so the clients take turns, each with a long conversation of its own.

**Fixed time, not fixed work.**  First every client sends the request before START, one after the other and untimed (cut to one
token), so its conversation is in the server's cache if the cache can hold it.  Then all start together, and after --minutes
every open connection is closed.  What counts is what arrived until then, so every setup runs equally long, also one that
reads a whole conversation again at every switch.  The order in which the clients get their turns differs between
setups: totals compare, single requests do not.

OUT_DIR: NAME/requests.jsonl per client, summary.json.  `compare` prints one table over the runs, with the parks, restores,
evictions, non-finite events and driver pauses of each engine log.
"""
import argparse, http.client, json, re, socket, statistics, sys, threading, time, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import phase_tps  # noqa: E402
import replay_session as rs  # noqa: E402


def parse_client(spec: str) -> dict:
    """NAME=RECORDING:START[:LIMIT]"""
    name, _, rest = spec.partition('=')
    m = re.fullmatch(r'(.+?):(\d+)(?::(\d+))?', rest)
    if not name or not re.fullmatch(r'[\w.-]+', name) or not m:
        raise SystemExit(f'replay_clients: --client {spec}: expected NAME=RECORDING:START[:LIMIT]')
    return dict(name=name, recording=m[1], start=int(m[2]), limit=int(m[3] or 0))


class Line:
    """One client's connection: a request, and a cut from another thread at the end of the time."""
    def __init__(self, url):
        self.url, self.lock, self.sock, self.over = urllib.parse.urlparse(url), threading.Lock(), None, False

    def cut(self):
        with self.lock:
            self.over = True
            if self.sock:                                  # (kept here: http.client gives its own up once the answer has begun)
                try:
                    self.sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    def send(self, path, raw):
        res = dict(usage=None, timings=None, finish=None, error=None, chunks=[])
        t0 = time.monotonic()
        conn = http.client.HTTPConnection(self.url.hostname, self.url.port, timeout=7200)
        try:
            conn.connect()
            with self.lock:
                self.sock = conn.sock
                if self.over:
                    raise ConnectionError('the time was over')
            conn.request('POST', path, body=raw, headers={'Content-Type': 'application/json', 'Authorization': 'Bearer dummy'})
            resp = conn.getresponse()
            if resp.status != 200:
                res['error'] = f'HTTP {resp.status}: {resp.read(300).decode(errors="replace")}'
            else:
                rs.read_events(resp, res, t0)
                if not res['finish'] and not self.over and not res['error']:
                    res['error'] = 'the answer ended early'
        except Exception as e:  # noqa: BLE001 - recorded; a cut at the end of the time is no error
            if not self.over:
                res['error'] = f'{type(e).__name__}: {e}'
        finally:
            with self.lock:
                self.sock = None
            conn.close()
        res.update(t0=t0, t1=time.monotonic(), cut=self.over and not res['finish'])
        return res


def new_tokens_recorded(r: dict):
    u = r.get('usage') or {}
    c = (u.get('prompt_tokens_details') or {}).get('cached_tokens')
    return u['prompt_tokens'] - c if u.get('prompt_tokens') and c is not None else None


def client(c: dict, recs: list, line: Line, out: Path, a, start: threading.Barrier, clock: dict, rows: list):
    raws = [rs.prepare(r, a.sampling) for r in recs]
    start.wait()
    t_all = clock['t0']
    with open(out / 'requests.jsonl', 'w') as h:
        for i, r in enumerate(recs):
            if i and not a.no_pauses:
                gap = (r.get('t_start') or 0) - (recs[i - 1].get('t_end') or 0)
                if gap > 0 and clock['over'].wait(gap):
                    return
            if clock['over'].is_set():
                return
            res = line.send(r['path'], raws[i])
            u, t = res['usage'] or {}, res['timings'] or {}
            ttft = res['chunks'][0][0] if res['chunks'] else None
            pms = t.get('prompt_ms')
            row = dict(n=i + 1, seq=r.get('seq'), at_s=round(res['t0'] - t_all, 3), end_s=round(res['t1'] - t_all, 3), cut=res['cut'],
                       ttft_s=ttft, wait_s=round(max(0, ttft - pms / 1000), 3) if ttft is not None and pms is not None else None,
                       chunks=len(res['chunks']), prompt_tokens=u.get('prompt_tokens'),
                       cached_tokens=(u.get('prompt_tokens_details') or {}).get('cached_tokens'),
                       prompt_n=t.get('prompt_n'), prompt_ms=pms, new_recorded=new_tokens_recorded(r),
                       completion_tokens=u.get('completion_tokens'), predicted_ms=t.get('predicted_ms'), predicted_n=t.get('predicted_n'),
                       draft_n=t.get('draft_n'), draft_accepted=t.get('draft_n_accepted'), finish=res['finish'], error=res['error'])
            rows.append(row)
            h.write(json.dumps(row) + '\n')
            h.flush()
            print(f"{c['name']} #{i + 1}: at {row['at_s']:.0f} s, waited {row['wait_s']}, first token {ttft}, prompt {row['prompt_tokens']} "
                  f"cached {row['cached_tokens']}, wrote {row['completion_tokens'] or row['chunks']}" + (' CUT' if row['cut'] else '')
                  + (f" ERROR {row['error']}" if row['error'] else ''), flush=True)
    clock['ran_out'][c['name']] = round(time.monotonic() - t_all, 1)


def med(v):
    v = [x for x in v if x is not None]
    return round(statistics.median(v), 2) if v else None


def pct(v, q):
    v = sorted(x for x in v if x is not None)
    return round(v[min(len(v) - 1, int(q * len(v)))], 2) if v else None


def totals(rows: list) -> dict:
    done = [r for r in rows if r['finish'] and not r['error']]
    reread = [max(0, (r['prompt_n'] or 0) - r['new_recorded']) for r in done if r['new_recorded'] is not None]
    pm, pn = sum(r['prompt_ms'] or 0 for r in done), sum(r['prompt_n'] or 0 for r in done)
    dm, dn = sum(r['predicted_ms'] or 0 for r in done), sum(r['predicted_n'] or 0 for r in done)
    return dict(steps=len(done), cut=sum(r['cut'] for r in rows), errors=sum(bool(r['error']) for r in rows),
                # a request cut at the end counts with the chunks that arrived (about one token each)
                written=sum((r['completion_tokens'] or 0) if r['finish'] else r['chunks'] for r in rows),
                ttft_median_s=med([r['ttft_s'] for r in done]), ttft_p90_s=pct([r['ttft_s'] for r in done], .9),
                wait_median_s=med([r['wait_s'] for r in done]), wait_p90_s=pct([r['wait_s'] for r in done], .9),
                prompt_read=pn, read_again=sum(reread), full_rereads=sum(1 for x in reread if x > 16384),
                prompt_seconds=round(pm / 1000, 1), prompt_tps=round(1000 * pn / pm, 1) if pm else None,
                decode_seconds=round(dm / 1000, 1), decode_tps=round(1000 * dn / dm, 2) if dm else None)


def cmd_run(a):
    clients = [parse_client(x) for x in a.client]
    if len({c['name'] for c in clients}) != len(clients):
        raise SystemExit('replay_clients: two clients with the same name')
    out = Path(a.out)
    work = []
    for c in clients:
        allr = rs.load(c['recording'])
        recs = allr[c['start']: c['start'] + c['limit'] if c['limit'] else None]
        if not recs:
            raise SystemExit(f"replay_clients: {c['name']}: no requests from {c['start']} on")
        (out / c['name']).mkdir(parents=True, exist_ok=True)
        work.append((c, allr, recs))
    warm = {}
    for c, allr, _ in work:                               # untimed, one after the other
        if c['start'] > 0:
            prev, raw = rs.warm_request(allr, c['start'], a.sampling)
            res = rs.send(a.url, prev['path'], raw)
            warm[c['name']] = dict(prompt_tokens=(res['usage'] or {}).get('prompt_tokens'), wall_s=res['wall_s'], error=res['error'])
            print(f"warm-up {c['name']}: {warm[c['name']]}", flush=True)
            if res['error']:
                raise SystemExit(f"replay_clients: {c['name']}: the warm-up failed: {res['error']}")
    pth, pstop, pres = phase_tps.start_collector(a.url.rstrip('/') + '/metrics', str(out / 'phase_samples.jsonl'))
    clock = dict(t0=0.0, over=threading.Event(), ran_out={})
    barrier = threading.Barrier(len(work), action=lambda: clock.update(t0=time.monotonic()))
    lines, rows = [Line(a.url) for _ in work], [[] for _ in work]
    th = [threading.Thread(target=client, args=(c, recs, lines[i], out / c['name'], a, barrier, clock, rows[i]), daemon=True)
          for i, (c, _, recs) in enumerate(work)]
    for t in th:
        t.start()
    while not clock['t0']:
        time.sleep(.01)
    end = clock['t0'] + 60 * a.minutes
    while time.monotonic() < end and any(t.is_alive() for t in th):
        time.sleep(min(.25, max(0, end - time.monotonic())))
    ran = time.monotonic() - clock['t0']
    clock['over'].set()
    for x in lines:
        x.cut()
    for t in th:
        t.join(timeout=60)
    pstop.set()
    pth.join(timeout=10)
    every = [r for x in rows for r in x]
    s = dict(minutes=round(ran / 60, 3), pauses=not a.no_pauses, sampling=a.sampling, warmup=warm, ran_out=clock['ran_out'],
             all=totals(every), clients={c['name']: dict(start=c['start'], recording=Path(c['recording']).name, **totals(rows[i]))
                                          for i, (c, _, _) in enumerate(work)})
    try:
        s['phases'] = pres['stats'].as_dict() if pres.get('stats') else None
    except Exception as e:  # noqa: BLE001 - an extra, not the result
        s['phases'] = f'{type(e).__name__}: {e}'
    s['all']['written_per_s'] = round(s['all']['written'] / ran, 2)
    s['all']['steps_per_min'] = round(s['all']['steps'] / ran * 60, 2)
    (out / 'summary.json').write_text(json.dumps(s, indent=1) + '\n')
    print(json.dumps({k: s[k] for k in ('minutes', 'ran_out', 'all')}, indent=1))
    if clock['ran_out']:
        print('NOTE: a client ran out of recorded requests before the end; the load was lighter from then on:', clock['ran_out'])
    return 0 if not s['all']['errors'] else 1


def engine_log(path: Path) -> dict:
    t = path.read_text(errors='replace')
    restored = [(int(n), kind, float(ms)) for n, kind, ms in
                re.findall(r'conversation cache: restored (\d+) tokens \((\w+)\) in ([\d.]+) ms', t)]
    skip = {}
    for why in re.findall(r'conversation cache: skip parking \((.*)\)', t):
        k = re.split(r'[;,:(]| \d', why)[0].strip()
        skip[k] = skip.get(k, 0) + 1
    pauses = [int(x) for x in re.findall(r'paused the GPU for (\d+) ms', t)]
    return dict(parked=len(re.findall(r'conversation cache: parked \d+ tokens', t)), skipped=skip, restored=len(restored),
                restore_ms_median=med([ms for *_, ms in restored]), restore_ms_max=max([ms for *_, ms in restored], default=None),
                # (the counter on the parked lines: it has the evictions for the cache's budget too, which get no line of their own; report 0172)
                evicted=max([int(x) for x in re.findall(r'conversation cache: .*? evictions=(\d+)', t)] +
                            [sum(int(x) for x in re.findall(r'conversation cache: evicted (\d+) parked', t))]),
                nonfinite=len(re.findall(r'initial non-finite logits|non-finite logits \(#879\) in', t)),
                pauses=len(pauses), pause_s=round(sum(pauses) / 1000, 1))


ROWS = [('Minutes', lambda s, e: s['minutes']), ('Steps completed', lambda s, e: s['all']['steps']), ('Steps per minute', lambda s, e: s['all']['steps_per_min']),
        ('Steps per client', lambda s, e: ' / '.join(str(c['steps']) for c in s['clients'].values())),
        ('Tokens written', lambda s, e: s['all']['written']), ('Tokens written per second, all clients', lambda s, e: s['all']['written_per_s']),
        ('First token, s: median / 90%', lambda s, e: f"{s['all']['ttft_median_s']} / {s['all']['ttft_p90_s']}"),
        ('Waiting for a turn, s: median / 90%', lambda s, e: f"{s['all']['wait_median_s']} / {s['all']['wait_p90_s']}"),
        ('Prompt tokens read', lambda s, e: s['all']['prompt_read']), ('of them read again', lambda s, e: s['all']['read_again']),
        ('Steps that read over 16K again', lambda s, e: s['all']['full_rereads']),
        ('Prompt tok/s while reading', lambda s, e: s['all']['prompt_tps']), ('Decode tok/s while writing', lambda s, e: s['all']['decode_tps']),
        ('Errors / cut at the end', lambda s, e: f"{s['all']['errors']} / {s['all']['cut']}"), ('Ran out of requests', lambda s, e: s['ran_out'] or '-'),
        ('Conversations parked', lambda s, e: e.get('parked')), ('Parks skipped', lambda s, e: '; '.join(f'{v}x {k}' for k, v in (e.get('skipped') or {}).items()) or 0),
        ('Restored', lambda s, e: e.get('restored')), ('Restore, ms: median / longest', lambda s, e: f"{e.get('restore_ms_median')} / {e.get('restore_ms_max')}"),
        ('Evicted', lambda s, e: e.get('evicted')), ('Non-finite events', lambda s, e: e.get('nonfinite')),
        ('Driver pauses: number, s', lambda s, e: f"{e.get('pauses')}, {e.get('pause_s')}")]


def cmd_compare(a):
    runs = []
    for spec in a.runs:
        name, _, rest = spec.partition('=')
        d, _, log = rest.partition(':')
        runs.append((name, json.loads((Path(d) / 'summary.json').read_text()), engine_log(Path(log)) if log else {}))
    md = ['| | ' + ' | '.join(n for n, *_ in runs) + ' |', '|---|' + '---:|' * len(runs)]
    md += [f'| {title} | ' + ' | '.join(str(f(s, e)) for _, s, e in runs) + ' |' for title, f in ROWS]
    text = '\n'.join(md) + '\n\nEngine-log counts include the warm-ups. "Read again": prompt tokens read beyond what the recording read as new.\n'
    print(text)
    if a.markdown:
        Path(a.markdown).write_text(text)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('out')
    r.add_argument('--client', action='append', required=True, metavar='NAME=RECORDING:START[:LIMIT]')
    r.add_argument('--minutes', type=float, default=10)
    r.add_argument('--url', default='http://127.0.0.1:8081')
    r.add_argument('--no-pauses', action='store_true')
    r.add_argument('--sampling', choices=('greedy', 'recorded'), default='greedy')
    c = sub.add_parser('compare')
    c.add_argument('runs', nargs='+', metavar='NAME=OUT_DIR[:ENGINE_LOG]')
    c.add_argument('--markdown')
    a = ap.parse_args()
    return cmd_run(a) if a.cmd == 'run' else cmd_compare(a)


if __name__ == '__main__':
    sys.exit(main())
