#!/usr/bin/env python3
"""Replay a recorded agent session (record_proxy.py) against a freshly started Strata server, and summarise runs.

    replay_session.py run RECORDING OUT_DIR [--url http://127.0.0.1:8081] [--sampling greedy|recorded]
        [--no-pauses | --pause-scale X] [--start M [--cold]] [--limit N] [--sample-s 30] [--as-live]
    replay_session.py recorded RECORDING [--start M] [--limit N]
    replay_session.py summary OUT_DIR [OUT_DIR ...] [--ref NAME] [--tokens N] [--markdown FILE]

`run` sends the recording's chat-completion requests in order, each with its recorded body, so every replay reads the
same prompts at the same context lengths (the history inside each request already holds the replies the agent got
when it was recorded).  Changes to each request:
  - `--sampling greedy` (the default, for profiling): temperature 0, top_p 1, top_k / min_p / typical_p / seed
    removed, seed 0, so the tokens are the same in every run;  `recorded` keeps the agent's settings;
  - `max_tokens` (and `max_completion_tokens`) = the tokens the request generated when recorded, so each request
    decodes about as much as it did then; for a cancelled stream without usage, use its recorded chunk count as an
    approximate cap; chunks need not be exactly one token each;
  - `stream: true` with usage, so time to first token and Strata's timings come back.
Pauses: by default the replay waits between requests as long as the agent did (its tool runs; Strata's expert cache
adapts then); `--no-pauses` drops them, `--pause-scale` scales them.
`--as-live`: the model's own answer in a replay is not the recorded one, so the next request's history is not in the server's
cache from that answer on, and it is read again as text: 2.2 to 2.8 times the new tokens of the live session (session-0156).
With this option an untimed request first puts the recorded answer into the cache (the history up to it, one generated token,
the state there pinned with Strata's "strata_prefix"), and the timed request reads only what was new when recording.  It is
done where the recording says that the answer was in the cache then.  Its time counts nowhere; `recorded` prints the
recording's own figures, which a replay on the recording's config should reproduce.
Start the server fresh for each run (the replay begins with an empty cache, as the session did); stop it with Ctrl-C /
SIGINT afterwards.  Output in OUT_DIR: requests.jsonl (one line per request: prompt and cached tokens, generated
tokens, time to first token, prefill and decode tok/s, drafts, chunk counts per phase, whether prompt_tokens matched
the recording), samples.jsonl (memory and VRAM, agent_session.py's sampler), summary.json.

`summary` prints, per run directory: the totals in the Human User's format (requests, generated_tokens,
decode_seconds, engine_decode_tps, draft_acceptance_pct), a phase table (thinking / answering / writing tool calls:
tokens counted as stream chunks, time as the gaps before each chunk), and the median over the runs given.
Then the **session time**: how long the slice takes when every setup writes the same number of tokens, the recording's
(--tokens N: another number).  A replay's own wall time does not compare: setups write up to a fifth more or less.
Reading (measured) + writing (tokens / decode rate) + the rest of the wall time (the agent's pauses).  `--ref nv`: the
speedup against the run of that name on the same slice (b-late-nv for b-late-12), and per setup the median over the slices.
"""
import argparse, json, os, statistics, sys, threading, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from agent_session import sampler  # noqa: E402  (the memory/VRAM sampler)
import phase_tps  # noqa: E402  (the Human User's phase benchmark, from GET /metrics)

SAMPLING_DROP = ('top_k', 'min_p', 'typical_p', 'repetition_penalty', 'presence_penalty', 'frequency_penalty',
                 'logit_bias', 'n')


def load(recording):
    recs = [json.loads(l) for l in open(os.path.expanduser(recording)) if l.strip()]
    return [r for r in recs if not r.get('header') and r.get('method') == 'POST'
            and r.get('path', '').rstrip('/').endswith('/chat/completions') and r.get('request')]


