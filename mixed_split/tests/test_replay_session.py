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
