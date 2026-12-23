#!/usr/bin/env python3
"""mixed_split/tools/after_run.py and bench_set.py's config copy: no GPU.

    python3 mixed_split/tests/test_after_run.py
"""
import datetime
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mixed_split" / "tools"))
import after_run as ar  # noqa: E402
import bench_set as bs  # noqa: E402


def reading(t, amd_busy=100, amd_w=87, nv_busy=0, cpu=2.0):
    return {"t": t, "cpu": cpu, "gpu": [{"name": "nvidia 04:00.0", "busy": nv_busy, "w": 30},
                                        {"name": "amd 03:00.0", "busy": amd_busy, "w": amd_w}]}


class Stalls(unittest.TestCase):
    def test_a_long_stretch_busy_at_low_power_is_a_stall(self):
        s = [reading(100 + i / 4) for i in range(128)] + [reading(140, amd_w=250)]
        self.assertEqual(len(ar.stalls(s)), 1)
        self.assertIn("for 32 s", ar.stalls(s)[0])
        self.assertEqual(len(ar.stalls(s[:-1])), 1)                    # also when the run ends inside it

    def test_work_short_stretches_and_a_busy_cpu_are_not(self):
        for kw in ({"amd_w": 200}, {"nv_busy": 40}, {"cpu": 40.0}, {"amd_busy": 60}):
            self.assertEqual(ar.stalls([reading(100 + i, **kw) for i in range(60)]), [])
        self.assertEqual(ar.stalls([reading(100 + i / 4) for i in range(16)]), [])       # 4 s (report 0166 had 3.5 s)

    def test_probe_file_with_a_header_and_a_cut_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "system-x.jsonl"
            p.write_text('{"cards": []}\n' + "\n".join(json.dumps(reading(i)) for i in range(30)) + '\n{"t": 31, "gp')
            self.assertEqual(len(bs.probe_stalls(p)), 1)
            self.assertEqual(bs.probe_stalls(Path(d) / "none.jsonl"), [])


class Check(unittest.TestCase):
    def test_since_is_a_form_journalctl_takes(self):
        st = {"since": datetime.datetime.now().strftime(ar.SINCE_FMT)}
        datetime.datetime.strptime(st["since"], "%Y-%m-%d %H:%M:%S")

    def test_a_check_that_cannot_run_is_a_check_error_not_silence(self):
        bad = mock.Mock(returncode=1, stdout="", stderr="Failed to parse timestamp")
        with mock.patch.object(ar.subprocess, "run", return_value=bad):
            with self.assertRaises(ar.CheckError):
                ar.kernel_errors("yesterday-ish")

    def test_display_register_waits_are_not_symptoms(self):
        out = ("2026-12-17T19:00:00 host kernel: amdgpu 0000:03:00.0: [drm] REG_WAIT timeout 1us * 100 tries - optc1_wait\n"
               "2026-12-17T19:00:01 host kernel: amdgpu 0000:03:00.0: amdgpu: [gfxhub] page fault\n"
               "2026-12-17T19:00:02 host kernel: usb 1-2: something unrelated\n")
        with mock.patch.object(ar, "run", return_value=out):
            self.assertEqual(len(ar.kernel_errors("2026-12-17 18:00:00")), 1)

    def test_its_own_shell_is_not_a_leftover(self):
        self.assertIn(os.getpid(), ar.own_tree())
        self.assertIn(os.getppid(), ar.own_tree())
        self.assertFalse([x for x in ar.leftovers() if f"pid {os.getpid()}" in x])

    def test_end_names_a_restart_a_lost_card_and_kernel_lines(self):
        before = {"since": "2026-12-17 18:00:00", "nvidia": 1, "amd": 2, "boot_id": "a"}
        with mock.patch.object(ar, "devices", return_value={"nvidia": 1, "amd": 1, "boot_id": "b"}), \
             mock.patch.object(ar, "leftovers", return_value=[]), \
             mock.patch.object(ar, "kernel_errors", return_value=["amdgpu: page fault"]):
            found, kern = ar.end(before)
        self.assertEqual(len(found), 3)
        self.assertEqual(kern, ["amdgpu: page fault"])


