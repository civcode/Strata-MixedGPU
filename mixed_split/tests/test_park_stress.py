#!/usr/bin/env python3
"""mixed_split/tools/park_stress.py against agent_session.py's stub server: no GPU, no engine.

    python3 mixed_split/tests/test_park_stress.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mixed_split" / "tools"))
import agent_session as ags  # noqa: E402
import park_stress as ps  # noqa: E402


class Proc:
    pid, returncode = 1, 0
    def poll(self):
        return 0


class Run(unittest.TestCase):
    def run_tool(self, extra, kernel=(), log_lines=()):
        srv = ags.stub_server(0)
        port = srv.server_address[1]
        d = Path(tempfile.mkdtemp())
        cfg = d / "c.json"
        cfg.write_text(json.dumps({"exe": "/bin/sh", "args": [], "env": {}}))
        (d / "out").mkdir()
        argv = ["park_stress.py", "--config", str(cfg), "--checkout", str(d), "--out", str(d / "out"), "--port", str(port),
                "--targets", "3000,2000", "--grow-tokens", "1000", "--switches", "6", "--turn-tokens", "100",
                "--no-pressure", "--check-switches", "0", *extra]
        state = {"since": "2026-12-17 21:00:00", "nvidia": 1, "amd": 2, "boot_id": "x"}

        def start(a, c):
            (a.out / "server.log").write_text("\n".join(log_lines) + "\n")
            return Proc()
        with mock.patch.object(sys, "argv", argv), \
             mock.patch.object(ps, "start_server", start), mock.patch.object(ps, "ready", return_value=True), \
             mock.patch.object(ps.after_run, "begin", return_value=state), \
             mock.patch.object(ps.after_run, "end", return_value=([], [])), \
             mock.patch.object(ps.after_run, "kernel_errors", return_value=list(kernel)), \
             mock.patch.object(ps.msc, "stop_cooperatively", return_value=0):
            rc = ps.main()
        srv.shutdown()
        return rc, json.loads((d / "out" / "summary.json").read_text()), d / "out"

    def test_clean_run_grows_both_and_switches(self):
        rc, s, out = self.run_tool(["--sdma", "off"])
        self.assertEqual(rc, 0)
        self.assertEqual(s["outcome"], "clean")
        rows = [json.loads(x) for x in (out / "rows.jsonl").read_text().splitlines()]
        self.assertEqual(sum(r["phase"] == "switch" for r in rows), 6)
        self.assertEqual([r["conv"] for r in rows if r["phase"] == "switch"], list("ABABAB"))
        self.assertEqual(json.loads((out / "config.json").read_text())["env"]["HSA_ENABLE_SDMA"], "0")

    def test_no_restores_stops_early_with_exit_2(self):
        # the stub caches only the previous request, as a server whose conversation cache parks nothing
        rc, s, _ = self.run_tool(["--sdma", "off", "--check-switches", "4"])
        self.assertEqual(rc, 2)
        self.assertIn("restores not happening", s["outcome"])
        self.assertEqual(s["switches"], 4)

    def test_a_conversation_near_the_limit_is_cut_back(self):
        rc, s, out = self.run_tool(["--sdma", "off", "--switches", "40", "--turn-tokens", "200", "--max-prompt", "3500"])
        self.assertEqual(rc, 0)
        self.assertGreater(s["trims"], 0)
        rows = [json.loads(x) for x in (out / "rows.jsonl").read_text().splitlines()]
        self.assertLess(max(r["prompt_tokens"] for r in rows if r["conv"] == "A"), 4200)

    def test_repeated_errors_end_the_round_as_a_tool_error(self):
        import urllib.error
        def bad(url):
            return lambda raw: {"error": "HTTPError: HTTP Error 400: Bad Request", "usage": None}
        with mock.patch.object(ps.ags, "make_sender", bad):
            rc, s, _ = self.run_tool(["--sdma", "off"])
        self.assertEqual(rc, 2)
        self.assertIn("requests failing", s["outcome"])

    def test_the_copy_sets_the_conversation_cache(self):
        rc, s, out = self.run_tool(["--sdma", "off"])
        args = json.loads((out / "config.json").read_text())["args"]
        self.assertEqual(args[args.index("--conversation-cache-mib") + 1], "12288")
        self.assertEqual(args[args.index("--conversation-cache-min-free-mib") + 1], "2048")

    def test_sdma_on_needs_the_override_and_records_it(self):
        with self.assertRaises(SystemExit):
            self.run_tool(["--sdma", "on"])
        rc, s, out = self.run_tool(["--sdma", "on", "--override", "make it three rounds"])
        self.assertEqual(json.loads((out / "config.json").read_text())["env"]["HSA_ENABLE_SDMA"], "1")
        self.assertIn("three rounds", (out / "override.txt").read_text())

    def test_a_kernel_error_stops_with_exit_1(self):
        rc, s, _ = self.run_tool(["--sdma", "off"], kernel=["amdgpu: [gfxhub] page fault"])
        self.assertEqual(rc, 1)
        self.assertEqual(s["requests"], 1)

    def test_non_finite_logits_stop_with_exit_3(self):
        rc, s, _ = self.run_tool(["--sdma", "off"], log_lines=["strata serve: non-finite logits after restore"])
        self.assertEqual(rc, 3)


if __name__ == "__main__":
    unittest.main()
