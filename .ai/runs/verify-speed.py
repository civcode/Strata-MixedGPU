#!/usr/bin/env python3
"""Is the tok/s we report the speed the engine really had?  No GPU, about 3 minutes.

    verify-speed.py [YOUR_SCRIPT.py]

Strata's real server runs with a stand-in engine that writes at an exact, known speed: thinking 105.6 and tool calls 156 tok/s, 1 to 3 tokens a step as with
drafts, reading before each answer, and a pause of 0.6 s in some answers.  replay_session.py replays 14 requests against it exactly as in a benchmark.  Printed
beside the truth: phase_tps.py (our copy of the Human User's counting), phase_probe.py, the engine's figures as they reach our tables, and the receiver's clock.
YOUR_SCRIPT.py: the Human User's own script; it runs beside them with only its address and duration changed."""
import json, random, re, subprocess, sys, tempfile, threading, time
from pathlib import Path
R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R), str(R / 'mixed_split/tools')]
from serve.frontend import ChatTemplate
from serve.server import ByteTokenizer, MockEngine, Service, serve
import phase_probe, phase_tps, replay_session as rs
TH, TC, N = 105.6, 156.0, 14
random.seed(7)

def words(n):
    s = ''
    while len(s) < n:
        s += random.choice(('alpha', 'beta', 'gamma', 'delta', 'row', 'value', 'count')) + random.choice((' ', '\n', ' = '))
    return s[:n]