def prepare(r: dict, sampling: str, length: str = 'recorded') -> bytes:
    """The request as it is sent.  `length`: 'recorded' sets max_tokens to the recorded answer's length.  The server then keeps a quarter to a half of
    that for the answer and closes the thinking early (server.py, #984), so a replay thinks about half as much as the session did (found 2026-12-25,
    report 0184: 15 to 18% of the tokens against 28%).  'own' leaves the agent's own limit, and the model ends its answer itself; only a request that the
    agent cancelled keeps the recorded length."""
    body = json.loads(r['request'])
    gen = (r.get('usage') or {}).get('completion_tokens')
    if not gen and r.get('client_cancelled'):
        gen = sum((r.get('chunks') or {}).get(k, 0) for k in ('reasoning', 'content', 'tool_calls'))
    if gen and (length == 'recorded' or r.get('client_cancelled')):
        body['max_tokens'] = int(gen)
        if 'max_completion_tokens' in body:
            body['max_completion_tokens'] = int(gen)
    if sampling == 'greedy':
        for k in SAMPLING_DROP:
            body.pop(k, None)
        body.update(temperature=0, top_p=1, seed=0)
    body['stream'] = True
    body['stream_options'] = {'include_usage': True}
    return json.dumps(body, ensure_ascii=False).encode()


def read_events(resp, res: dict, t0: float) -> None:
    """A streamed answer into `res`: the chunks' times since `t0` with their kinds, usage, timings, finish, error."""
    for line in resp:
        line = line.strip()
        if not line.startswith(b'data:') or line == b'data: [DONE]':
            continue
        ev = json.loads(line[5:])
        if ev.get('error'):
            res['error'] = ev['error']
        res['usage'] = ev.get('usage') or res['usage']
        res['timings'] = ev.get('timings') or res['timings']
        for c in ev.get('choices') or []:
            d = c.get('delta') or {}
            kind = 'reasoning' if d.get('reasoning_content') or d.get('reasoning') else \
                'tool_calls' if d.get('tool_calls') else 'content' if d.get('content') else None
            if kind:
                res['chunks'].append((round(time.monotonic() - t0, 4), kind))
            res['finish'] = c.get('finish_reason') or res['finish']


def send(url, path, raw, api_key=None):
    """One streamed request: per-chunk times and kinds, usage, timings."""
    h = {'Content-Type': 'application/json', 'Authorization': f'Bearer {api_key or "dummy"}'}
    req = urllib.request.Request(url.rstrip('/') + path, data=raw, headers=h)
    t0 = time.monotonic()
    res = dict(usage=None, timings=None, finish=None, error=None, chunks=[])
    try:
        with urllib.request.urlopen(req, timeout=7200) as resp:
            read_events(resp, res, t0)
    except Exception as e:  # noqa: BLE001 - recorded; the run goes on, the summary counts it
        res['error'] = f'{type(e).__name__}: {e}'
    res['wall_s'] = round(time.monotonic() - t0, 3)
    return res


def warm_request(allr, start, sampling):
    """The warm-up before a slice from request START: request START-1 as recorded, cut to one generated token."""
    prev = allr[start - 1]
    body = json.loads(prepare(prev, sampling))
    body['max_tokens'] = 1
    body.pop('max_completion_tokens', None)
    return prev, json.dumps(body, ensure_ascii=False).encode()


def live_pair(prev: dict, r: dict, sampling: str, length: str = 'recorded') -> tuple | None:
    """--as-live, for request `r` after `prev`: (the untimed body that puts prev's recorded answer into the cache, the timed body);
    None where `r` does not go on from prev's messages and one answer, or where the live session did not have the answer cached."""
    body = json.loads(prepare(r, sampling, length))
    old, new = json.loads(prev['request']).get('messages') or [], body.get('messages') or []
    k = len(old) + 1                                      # the history up to and with the recorded answer
    if len(new) <= k or new[:k - 1] != old or new[k - 1].get('role') != 'assistant':
        return None
    cached = ((r.get('usage') or {}).get('prompt_tokens_details') or {}).get('cached_tokens')
    before = (prev.get('usage') or {}).get('prompt_tokens')
    if cached is not None and before and cached <= before:
        return None                                       # it was read again live too (its thinking left out, say)
    body['strata_prefix'] = {'messages': k}               # resumes at the pinned state: the engine then parks nothing in the timed request
    after = {**{x: v for x, v in new[k].items() if x in ('role', 'tool_call_id', 'name')}, 'content': '.'}
    prep = {**body, 'messages': new[:k] + [after], 'max_tokens': 1}
    prep.pop('max_completion_tokens', None)
    return tuple(json.dumps(b, ensure_ascii=False).encode() for b in (prep, body))


