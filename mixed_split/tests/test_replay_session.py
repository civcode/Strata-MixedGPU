import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import replay_session


def test_cancelled_stream_without_usage_is_capped_by_chunks():
    rec = {"request": json.dumps({"max_completion_tokens": 49152}), "client_cancelled": True,
           "chunks": {"reasoning": 2, "content": 1, "tool_calls": 3}}
    body = json.loads(replay_session.prepare(rec, "greedy"))
    assert body["max_tokens"] == 6
    assert body["max_completion_tokens"] == 6


def test_recorded_usage_takes_precedence_over_chunks():
    rec = {"request": "{}", "client_cancelled": True,
           "usage": {"completion_tokens": 9}, "chunks": {"reasoning": 2}}
    assert json.loads(replay_session.prepare(rec, "greedy"))["max_tokens"] == 9


def test_uncancelled_missing_usage_is_unchanged():
    rec = {"request": json.dumps({"max_tokens": 20}), "chunks": {"reasoning": 2}}
    assert json.loads(replay_session.prepare(rec, "greedy"))["max_tokens"] == 20


def test_warm_up_is_the_request_before_the_slice_cut_to_one_token():
    allr = [{"path": "/v1/chat/completions", "request": json.dumps({"messages": [{"role": "user", "content": str(i)}],
                                                                     "max_completion_tokens": 100, "top_k": 20}),
             "usage": {"completion_tokens": 50}} for i in range(3)]
    prev, raw = replay_session.warm_request(allr, 2, "greedy")
    body = json.loads(raw)
    assert prev is allr[1]
    assert body["messages"][0]["content"] == "1"
    assert body["max_tokens"] == 1 and "max_completion_tokens" not in body
    assert body["temperature"] == 0 and "top_k" not in body


def test_summary_prompt_rate_weights_the_big_reads(tmp_path):
    rows = [dict(predicted_n=10, completion_tokens=10, predicted_ms=100, draft_n=0, draft_accepted=0, prompt_matches=True,
                 ttft_s=0.1, prompt_n=n, prompt_ms=ms, prompt_tok_s=round(n / (ms / 1000), 1),
                 phases={k: {'chunks': 0, 'seconds': 0} for k in ('reasoning', 'content', 'tool_calls')})
            for n, ms in ((100, 100), (10000, 2000))]
    (tmp_path / 'requests.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = replay_session.summarise(tmp_path)
    assert s['prompt_read'] == 10100
    assert s['prompt_tps'] == round(10100 / 2.1, 1)          # the big read weighs most
    assert s['prompt_tps_median'] == round((1000 + 5000) / 2, 1)


def replayed(root, name, prompt_ms, written, tok_s, recording='a.jsonl', seq=7, wall=None):
    """A finished replay of one slice: two requests, 1,000 tokens recorded, 30 s of pauses."""
    d = root / name
    d.mkdir()
    none = {k: {'chunks': 0, 'seconds': 0.0} for k in ('reasoning', 'content', 'tool_calls')}
    rows = [dict(seq=seq + i, prompt_tokens=10, prompt_matches=True, completion_tokens=written // 2, completion_recorded=500, ttft_s=.5,
                 prompt_tok_s=100, prompt_ms=prompt_ms / 2, prompt_n=50, predicted_n=written // 2, predicted_ms=1000 * (written // 2) / tok_s,
                 draft_n=0, draft_accepted=0, phases=none) for i in range(2)]
    (d / 'requests.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (d / 'summary.json').write_text(json.dumps({'recording': recording, 'wall_s': wall or prompt_ms / 1000 + written / tok_s + 30}))
    return d


def test_session_time_is_for_the_same_written_tokens(tmp_path):
    slow, fast = replayed(tmp_path, 'nv', 20000, 800, 20), replayed(tmp_path, '12', 10000, 1200, 40)
    ts = [(d.name, replay_session.session_time(d, replay_session.summarise(d))) for d in (slow, fast)]
    lines = replay_session.session_table(ts, 'nv')
    assert '| nv | 1000 | 20 | 50 | 30 | 100 | 1.00x | 90 |' in lines             # it wrote 800, the recording 1,000
    assert '| 12 | 1000 | 10 | 25 | 30 | 65 | 1.54x | 70 |' in lines               # it wrote 1,200
    assert not any('median' in l for l in lines)                                   # one slice
    ts = [(d.name, replay_session.session_time(d, replay_session.summarise(d), 2000)) for d in (slow, fast)]
    assert '| nv | 2000 | 20 | 100 | 30 | 150 | 90 |' in replay_session.session_table(ts, None)


def test_speedups_are_per_slice_and_their_median_per_setup(tmp_path):
    ds = [replayed(tmp_path, f'{s}-{n}', p, 1000, t, seq=q) for s, q in (('a-late', 1), ('b-late', 50), ('c-late', 90))
          for n, p, t in (('nv', 20000, 20), ('11-16', 10000, 20 if s == 'a-late' else 25))]
    lines = replay_session.session_table([(d.name, replay_session.session_time(d, replay_session.summarise(d))) for d in ds], 'nv')
    assert '| nv | 3 | 1.00x | 1.00x to 1.00x |' in lines
    assert '| 11-16 | 3 | 1.25x | 1.11x to 1.25x |' in lines


def test_no_session_time_without_a_finished_run(tmp_path):
    d = replayed(tmp_path, 'x', 1000, 100, 10)
    (d / 'summary.json').unlink()
    assert replay_session.session_time(d, replay_session.summarise(d)) is None
    assert replay_session.session_table([('x', None)], 'nv') == []


def test_summary_command_prints_both(tmp_path, capsys):
    for n in ('nv', '12'):
        replayed(tmp_path, n, 10000, 1000, 50)
    sys.argv = ['replay_session.py', 'summary', str(tmp_path / 'nv'), str(tmp_path / '12'), '--ref', 'nv']
    assert replay_session.main() == 0
    text = capsys.readouterr().out
    assert 'average of all prompts' in text and 'speedup against nv' in text and '1.00x' in text


SYS, ASK = {"role": "system", "content": "s"}, {"role": "user", "content": "do it"}
CALL = {"role": "assistant", "content": "", "reasoning_content": "hm", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "f", "arguments": "{}"}}]}
RESULT = {"role": "tool", "tool_call_id": "c1", "content": "a long result"}