class Prepare(unittest.TestCase):
    def test_the_copy_has_sdma_off_and_the_mtp(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "engine").mkdir()
            (d / "engine" / "strata").write_text("")
            src = d / "c.json"
            src.write_text(json.dumps({"exe": "engine/strata", "args": [], "drafting": "auto"}))
            cfg = json.loads(bs.prepare("x", d, src, d / "out").read_text())
            self.assertEqual(cfg["env"]["HSA_ENABLE_SDMA"], "0")
            self.assertEqual(cfg["drafting"], "mtp")
            self.assertEqual(json.loads(src.read_text())["drafting"], "auto")      # the source is not touched

    def test_sdma_on_only_where_asked(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / "c.json"
            src.write_text(json.dumps({"exe": "/bin/sh", "args": []}))
            on = json.loads(bs.prepare("on-1", d, src, d / "out", True).read_text())
            off = json.loads(bs.prepare("off-1", d, src, d / "out").read_text())
            self.assertEqual(on["env"]["HSA_ENABLE_SDMA"], "1")
            self.assertEqual(off["env"]["HSA_ENABLE_SDMA"], "0")

    def test_sdma_on_needs_the_override(self):
        with tempfile.TemporaryDirectory() as d:
            argv = ["bench_set.py", "--out", d, "--dry-run", "--sdma-on", "x", "x=/tmp:/nonexistent.json"]
            with mock.patch.object(sys, "argv", argv), self.assertRaises(SystemExit) as e:
                bs.main()
            self.assertIn("--override", str(e.exception))

    def test_a_host_option_is_set_outside_the_front_pairs(self):
        args = ["--front-arg", "--vram-reserve-mib", "--front-arg", "300", "--vram-reserve-mib", "700", "--kv", "int8"]
        out = bs.set_host_arg(args, "--vram-reserve-mib", "17000")
        self.assertEqual(out[3], "300")
        self.assertEqual(out[5], "17000")
        self.assertEqual(bs.set_host_arg(["--kv", "int8"], "--vram-reserve-mib", "17000")[-2:], ["--vram-reserve-mib", "17000"])

    def test_a_host_flag_is_dropped_outside_the_front_pairs(self):
        args = ["--front-arg", "--mmap-experts", "--mmap-experts", "--kv", "int8"]
        self.assertEqual(bs.drop_host_flag(args, "--mmap-experts"), ["--front-arg", "--mmap-experts", "--kv", "int8"])

    def test_a_memfd_arena_is_made_and_named_by_path(self):
        with tempfile.TemporaryDirectory() as d:
            c = Path(d) / "c.json"
            c.write_text(json.dumps({"args": ["--kv", "int8", "--shared-expert-arena", "memfd"]}))
            fd = bs.memfd_arena(c)
            try:
                path = json.loads(c.read_text())["args"][3]
                self.assertEqual(path, f"/proc/{os.getpid()}/fd/{fd}")
                self.assertTrue(os.path.exists(path))
            finally:
                os.close(fd)
            c.write_text(json.dumps({"args": ["--kv", "int8"]}))
            self.assertIsNone(bs.memfd_arena(c))

    def test_an_interrupted_run_is_still_checked(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            cfg = d / "c.json"
            cfg.write_text(json.dumps({"exe": "/bin/sh", "args": []}))
            st = {"since": "x", "nvidia": 1, "amd": 2, "boot_id": "b"}

            def boom(*a, **k):
                raise bs.Interrupted("interrupted; the benchmark ended")
            argv = ["bench_set.py", "--out", str(d / "o"), f"a={d}:{cfg}", f"b={d}:{cfg}"]
            with mock.patch.object(sys, "argv", argv), mock.patch.object(bs, "bench", boom), \
                 mock.patch.object(bs.after_run, "begin", return_value=st), \
                 mock.patch.object(bs.after_run, "end", return_value=([], [])) as end:
                rc = bs.main()
            self.assertEqual(rc, 130)
            self.assertEqual(end.call_count, 1)                       # checked, and b never started
            self.assertTrue((d / "o" / "state-a.json").exists())
            self.assertTrue((d / "o" / "finished").exists())

    def test_a_flag_is_added_once(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / "c.json"
            src.write_text(json.dumps({"exe": "/bin/sh", "args": ["--kv", "int8"]}))
            cfg = json.loads(bs.prepare("x", d, src, d / "out", adds=["--mmap-experts", "--mmap-experts"]).read_text())
            self.assertEqual(cfg["args"].count("--mmap-experts"), 1)

    def test_thp_off_is_set_and_cleared(self):
        bs.thp_set(True)
        try:
            self.assertIn("THP_enabled:\t0", Path("/proc/self/status").read_text())
        finally:
            bs.thp_set(False)
        self.assertIn("THP_enabled:\t1", Path("/proc/self/status").read_text())

    def test_another_sdma_value_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / "c.json"
            src.write_text(json.dumps({"exe": "/bin/sh", "args": [], "env": {"HSA_ENABLE_SDMA": "1"}}))
            with self.assertRaises(SystemExit):
                bs.prepare("x", d, src, d / "out")


if __name__ == "__main__":
    unittest.main()