def phases(chunks):
    """Tokens (chunks) and seconds per phase; a chunk's time is the gap since the previous chunk (the first one's
    gap is the time to first token, which is prefill, so it is left out)."""
    out = {k: [0, 0.0] for k in ('reasoning', 'content', 'tool_calls')}
    for i, (t, kind) in enumerate(chunks):
        out[kind][0] += 1
        if i:
            out[kind][1] += t - chunks[i - 1][0]
    return {k: {'chunks': v[0], 'seconds': round(v[1], 4)} for k, v in out.items()}


def cmd_run(a):
    allr = load(a.recording)
    recs = allr[a.start: a.start + a.limit if a.limit else None]   # --start: warmed up below unless --cold
    if not recs:
        raise SystemExit('replay_session: no chat-completion requests in ' + a.recording)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.start > 0 and not a.cold:
        # A slice from the middle: the request before it, untimed and cut to one generated token, so the server's
        # prompt cache holds the context the slice's first request continues; that request then reads about the new
        # tokens it read while recording, not its whole context.  Before the samplers start: not in any figure.
        prev, raw = warm_request(allr, a.start, a.sampling)
        res = send(a.url, prev['path'], raw, os.environ.get(a.api_key_env) if a.api_key_env else None)
        u = res['usage'] or {}
        (out / 'warmup.json').write_text(json.dumps(dict(request=a.start, seq=prev.get('seq'),
                                                         prompt_tokens=u.get('prompt_tokens'), wall_s=res['wall_s'],
                                                         error=res['error'])) + '\n')
        if res['error']:
            raise SystemExit(f"replay_session: the warm-up request failed: {res['error']}")
    stop = threading.Event()
    th = None
    if a.sample_s > 0:
        th = threading.Thread(target=sampler, args=(str(out / 'samples.jsonl'), a.sample_s, a.rss_match, stop), daemon=True)
        th.start()
    pth, pstop, pres = phase_tps.start_collector(a.url.rstrip('/') + '/metrics', str(out / 'phase_samples.jsonl'))
    t_run = time.time()
    errors, prep_s = 0, 0.0
    with open(out / 'requests.jsonl', 'w') as h:
        for i, r in enumerate(recs):
            raw, prep = prepare(r, a.sampling, a.length), None
            prev = recs[i - 1] if i else allr[a.start - 1] if a.start > 0 and not a.cold else None
            pair = live_pair(prev, r, a.sampling, a.length) if a.as_live and prev else None
            if pair:                                      # before the pause: the server has it to settle, as after a live answer
                t_prep = time.time()
                prep = send(a.url, r['path'], pair[0], os.environ.get(a.api_key_env) if a.api_key_env else None)
                t_prep = (t_prep, time.time())
                prep_s += t_prep[1] - t_prep[0]
                raw = pair[1]
            if i and not a.no_pauses:
                gap = (r.get('t_start') or 0) - (recs[i - 1].get('t_end') or 0)
                if gap > 0:
                    time.sleep(gap * a.pause_scale)
            t_start = time.time()
            res = send(a.url, r['path'], raw, os.environ.get(a.api_key_env) if a.api_key_env else None)
            u, t = res['usage'] or {}, res['timings'] or {}
            ru = r.get('usage') or {}
            line = dict(n=i + 1, seq=r.get('seq'), t_start=round(t_start, 3), t_end=round(time.time(), 3), t_untimed=t_prep if pair else None,
                        prompt_tokens=u.get('prompt_tokens'),
                        prompt_tokens_recorded=ru.get('prompt_tokens'),
                        prompt_matches=u.get('prompt_tokens') == ru.get('prompt_tokens') if ru.get('prompt_tokens') else None,
                        cached_tokens=(u.get('prompt_tokens_details') or {}).get('cached_tokens'),
                        cached_recorded=(ru.get('prompt_tokens_details') or {}).get('cached_tokens'),
                        prompt_ms_recorded=(r.get('timings') or {}).get('prompt_ms'),
                        answer_cached_first=bool(pair), prep_error=prep['error'] if prep else None,
                        completion_tokens=u.get('completion_tokens'), completion_recorded=ru.get('completion_tokens'),
                        ttft_s=res['chunks'][0][0] if res['chunks'] else None, wall_s=res['wall_s'],
                        prompt_tok_s=t.get('prompt_per_second'), prompt_ms=t.get('prompt_ms'), prompt_n=t.get('prompt_n'),
                        decode_tok_s=t.get('predicted_per_second'), predicted_ms=t.get('predicted_ms'),
                        predicted_n=t.get('predicted_n'), draft_n=t.get('draft_n'), draft_accepted=t.get('draft_n_accepted'),
                        phases=phases(res['chunks']), finish=res['finish'], error=res['error'])
            errors += bool(res['error']) + bool(prep and prep['error'])
            h.write(json.dumps(line) + '\n')
            h.flush()
            print(f"#{i + 1:3d}/{len(recs)} prompt {line['prompt_tokens']} (rec {line['prompt_tokens_recorded']}) "
                  f"cached {line['cached_tokens']} gen {line['completion_tokens']} ttft {line['ttft_s']} "
                  f"dec {line['decode_tok_s']}" + (f" ERROR {res['error']}" if res['error'] else ''), flush=True)
    stop.set()
    pstop.set()
    pth.join(timeout=10)
    if th:
        th.join(timeout=30)
    s = summarise(out)
    if pres.get('stats') and pres['stats'].get('overall')[2]:
        print(pres['stats'].summary())
        phase_tps.write_plot([out / 'phase_samples.jsonl'], out / 'phase_tps.html', 30)
        print(f"plot: {out / 'phase_tps.html'}")
    s.update(recording=os.path.expanduser(a.recording), sampling=a.sampling, length=a.length, pauses=not a.no_pauses,
             pause_scale=a.pause_scale, wall_s=round(time.time() - t_run - prep_s, 1), errors=errors, as_live=a.as_live, untimed_s=round(prep_s, 1))
    json.dump(s, open(out / 'summary.json', 'w'), indent=1)
    print(json.dumps({k: s[k] for k in ('requests', 'generated_tokens', 'decode_seconds', 'engine_decode_tps',
                                         'draft_acceptance_pct', 'errors')}, indent=1))
    return 0 if errors == 0 else 1


