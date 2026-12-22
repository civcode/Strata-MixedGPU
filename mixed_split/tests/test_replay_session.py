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
