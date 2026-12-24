#!/usr/bin/env python3
"""Report 0180: a replay beside its recording, request by request.  Numbers only, no text of the recording.

    0180-compare.py NAME=REPLAY_DIR[,ENGINE_LOG] ...       (REPLAY_DIR holds requests.jsonl and summary.json)"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mixed_split/tools'))
import replay_session as rs
ROW = '| {} | {} | {} | {} | {} | {} | {} | {} | {} |'
print(ROW.format('run', 'requests, answer cached first', 'new tokens', 'reading s', 'written', 'decode tok/s', 'rest s', 'total s for the recorded tokens', 'prompt mismatches') + '\n|' + '---|' * 9)
for i, spec in enumerate(sys.argv[1:]):
    name, _, where = spec.partition('=')
    d, _, log = where.partition(',')
    rows = [json.loads(l) for l in open(Path(d) / 'requests.jsonl')]
    run = json.loads((Path(d) / 'summary.json').read_text())
    if i == 0:
        seqs = {r['seq'] for r in rows}
        rec = [r for r in rs.load(run['recording']) if r.get('seq') in seqs]
        live = rs.recorded(rec)
        print(ROW.format('**recorded, live**', live['requests'], live['new_tokens'], f"{live['reading']:.1f}", live['written'], f"{live['written'] / live['writing']:.1f}", f"{live['rest']:.1f}", f"{live['total']:.1f}", '-'))
    s = rs.summarise(Path(d)); t = rs.session_time(Path(d), s)
    total = t['reading'] + live['written'] / t['rate'] + t['rest']
    print(ROW.format(name, f"{len(rows)}, {sum(bool(r.get('answer_cached_first')) for r in rows)}", s['prompt_read'], f"{s['prompt_seconds']:.1f}", s['generated_tokens'], s['engine_decode_tps'],
                     f"{t['rest']:.1f}", f'{total:.1f} ({100 * (total / live["total"] - 1):+.1f}%)', s['prompt_mismatches']) + f" untimed {run.get('untimed_s', 0)} s")
    off, by = [], {r.get('seq'): r.get('usage') or {} for r in rec}
    for r in rows:
        # replays before --as-live did not store the recording's cached tokens: without this they looked free of differences
        r.setdefault('cached_recorded', (by.get(r['seq'], {}).get('prompt_tokens_details') or {}).get('cached_tokens'))
        if r.get('cached_recorded') is None or r.get('cached_tokens') is None:
            continue
        a, b = r['prompt_tokens_recorded'] - r['cached_recorded'], r['prompt_tokens'] - r['cached_tokens']
        if abs(a - b) > 64:
            off.append((r['n'], a, b, bool(r.get('answer_cached_first'))))
    print(f'\n{name}: {len(off)} requests read over 64 tokens more or fewer than live; (request, live, replay, answer cached first): {off[:12]}\n')
    if log:
        text = open(log, errors='replace').read()
        print(f"{name}: conversation cache lines: " + ', '.join(f'{k} {len(re.findall(p, text))}' for k, p in (('parked', r'conversation cache: \S+ \d+ tokens.* in [\d.]+ ms; parked='), ('skipped', r'skip parking'), ('restored', r'conversation cache: restored'), ('pin ignored', r'pin=\d+ ignored'), ('pin not kept', r'pin=\d+: ')) ) + '\n')