def summarise(d: Path) -> dict:
    rows = [json.loads(l) for l in open(d / 'requests.jsonl') if l.strip()]
    gen = sum(r['predicted_n'] or r['completion_tokens'] or 0 for r in rows)
    dec_s = sum((r['predicted_ms'] or 0) for r in rows) / 1000
    dn, da = sum(r['draft_n'] or 0 for r in rows), sum(r['draft_accepted'] or 0 for r in rows)
    ph = {k: {'chunks': sum(r['phases'][k]['chunks'] for r in rows), 'seconds': sum(r['phases'][k]['seconds'] for r in rows)}
          for k in ('reasoning', 'content', 'tool_calls')}
    for v in ph.values():
        v['tok_s'] = round(v['chunks'] / v['seconds'], 2) if v['seconds'] else None
    metrics = None
    if (d / 'phase_samples.jsonl').is_file():        # the Human User's measure (GET /metrics), when the run collected it
        samples = phase_tps.load_samples(d / 'phase_samples.jsonl')
        metrics = phase_tps.stats_of(samples).as_dict() if samples else None
    # prompt reading: every token read (not cached) over all prompt time, the engine's clock (DONE line: request in to
    # prompt read); the big reads weigh most.  Also the median of the requests' own rates.
    p_n = sum(r.get('prompt_n') or 0 for r in rows)
    p_s = sum(r.get('prompt_ms') or 0 for r in rows) / 1000
    p_rates = [r['prompt_tok_s'] for r in rows if r.get('prompt_tok_s')]
    return dict(requests=len(rows), generated_tokens=gen, decode_seconds=round(dec_s, 3),
                prompt_read=p_n, prompt_seconds=round(p_s, 3), prompt_tps=round(p_n / p_s, 1) if p_s else None,
                prompt_tps_median=round(statistics.median(p_rates), 1) if p_rates else None,
                engine_decode_tps=round(gen / dec_s, 2) if dec_s else None,
                draft_acceptance_pct=round(100 * da / dn, 2) if dn else None,
                prompt_mismatches=sum(1 for r in rows if r['prompt_matches'] is False),
                ttft_median_s=round(statistics.median([r['ttft_s'] for r in rows if r['ttft_s'] is not None]), 3)
                if any(r['ttft_s'] is not None for r in rows) else None,
                phases=ph, metrics_phases=metrics)