def record(messages, prompt, cached, written, t0, t1, seq=1):
    return {"method": "POST", "path": "/v1/chat/completions", "seq": seq, "t_start": t0, "t_end": t1,
            "request": json.dumps({"messages": messages, "max_completion_tokens": 900, "temperature": 1}),
            "usage": {"prompt_tokens": prompt, "completion_tokens": written, "prompt_tokens_details": {"cached_tokens": cached}},
            "timings": {"prompt_ms": 500, "predicted_ms": 1000}}


FIRST = record([SYS, ASK], 100, 0, 40, 10.0, 12.0)
SECOND = record([SYS, ASK, CALL, RESULT], 160, 139, 30, 12.3, 14.3, seq=2)


def test_as_live_puts_the_recorded_answer_into_the_cache_first():
    prep, timed = map(json.loads, replay_session.live_pair(FIRST, SECOND, "greedy"))
    assert prep["messages"] == [SYS, ASK, CALL, {"role": "tool", "tool_call_id": "c1", "content": "."}]
    assert prep["max_tokens"] == 1 and "max_completion_tokens" not in prep
    assert timed["messages"] == [SYS, ASK, CALL, RESULT] and timed["max_tokens"] == 30
    assert prep["strata_prefix"] == timed["strata_prefix"] == {"messages": 3}      # the same pinned state
    assert prep["temperature"] == timed["temperature"] == 0