class Engine(MockEngine):
    truth = {'thinking': [0, 0.0], 'writing tool calls': [0, 0.0]}
    stall, n = 0.0, 0

    def generate(self, ids, max_new, sampling, cancel, embeddings=None):
        t0 = time.monotonic()
        time.sleep(.35)                                   # reading the prompt
        d0, real = time.monotonic(), max_new > 1          # max_new 1: the untimed request of --as-live
        a = self.tok.encode(words(random.choice((60, 250, 400))))
        b = self.tok.encode(f'\n</think>\n\n<tool_call>\n<function=write>\n<parameter=content>\n{words(random.choice((300, 900, 1500)))}\n</parameter>\n</function>\n</tool_call>')
        toks, i, due, ta = (a + b)[:max_new], 0, d0, d0
        Engine.n += real
        stall_at = len(a) + 200 if real and Engine.n % 4 == 0 else -1
        while i < len(toks):
            k = min(random.choice((1, 2, 3)), (len(a) if i < len(a) else len(a) + len(b)) - i, len(toks) - i)
            due += k / (TH if i < len(a) else TC)
            if i <= stall_at < i + k:
                due += .6; Engine.stall += .6
            time.sleep(max(0, due - time.monotonic()))
            yield from toks[i:i + k]
            i += k
            if i == len(a):
                ta = time.monotonic()
        end = time.monotonic()
        if real:
            for key, m, s in (('thinking', len(a), ta - d0), ('writing tool calls', len(b), end - ta)):
                Engine.truth[key][0] += m; Engine.truth[key][1] += s
        self.last = dict(generated=i, prompt_tokens=len(ids), prompt_ms=(d0 - t0) * 1000, decode_ms=(end - d0) * 1000, finish='stop', drafts_accepted=i // 2,
                         drafts_offered=i // 2 + 5, reused=0, prompt_read=len(ids))
        yield from self.tok.encode('<|im_end|>', parse_special=True)

def main():
    T = Path(tempfile.mkdtemp(prefix='verify-speed-'))
    tok = ByteTokenizer()
    httpd = serve(Service(Engine(tok, 'ok', max_context=200000), tok, ChatTemplate(R / 'serve/chat_template.jinja')), port=0)
    url = f'http://127.0.0.1:{httpd.server_address[1]}'
    tools = [{'type': 'function', 'function': {'name': 'write', 'parameters': {'type': 'object', 'properties': {'content': {'type': 'string'}}}}}]
    msgs, recs, t = [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'go'}], [], 1000.0
    for k in range(N):
        recs.append(dict(seq=k + 1, method='POST', path='/v1/chat/completions', t_start=t, t_end=t + 9,
                         request=json.dumps(dict(messages=list(msgs), tools=tools, stream=True, max_completion_tokens=49152)),
                         usage=dict(prompt_tokens=100 + k * 60, completion_tokens=1200, prompt_tokens_details=dict(cached_tokens=95 + k * 60 if k else 0)),
                         timings=dict(prompt_ms=300, predicted_ms=8000, predicted_n=1200)))
        t += 9.3
        msgs += [{'role': 'assistant', 'content': '', 'tool_calls': [{'id': f'c{k}', 'type': 'function', 'function': {'name': 'write', 'arguments': '{"content":"x"}'}}]},
                 {'role': 'tool', 'tool_call_id': f'c{k}', 'content': 'ok'}]
    (T / 'rec.jsonl').write_text('{"header":true}\n' + ''.join(json.dumps(r) + '\n' for r in recs))
    own = None
    if len(sys.argv) > 1:
        src = re.sub(r'http://127\.0\.0\.1:\d+', url, Path(sys.argv[1]).read_text())
        (T / 'own.py').write_text(re.sub(r'(?m)^DURATION = .*', 'DURATION = 900', src))
        own = subprocess.Popen([sys.executable, str(T / 'own.py')], stdout=open(T / 'own.out', 'w'))
    probe = phase_probe.Sampler(url, str(T / 'probe.jsonl')); probe.start()
    q = subprocess.run([sys.executable, str(R / 'mixed_split/tools/replay_session.py'), 'run', str(T / 'rec.jsonl'), str(T / 'out'), '--url', url, '--as-live', '--length', 'own',
                        '--sampling', 'recorded', '--sample-s', '0'], capture_output=True, text=True)
    probe.stop()
    if own:
        own.send_signal(2); own.wait()
    httpd.shutdown()
    if q.returncode:
        raise SystemExit(q.stderr[-2000:])
    rows, s = [json.loads(x) for x in open(T / 'out/requests.jsonl')], rs.summarise(T / 'out')
    ours = phase_tps.stats_of(phase_tps.load_samples(T / 'out/phase_samples.jsonl'))
    segs = phase_probe.segments([x for x in map(json.loads, open(T / 'probe.jsonl')) if 'history' not in x])
    print(f'\n{len(rows)} answers, {Engine.stall:.1f} s of pauses in them\n\n| | tokens | seconds | tok/s | against the truth |\n|---|---:|---:|---:|---:|')
    line = lambda n, m, sec, ref: print(f'| {n} | {m:,} | {sec:.2f} | {m / sec:.2f} | {100 * (m / sec / ref - 1):+.2f}% |')
    for key, name in (('thinking', 'thinking'), ('writing tool calls', 'tool call')):
        m, sec = Engine.truth[key]; ref = m / sec
        line(f'**{key}: the truth**', m, sec, ref)
        if own:
            f = re.findall(rf'^{key}\s+[\d.]+\s+(\d+)\s+([\d.]+)', (T / 'own.out').read_text(), re.M)[-1]
            line("the Human User's script", int(f[0]), float(f[1]), ref)
        line('phase_tps.py', *ours.get(key)[:2], ref)
        p = [x for x in segs if x[0] == name]
        line('phase_probe.py', sum(x[1] for x in p), sum(x[2] - x[3] for x in p), ref)
    m, sec = (sum(v[i] for v in Engine.truth.values()) for i in (0, 1)); ref = m / sec
    line('**all writing: the truth**', m, sec, ref)
    line("the engine's figures in our tables", s['generated_tokens'], s['decode_seconds'], ref)
    line("the receiver's clock", m, sum(x['seconds'] for r in rows for x in r['phases'].values()), ref)

if __name__ == '__main__':
    main()