def session_time(d: Path, s: dict, tokens: int = 0) -> dict | None:
    """The slice's time for a fixed number of written tokens; None without a finished run's wall time (summary.json)."""
    try:
        run = json.loads((d / 'summary.json').read_text())
    except (OSError, ValueError):
        return None
    if not run.get('wall_s') or not s['engine_decode_tps'] or not s['prompt_seconds']:
        return None
    rows = [json.loads(l) for l in open(d / 'requests.jsonl') if l.strip()]
    work = tokens or sum(r.get('completion_recorded') or r.get('completion_tokens') or 0 for r in rows)
    rest = max(0.0, run['wall_s'] - s['prompt_seconds'] - s['decode_seconds'])
    return dict(slice=(run.get('recording'), rows[0].get('seq'), len(rows)), tokens=work, reading=s['prompt_seconds'],
                rate=s['generated_tokens'] / s['decode_seconds'], rest=rest, wall=run['wall_s'])


def session_table(times: list, ref: str | None) -> list:
    """Markdown lines for [(name, session_time())]: per run, and with a reference the speedups and their medians per setup."""
    groups = {}
    for n, t in times:
        if t:
            groups.setdefault(t['slice'], []).append((n, t))
    if not groups:
        return []
    out = ['', '| run | written tokens (the same for all) | reading s | writing s | rest (pauses) s | session time s | '
           + (f'speedup against {ref} | ' if ref else '') + 'wall time as measured s |', '|' + '---|' * (8 if ref else 7)]
    per = {}
    for runs in groups.values():
        base = next(((n, t) for n, t in runs if ref and (n == ref or n.endswith('-' + ref))), None)
        work = (base or runs[0])[1]['tokens']              # one number for the slice
        total = lambda t: t['reading'] + work / t['rate'] + t['rest']
        for n, t in runs:
            x = total(base[1]) / total(t) if base else None
            out.append(f"| {n} | {work} | {t['reading']:.0f} | {work / t['rate']:.0f} | {t['rest']:.0f} | {total(t):.0f} | "
                       + ((f'{x:.2f}x | ' if x else '- | ') if ref else '') + f"{t['wall']:.0f} |")
            if base:
                head = base[0][:len(base[0]) - len(ref)]
                per.setdefault(n[len(head):] if head and n.startswith(head) else n, []).append(x)
    if len(groups) > 1 and per:
        out += ['', f'| setup | slices | speedup against {ref}: median | range |', '|---|---|---|---|']
        out += [f'| {n} | {len(v)} | {statistics.median(v):.2f}x | {min(v):.2f}x to {max(v):.2f}x |' for n, v in per.items()]
    return out