def test_as_live_only_where_the_live_session_had_the_answer_cached():
    pair = replay_session.live_pair
    again = record([SYS, ASK, CALL, RESULT], 160, 96, 30, 12, 14)                  # live it was read again
    assert pair(FIRST, again, "greedy") is None
    pruned = record([SYS, {"role": "user", "content": "other"}, CALL, RESULT], 160, 139, 30, 12, 14)
    assert pair(FIRST, pruned, "greedy") is None                                   # another history: a compaction, say
    assert pair(FIRST, record([SYS, ASK, CALL], 160, 139, 30, 12, 14), "greedy") is None      # nothing after the answer
    unknown = record([SYS, ASK, CALL, RESULT], 160, 139, 30, 12, 14)
    unknown["usage"] = None
    assert pair(FIRST, unknown, "greedy") is not None


def test_recorded_figures_are_the_live_sessions():
    s = replay_session.recorded([FIRST, SECOND])
    assert (s["requests"], s["new_tokens"], s["written"]) == (2, 121, 70)
    assert (round(s["reading"], 3), round(s["writing"], 3), round(s["total"], 3), round(s["rest"], 3)) == (1.0, 2.0, 4.3, 1.3)


def test_own_length_keeps_the_agents_limit():
    assert json.loads(replay_session.prepare(SECOND, "greedy"))["max_tokens"] == 30
    own = json.loads(replay_session.prepare(SECOND, "recorded", "own"))
    assert "max_tokens" not in own and own["max_completion_tokens"] == 900 and own["temperature"] == 1       # as the agent sent it
    prep, timed = map(json.loads, replay_session.live_pair(FIRST, SECOND, "recorded", "own"))
    assert prep["max_tokens"] == 1 and "max_completion_tokens" not in prep and timed["max_completion_tokens"] == 900
    cancelled = dict(SECOND, usage=None, client_cancelled=True, chunks={"reasoning": 5, "content": 0, "tool_calls": 7})
    assert json.loads(replay_session.prepare(cancelled, "recorded", "own"))["max_tokens"] == 12


def test_recorded_leaves_out_a_request_cut_off_at_the_end():
    cancelled = dict(record([SYS, ASK, CALL, RESULT], 160, 139, 30, 14.5, 34.5, seq=3), usage=None, timings=None, client_cancelled=True)
    s = replay_session.recorded([FIRST, SECOND, cancelled])
    assert (s["requests"], s["with_usage"]) == (3, 2)
    assert (round(s["total"], 3), round(s["rest"], 3)) == (4.5, 1.5)               # its 20 s are not a pause


def test_as_live_run_leaves_the_untimed_requests_out(tmp_path, monkeypatch):
    rec = tmp_path / "rec.jsonl"
    rec.write_text("".join(json.dumps(r) + "\n" for r in (FIRST, SECOND)))
    sent = []

    def send(url, path, raw, key=None):
        b = json.loads(raw)
        sent.append(b)
        if b["max_tokens"] == 1:
            replay_session.time.sleep(0.4)
        return dict(usage={"prompt_tokens": 160, "completion_tokens": 5, "prompt_tokens_details": {"cached_tokens": 139}},
                    timings={"prompt_ms": 10, "prompt_n": 21, "prompt_per_second": 2100, "predicted_ms": 50, "predicted_n": 5,
                             "predicted_per_second": 100}, finish="stop", error=None, chunks=[(0.01, "content")], wall_s=0.06)

    class Quiet:
        def join(self, timeout=None): pass
        def set(self): pass
    monkeypatch.setattr(replay_session, "send", send)
    monkeypatch.setattr(replay_session.phase_tps, "start_collector", lambda *a: (Quiet(), Quiet(), {}))
    out = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["replay_session.py", "run", str(rec), str(out), "--as-live", "--sample-s", "0"])
    assert replay_session.main() == 0
    assert [b["max_tokens"] for b in sent] == [40, 1, 30]                          # the first request has no answer before it
    s = json.loads((out / "summary.json").read_text())
    assert s["as_live"] and s["untimed_s"] >= 0.4 and 0.2 <= s["wall_s"] < 0.45   # the pause of 0.3 s stays
    rows = [json.loads(l) for l in (out / "requests.jsonl").read_text().splitlines()]
    assert [r["answer_cached_first"] for r in rows] == [False, True]
    assert rows[1]["cached_recorded"] == 139 and rows[1]["prompt_ms_recorded"] == 500
