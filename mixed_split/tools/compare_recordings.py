#!/usr/bin/env python3
"""Compare recorded agent sessions (record_proxy.py) and their replays (replay_session.py), numbers and setting names
only: nothing of the prompts, code or tool output is printed.

  compare_recordings.py settings REC.jsonl [REC.jsonl ...] [--limit N]
      per recording: the request settings (every body field but the messages and tools, and which of them change
      between requests), the tools offered, the system prompt's and first user message's size (and a hash, to see
      whether two sessions had the same task), new and cached prompt tokens, generated tokens, the phase mix and the
      decode rate the server reported while recording.

  compare_recordings.py decode REPLAY_DIR [REPLAY_DIR ...]
      per replay (its requests.jsonl): decode tok/s by how many new prompt tokens the same request read first, and by
      the new tokens the request before it read; first half against second half of the session.
"""
import argparse
import hashlib
import json
import os
import statistics
import sys
from pathlib import Path

SKIP = {'messages', 'tools'}
REASONING_HINTS = ('reason', 'think', 'effort', 'chat_template_kwargs')


def load(path):
    recs = []
    for line in open(os.path.expanduser(path), encoding='utf-8'):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get('header') or r.get('method') != 'POST' or not r.get('request'):
            continue
        if not r.get('path', '').rstrip('/').endswith('/chat/completions'):
            continue
        recs.append(r)
    return recs


def text_of(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return '\n'.join(p.get('text', '') for p in c if isinstance(p, dict))
    return ''


def short(v, n=60):
    s = json.dumps(v, ensure_ascii=False, sort_keys=True)
    return s if len(s) <= n else s[:n - 3] + '...'


def cmd_settings(a):
    for path in a.recordings:
        recs = load(path)[: a.limit or None]
        print(f'== {Path(path).name}: {len(recs)} chat requests' + (f' (first {a.limit})' if a.limit else ''))
        if not recs:
            continue
        bodies = [json.loads(r['request']) for r in recs]
        first = bodies[0]
        keys = sorted({k for b in bodies for k in b} - SKIP)
        changing = [k for k in keys if len({short(b.get(k), 400) for b in bodies}) > 1]
        print('  settings of the first request:')
        for k in keys:
            mark = '  (changes)' if k in changing else ''
            hint = '  <- thinking' if any(h in k.lower() for h in REASONING_HINTS) else ''
            print(f'    {k} = {short(first.get(k))}{mark}{hint}')
        tools = first.get('tools') or []
        names = [((t.get('function') or {}).get('name') or t.get('name') or '?') for t in tools]
        print(f'  tools offered: {len(tools)}: {", ".join(names)}')
        msgs = first.get('messages') or []
        sys_chars = sum(len(text_of(m.get('content'))) for m in msgs if m.get('role') in ('system', 'developer'))
        users = [text_of(m.get('content')) for m in msgs if m.get('role') == 'user']
        u0 = users[0] if users else ''
        print(f'  system prompt: {sys_chars} characters; first user message: {len(u0)} characters, '
              f'sha256 {hashlib.sha256(u0.encode()).hexdigest()[:12]}')
        new, cached, gen, rates, ms = [], 0, 0, 0.0, 0.0
        mix = {'reasoning': 0, 'content': 0, 'tool_calls': 0}
        for r in recs:
            u = r.get('usage') or {}
            c = (u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
            if u.get('prompt_tokens'):
                new.append(u['prompt_tokens'] - c)
                cached += c
            gen += u.get('completion_tokens') or 0
            for k in mix:
                mix[k] += (r.get('chunks') or {}).get(k, 0)
            t = r.get('timings') or {}
            if t.get('predicted_n') and t.get('predicted_ms'):
                rates += t['predicted_n']
                ms += t['predicted_ms']
        if new:
            print(f'  new prompt tokens: {sum(new)} in all, median {statistics.median(new):.0f}, largest {max(new)} '
                  f'per request; cached {cached}')
        print(f'  generated tokens: {gen}; chunks: reasoning {mix["reasoning"]}, content {mix["content"]}, '
              f'tool calls {mix["tool_calls"]}')
        if ms:
            print(f'  decode while recording (server timings): {1000.0 * rates / ms:.1f} tok/s')


BUCKETS = [(0, 1000), (1000, 4000), (4000, 16000), (16000, 1 << 40)]


def label(lo, hi):
    k = lambda v: f'{v // 1000}K' if v else '0'
    return f'{k(lo)}-{k(hi)}' if hi < 1 << 40 else f'>{k(lo)}'


def rate(rows):
    n = sum(r['predicted_n'] for r in rows)
    ms = sum(r['predicted_ms'] for r in rows)
    return (1000.0 * n / ms, n) if ms else (None, 0)


def cmd_decode(a):
    for d in a.replays:
        f = Path(d) / 'requests.jsonl' if Path(d).is_dir() else Path(d)
        rows = [json.loads(l) for l in open(f, encoding='utf-8') if l.strip()]
        ok = [r for r in rows if r.get('predicted_n') and r.get('predicted_ms')]
        print(f'== {f.parent.name if f.name == "requests.jsonl" else f.name}: {len(ok)} requests with a decode')
        if not ok:
            continue
        tot, n = rate(ok)
        print(f'  all: {tot:.1f} tok/s ({n} tokens)')
        print('  by new prompt tokens read in the same request / in the request before:')
        prev = {r['n']: (rows[i - 1].get('prompt_n') or 0) if i else 0 for i, r in enumerate(rows)}
        for lo, hi in BUCKETS:
            same = [r for r in ok if lo <= (r.get('prompt_n') or 0) < hi]
            before = [r for r in ok if lo <= prev.get(r['n'], 0) < hi]
            s, sn = rate(same)
            b, bn = rate(before)
            fs = f'{s:6.1f} tok/s ({len(same):3d} req, {sn:6d} tok)' if s else f'{"-":>6}       ({len(same):3d} req)'
            fb = f'{b:6.1f} tok/s ({len(before):3d} req, {bn:6d} tok)' if b else f'{"-":>6}       ({len(before):3d} req)'
            print(f'    {label(lo, hi):>8}: same {fs}   before {fb}')
        h = len(ok) // 2
        r1, _ = rate(ok[:h])
        r2, _ = rate(ok[h:])
        if r1 and r2:
            print(f'  first half {r1:.1f}, second half {r2:.1f} tok/s')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('settings')
    s.add_argument('recordings', nargs='+')
    s.add_argument('--limit', type=int, default=0, help='only the first N requests')
    d = sub.add_parser('decode')
    d.add_argument('replays', nargs='+', help='replay folders (with requests.jsonl) or requests.jsonl files')
    a = ap.parse_args()
    (cmd_settings if a.cmd == 'settings' else cmd_decode)(a)


if __name__ == '__main__':
    sys.exit(main())