def cmd_summary(a):
    runs = [(Path(d).name, summarise(Path(d))) for d in a.dirs]
    names = {'reasoning': 'thinking', 'content': 'answering', 'tool_calls': 'writing tool calls'}
    for _, s in runs:                                 # the phase columns: GET /metrics when collected, else stream chunks
        m = s.get('metrics_phases')
        s['_ph'] = ({'reasoning': m['thinking']['tps'], 'content': m['answering']['tps'], 'tool_calls': m['writing tool calls']['tps'],
                     'overall': m['overall']['tps'], 'src': '/metrics'} if m else
                    {k: s['phases'][k]['tok_s'] for k in ('reasoning', 'content', 'tool_calls')} | {'overall': None, 'src': 'chunks'})
    lines = ['| run | requests | generated | decode s | engine decode tok/s | draft acceptance % | ttft median s | '
             'overall tok/s | thinking tok/s | answering tok/s | tool calls tok/s | phases from | prompt read | prompt tok/s, average of all prompts | '
             'prompt tok/s, median prompt | prompt mismatches |', '|' + '---|' * 16]
    for n, s in runs:
        p = s['_ph']
        lines.append(f"| {n} | {s['requests']} | {s['generated_tokens']} | {s['decode_seconds']} | {s['engine_decode_tps']} | "
                     f"{s['draft_acceptance_pct']} | {s['ttft_median_s']} | {p['overall']} | {p['reasoning']} | {p['content']} | "
                     f"{p['tool_calls']} | {p['src']} | {s['prompt_read']} | {s['prompt_tps']} | {s['prompt_tps_median']} | "
                     f"{s['prompt_mismatches']} |")
    if len(runs) > 1:
        def m(f):
            xs = [f(s) for _, s in runs if f(s) is not None]
            return round(statistics.median(xs), 2) if xs else None
        lines.append(f"| **median** | | | | {m(lambda s: s['engine_decode_tps'])} | {m(lambda s: s['draft_acceptance_pct'])} | "
                     f"{m(lambda s: s['ttft_median_s'])} | {m(lambda s: s['_ph']['overall'])} | {m(lambda s: s['_ph']['reasoning'])} | "
                     f"{m(lambda s: s['_ph']['content'])} | {m(lambda s: s['_ph']['tool_calls'])} | | | "
                     f"{m(lambda s: s['prompt_tps'])} | | |")
    text = ('\n'.join(lines) + '\n\nPhase columns from /metrics: phase_tps.py (the Human User\'s benchmark). From chunks: '
            'stream chunks counted as tokens. ' + ', '.join(f'{k} = {v}' for k, v in names.items()) + '. Prompt tok/s: '
            'every token read (not cached) over all prompt time (the engine\'s clock, request in to prompt read); the median '
            'is of the requests\' own rates.\n')
    table = session_table([(n, session_time(Path(d), s, a.tokens)) for d, (n, s) in zip(a.dirs, runs)], a.ref)
    if table:
        text += '\n'.join(table) + ('\n\nSession time: reading as measured, writing the same number of tokens at the run\'s decode rate, and the rest of '
                                    'the wall time.  Without --as-live a replay reads 2.2 to 2.8 times the new tokens of the live session '
                                    '(session-0156), so its speedups are too large for one.\n')
    if a.markdown:
        open(a.markdown, 'w').write(text)
    print(text)
    return 0


def recorded(recs: list) -> dict:
    """The live session's own figures for these requests, as Strata reported them while recording."""
    u = [r.get('usage') or {} for r in recs]
    t = [r.get('timings') or {} for r in recs]
    new = [x['prompt_tokens'] - ((x.get('prompt_tokens_details') or {}).get('cached_tokens') or 0) for x in u if x.get('prompt_tokens')]
    ms = lambda k: sum(x.get(k) or 0 for x in t) / 1000
    # a request cut off when the agent was stopped has no figures: its time is work, not a pause, and is left out (report 0183)
    cut = sum((r.get('t_end') or 0) - (r.get('t_start') or 0) for r in recs if not r.get('timings'))
    total = (recs[-1].get('t_end') or 0) - (recs[0].get('t_start') or 0) - cut
    return dict(requests=len(recs), with_usage=len(new), new_tokens=sum(new), written=sum(x.get('completion_tokens') or 0 for x in u),
                reading=ms('prompt_ms'), writing=ms('predicted_ms'), rest=total - ms('prompt_ms') - ms('predicted_ms'), total=total)


