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
