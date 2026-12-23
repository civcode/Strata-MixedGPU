#!/usr/bin/env python3
"""Report 0171: does the model still know what it read, across checkpoints, a stopped prompt and a return to a saved conversation?
Long lists of made-up entries with five-digit codes; each question asks for twelve of them, spread over the whole list.

    0171-check.py --url URL --out DIR [--seed N]       (greedy, thinking off; --seed: other lists, 0 = report 0171's; writes DIR/check.json and prints one line per step)

Steps: A a list of about 60K tokens, read cold.  B the first 60% of A, then other entries: goes on from a checkpoint of A.
A2 a follow-up in A: comes back to a saved conversation (parked by B).  B2 the same for B.  C another list, the connection closed while it is
read; C2 the same request again.  A wrong code is a finding only if the run without the read ahead gets it right."""
import argparse, http.client, json, random, re, socket, time, urllib.parse, urllib.request
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument('--url', required=True); ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--entries', type=int, default=3000); ap.add_argument('--stop-after', type=float, default=5.0)
ap.add_argument('--seed', type=int, default=0)
a = ap.parse_args()
PLACES = 'harbour mill tower bridge garden station library quarry chapel market orchard lighthouse'.split()

def entries(seed, n, first=1):
    r = random.Random(seed + 10 * a.seed)
    return [(i, r.choice(PLACES), r.randint(10000, 99999)) for i in range(first, first + n)]
def doc(es):
    return 'A register of entries.\n' + '\n'.join(f'Entry {i}: the {p} has the code {c}.' for i, p, c in es)
def pick(es, n=12):                                     # spread evenly, never the first or the last
    return [es[int((k + .5) * len(es) / n)] for k in range(n)]
def ask(es):
    return 'Give the codes of these entries, one per line as "Entry N: code", nothing else: ' + ', '.join(str(i) for i, *_ in es) + '.'
def body(msgs, stream=False):
    return {'model': 'strata', 'messages': msgs, 'temperature': 0, 'max_tokens': 400, 'stream': stream,
            'chat_template_kwargs': {'enable_thinking': False}}
def post(msgs):
    rq = urllib.request.Request(a.url + '/v1/chat/completions', json.dumps(body(msgs)).encode(), {'Content-Type': 'application/json'})
    t = time.time()
    with urllib.request.urlopen(rq, timeout=600) as r:
        j = json.loads(r.read())
    u = j.get('usage') or {}
    return j['choices'][0]['message'].get('content') or '', u.get('prompt_tokens'), (u.get('prompt_tokens_details') or {}).get('cached_tokens'), time.time() - t
rows = []
def step(name, msgs, want):
    text, n, cached, s = post(msgs)
    got = {int(i): int(c) for i, c in re.findall(r'Entry\s+(\d+)\D+?(\d{5})', text)}
    wrong = [(i, c, got.get(i)) for i, _, c in want if got.get(i) != c]
    rows.append(dict(step=name, right=len(want) - len(wrong), of=len(want), wrong=wrong, prompt_tokens=n, cached_tokens=cached, seconds=round(s, 2), text=text))
    print(f'{name}: {len(want) - len(wrong)} of {len(want)} right, prompt {n}, cached {cached}, {s:.1f} s' + (f', wrong {wrong}' if wrong else ''), flush=True)
    return msgs + [{'role': 'assistant', 'content': text}]
def cut(msgs):                                          # a stream closed by the client while the prompt is read
    p = urllib.parse.urlparse(a.url)
    c = http.client.HTTPConnection(p.hostname, p.port, timeout=60)
    c.request('POST', '/v1/chat/completions', json.dumps(body(msgs, True)), {'Content-Type': 'application/json'})
    time.sleep(a.stop_after)
    if c.sock:
        c.sock.shutdown(socket.SHUT_RDWR)
    c.close()
    rows.append(dict(step='C stopped', after_s=a.stop_after))
    print(f'C: connection closed after {a.stop_after} s', flush=True)
    time.sleep(3)

A = entries(1, a.entries)
k = int(.6 * a.entries)
B = A[:k] + entries(2, a.entries - k, first=k + 1)
C = entries(3, a.entries)
u = lambda t: {'role': 'user', 'content': t}
qa, qb = pick(A), pick(B)
ma = step('A cold', [u(doc(A) + '\n\n' + ask(qa))], qa)
mb = step('B from a checkpoint of A', [u(doc(B) + '\n\n' + ask(qb))], qb)
qa2, qb2 = pick(A, 11), pick(B, 11)
step('A2 back to A', ma + [u(ask(qa2))], qa2)
step('B2 back to B', mb + [u(ask(qb2))], qb2)
mc = [u(doc(C) + '\n\n' + ask(pick(C)))]
cut(mc)
step('C2 after the stop', mc, pick(C))
a.out.mkdir(parents=True, exist_ok=True)
(a.out / 'check.json').write_text(json.dumps(rows, indent=1) + '\n')
