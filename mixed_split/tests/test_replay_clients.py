#!/usr/bin/env python3
"""mixed_split/tools/replay_clients.py against a stand-in server that answers one request at a time: no GPU.

    python3 -m pytest mixed_split/tests/test_replay_clients.py
"""
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import replay_clients as rc


class Server:
    """One turn at a time; a prompt takes `read_s`, then ten chunks of 5 ms.  Remembers the last conversation only, as a cache
    without room for a second one."""
    def __init__(self, read_s=0.03):
        me, self.turn, self.last, self.seen, self.active, self.most = self, threading.Lock(), None, [], 0, 0

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                o = b'{"live": {}}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(o)))
                self.end_headers()
                self.wfile.write(o)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                who = body["messages"][0]["content"]
                self.send_response(200)
                self.end_headers()
                try:
                    self.wfile.write(b": waiting\n\n")
                    with me.turn:
                        me.active += 1
                        me.most = max(me.most, me.active)
                        try:
                            hit = me.last == who
                            me.last = who
                            me.seen.append((who, body["max_tokens"]))
                            time.sleep(read_s)
                            for _ in range(10):
                                self.wfile.write(b'data: {"choices": [{"delta": {"content": "x"}}]}\n\n')
                                self.wfile.flush()
                                time.sleep(.005)
                            self.wfile.write(("data: " + json.dumps({
                                "choices": [{"delta": {}, "finish_reason": "stop"}],
                                "usage": {"prompt_tokens": 50000, "completion_tokens": 10,
                                          "prompt_tokens_details": {"cached_tokens": 49000 if hit else 0}},
                                "timings": {"prompt_ms": read_s * 1000, "prompt_n": 1000 if hit else 50000, "predicted_ms": 50,
                                            "predicted_n": 10}}) + "\n\ndata: [DONE]\n\n").encode())
                        finally:
                            me.active -= 1
                except OSError:
                    pass
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_port}"


def recording(path: Path, who: str, n: int, gap=0.0):
    rows = [{"header": True}] + [
        {"method": "POST", "path": "/v1/chat/completions", "seq": i, "t_start": i * (1 + gap), "t_end": i * (1 + gap) + 1,
         "request": json.dumps({"messages": [{"role": "user", "content": who}]}),
         "usage": {"prompt_tokens": 50000, "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 49000}}} for i in range(n)]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def run(tmp_path, clients, minutes, *extra):
    argv = ["replay_clients.py", "run", str(tmp_path / "out"), "--minutes", str(minutes), *extra]
    for c in clients:
        argv += ["--client", c]
    old, sys.argv = sys.argv, argv
    try:
        rcode = rc.main()
    finally:
        sys.argv = old
    return rcode, json.loads((tmp_path / "out" / "summary.json").read_text())


def test_three_clients_take_turns_for_a_fixed_time(tmp_path):
    srv = Server()
    specs = [f"{w}={recording(tmp_path / (w + '.jsonl'), w, 200)}:5" for w in "abc"]
    t = time.monotonic()
    code, s = run(tmp_path, specs, 1.5 / 60, "--url", srv.url)
    assert time.monotonic() - t < 4
    assert code == 0 and srv.most == 1                                   # one request at a time
    assert [x for x in srv.seen[:3]] == [("a", 1), ("b", 1), ("c", 1)]     # the warm-ups, in order, one token each
    assert abs(s["minutes"] * 60 - 1.5) < .3 and not s["ran_out"]
    every = s["all"]
    assert every["errors"] == 0 and 1 <= every["cut"] <= 3                 # what was open at the end was cut, not failed
    assert every["steps"] == sum(c["steps"] for c in s["clients"].values()) and min(c["steps"] for c in s["clients"].values()) >= 3
    assert every["full_rereads"] > .5 * every["steps"]                     # the server forgets a conversation at every switch
    assert every["wait_median_s"] > .05                                    # two others are ahead in the queue
    assert every["written"] >= 10 * every["steps"]


def test_one_client_reads_nothing_again_and_can_run_out(tmp_path):
    srv = Server()
    code, s = run(tmp_path, [f"a={recording(tmp_path / 'a.jsonl', 'a', 9)}:5"], .2, "--url", srv.url)
    assert code == 0 and s["all"]["steps"] == 4 and s["all"]["read_again"] == 0
    assert "a" in s["ran_out"] and s["minutes"] < .1                       # it ends with the last client


def test_a_pause_ends_with_the_time(tmp_path):
    srv = Server()
    t = time.monotonic()
    code, s = run(tmp_path, [f"a={recording(tmp_path / 'a.jsonl', 'a', 9, gap=30)}:0"], .5 / 60, "--url", srv.url)
    assert code == 0 and s["all"]["steps"] == 1 and time.monotonic() - t < 3


def test_a_server_error_is_an_error(tmp_path):
    code, s = run(tmp_path, [f"a={recording(tmp_path / 'a.jsonl', 'a', 2)}:0"], .5 / 60, "--url", "http://127.0.0.1:9")
    assert code == 1 and s["all"]["errors"] == 2 and s["all"]["steps"] == 0


def test_client_spec():
    assert rc.parse_client("a=/x/y.jsonl:45:10") == dict(name="a", recording="/x/y.jsonl", start=45, limit=10)
    for bad in ("a=/x/y.jsonl", "=/x:1", "a b=/x:1"):
        with pytest.raises(SystemExit):
            rc.parse_client(bad)


def test_compare_reads_the_engine_log(tmp_path, capsys):
    srv = Server()
    run(tmp_path, [f"a={recording(tmp_path / 'a.jsonl', 'a', 3)}:0"], .1, "--url", srv.url)
    log = tmp_path / "engine.log"
    log.write_text("""strata serve: conversation cache: parked 150000 tokens in 310.0 ms; parked=1 bytes=1 evictions=0
strata serve: conversation cache: skip parking (stage CUDA1: conversation snapshot: invalid or overflowing K/V byte estimate)
strata serve: conversation cache: skip parking (physical RAM admission; need 2000 MiB plus 2560 MiB floor, x; evicted 1, 0 still parked)
strata serve: conversation cache: evicted 2 parked conversations to admit this snapshot (1 MiB plus 1 MiB floor)
strata serve: conversation cache: restored 150000 tokens (live) in 200.5 ms; parked=0 bytes=0
strata serve: non-finite logits (#879) in a prompt window at position 5 (row 0): its
strata serve: the graphics driver paused the GPU for 1200 ms (x)
""")
    e = rc.engine_log(log)
    assert (e["parked"], e["restored"], e["evicted"], e["nonfinite"], e["pauses"], e["pause_s"]) == (1, 1, 2, 1, 1, 1.2)
    assert e["skipped"] == {"stage CUDA1": 1, "physical RAM admission": 1} and e["restore_ms_median"] == 200.5
    argv, sys.argv = sys.argv, ["replay_clients.py", "compare", f"x={tmp_path / 'out'}:{log}"]
    try:
        assert rc.main() == 0
    finally:
        sys.argv = argv
    assert "| Conversations parked | 1 |" in capsys.readouterr().out