def cmd_recorded(a):
    recs = load(a.recording)[a.start:]
    s = recorded(recs[:a.limit] if a.limit else recs)
    print('| requests | with usage | new prompt tokens | written tokens | reading s | writing s | rest (pauses) s | total s |\n|' + '---|' * 8)
    print(f"| {s['requests']} | {s['with_usage']} | {s['new_tokens']} | {s['written']} | " + ' | '.join(f'{s[k]:.0f}' for k in ('reading', 'writing', 'rest', 'total')) + ' |')
    return 0


def cmd_slice(a):
    """The requests that took `minutes` while recording (server time plus the pauses a replay keeps), from --start: the
    --limit for a replay of about that length on the recording's own config (faster configs finish sooner)."""
    recs = load(a.recording)
    t, n = 0.0, 0
    for i in range(a.start, len(recs)):
        r = recs[i]
        gap = (r.get('t_start') or 0) - (recs[i - 1].get('t_end') or 0) if i > a.start else 0.0
        step = max(0.0, (r.get('t_end') or 0) - (r.get('t_start') or 0)) + max(0.0, gap)
        if n and t + step > 60.0 * a.minutes:
            break
        t += step
        n += 1
    print(f'{a.recording}: {len(recs)} requests; from --start {a.start}: --limit {n} took {t / 60.0:.1f} min while '
          f'recording')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('recording')
    r.add_argument('out')
    r.add_argument('--url', default='http://127.0.0.1:8081')
    r.add_argument('--sampling', choices=('greedy', 'recorded'), default='greedy')
    r.add_argument('--length', choices=('recorded', 'own'), default='recorded', help="recorded: an answer is at most as long as the recorded one, which "
                   "also makes the server shorten the thinking; own: the agent's own limit, as live")
    r.add_argument('--no-pauses', action='store_true')
    r.add_argument('--pause-scale', type=float, default=1.0)
    r.add_argument('--start', type=int, default=0, help='skip the first M requests (a slice from the middle); request '
                   'M-1 is sent first, untimed and cut to one token, so the slice starts with its context cached')
    r.add_argument('--cold', action='store_true', help='--start without the warm-up: the first request reads its whole '
                   'context, as after a restart')
    r.add_argument('--limit', type=int, default=0)
    r.add_argument('--sample-s', type=float, default=30)
    r.add_argument('--rss-match', default=r'strata|server\.py|front')
    r.add_argument('--api-key-env', default=None)
    r.add_argument('--as-live', action='store_true', help='put each recorded answer into the cache first, untimed, so a request reads '
                   'what was new when recording')
    w = sub.add_parser('recorded', help="the recording's own reading, writing and total time")
    w.add_argument('recording')
    w.add_argument('--start', type=int, default=0)
    w.add_argument('--limit', type=int, default=0)
    c = sub.add_parser('slice', help='the --limit for a replay of about N minutes')
    c.add_argument('recording')
    c.add_argument('--minutes', type=float, default=10)
    c.add_argument('--start', type=int, default=0)
    s = sub.add_parser('summary')
    s.add_argument('dirs', nargs='+')
    s.add_argument('--markdown')
    s.add_argument('--ref', help='the setup the speedups are against, e.g. nv: the run of that name, or SLICE-nv')
    s.add_argument('--tokens', type=int, default=0, help='written tokens for the session time (default: as recorded)')
    a = ap.parse_args()
    return cmd_run(a) if a.cmd == 'run' else cmd_recorded(a) if a.cmd == 'recorded' else cmd_slice(a) if a.cmd == 'slice' else cmd_summary(a)


if __name__ == '__main__':
    sys.exit(main())
