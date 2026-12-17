#!/usr/bin/env python3
"""mixed_split/tools/park_rounds.py with a fake park_stress: no GPU.

    python3 mixed_split/tests/test_park_rounds.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mixed_split" / "tools"))
import park_rounds as pr  # noqa: E402


def run(codes, names=("a", "b", "c"), leftovers=()):
    d = Path(tempfile.mkdtemp())
    plan = d / "plan.json"
    plan.write_text(json.dumps({"common": ["--sdma", "off"], "rounds": [{"name": n, "args": []} for n in names]}))
    it, cmds = iter(codes), []

    class P:
        def __init__(self, cmd, **kw):
            cmds.append(cmd)
            self.rc = next(it)
        def wait(self):
            return self.rc
        def poll(self):
            return self.rc
    with mock.patch.object(sys, "argv", ["park_rounds.py", "--plan", str(plan), "--out", str(d / "out")]), \
         mock.patch.object(pr.subprocess, "Popen", P), \
         mock.patch.object(pr.after_run, "leftovers", return_value=list(leftovers)), \
         mock.patch.object(pr.msc, "reset_ignored_signals"):
        rc = pr.main()
    return rc, json.loads((d / "out" / "rounds-status.json").read_text()), cmds


class Rounds(unittest.TestCase):
    def test_all_rounds_and_findings_go_on(self):
        rc, st, cmds = run([0, 3, 0])
        self.assertEqual(rc, 0)
        self.assertEqual([r["exit"] for r in st["rounds"]], [0, 3, 0])
        self.assertIn("--sdma", cmds[0])
        self.assertTrue(cmds[2][-1].endswith("/out/c"))

    def test_a_safety_stop_ends_the_set(self):
        rc, st, _ = run([0, 1, 0])
        self.assertEqual(rc, 1)
        self.assertEqual(len(st["rounds"]), 2)
        self.assertIn("safety stop", st["finished"])

    def test_a_tool_error_ends_the_set(self):
        rc, st, _ = run([2, 0, 0])
        self.assertEqual(rc, 2)
        self.assertEqual(len(st["rounds"]), 1)

    def test_leftovers_before_the_first_round_start_nothing(self):
        rc, st, cmds = run([0, 0, 0], leftovers=["server pid 5"])
        self.assertEqual(rc, 1)
        self.assertEqual(cmds, [])


if __name__ == "__main__":
    unittest.main()
