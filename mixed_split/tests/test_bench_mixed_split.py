#!/usr/bin/env python3
"""tools/strata_bench.py's mixed-split report: every card the model runs on.  No GPU.

    python3 mixed_split/tests/test_bench_mixed_split.py
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import strata_bench as sb  # noqa: E402

NV = {"name": "NVIDIA GeForce RTX 4070 Ti SUPER", "vram_mib": 16376, "driver": "580.196.07", "pcie": "gen4 x4"}
AMD = [{"name": "AMD Radeon AI PRO R9700", "vram_mib": 32624, "driver": "6.16.6"},
       {"name": "AMD Radeon AI PRO R9700", "vram_mib": 32624, "driver": "6.16.6"},
       {"name": "AMD Radeon Graphics", "vram_mib": 2048, "driver": "6.16.6"}]


def cfg(extra=()):
    return {"backend": "hip", "gpu": [0, 1],
            "args": ["--native", "/m.gguf", "--front-exe", "/f/strata", "--front-layers", "15", *extra]}


class HipOnlyCards(unittest.TestCase):
    def test_a_hip_config_names_its_own_amd_cards(self):
        with mock.patch.object(sb, "amd_cards_local", return_value=AMD):
            self.assertEqual(sb.hip_cards_machine({"backend": "hip", "gpu": [0, 1], "args": []})["names"],
                             [AMD[0]["name"], AMD[1]["name"]])
            self.assertEqual(sb.hip_cards_machine({"backend": "hip", "gpu": 0, "args": []})["names"], [AMD[0]["name"]])

    def test_cuda_and_mixed_configs_are_left_to_their_own_detection(self):
        with mock.patch.object(sb, "amd_cards_local", return_value=AMD):
            self.assertIsNone(sb.hip_cards_machine({"backend": "cuda", "gpu": 0, "args": []}))
            self.assertIsNone(sb.hip_cards_machine(cfg()))


class DrafterLine(unittest.TestCase):
    def test_named_the_way_people_know_it(self):
        self.assertEqual(sb.mixed_split_drafter_line({"drafting": "mtp"}), "MTP draft layer")
        self.assertEqual(sb.mixed_split_drafter_line({"drafting": "dflash2", "drafting_note": ""}), "DFlash2")
        self.assertEqual(sb.mixed_split_drafter_line({"drafting": "mtp", "drafting_note": "Drafting: MTP (DFlash2 didn't start)"}),
                         "MTP draft layer (Drafting: MTP (DFlash2 didn't start))")


class LongSizes(unittest.TestCase):
    def suite(self, ctx, sizes=None):
        s = sb.Suite("http://x", "", ctx, 1, False, log=lambda *_: None, want_long=True)
        s.long_sizes = sb.parse_long_sizes(sizes)
        done = []
        s.warm_up = s.run_chat = s.run_agent = lambda: None
        s.run_prompt = lambda tokens, label: done.append((label, tokens))
        return s, done

    def test_bare_long_is_vanilla(self):
        self.assertEqual(sb.parse_long_sizes("32k"), [])
        s, done = self.suite(262144)
        s.run()
        self.assertEqual([l for l, _ in done], ["4K", "16K", "32K"])

    def test_sizes_run_after_32k_in_order(self):
        s, done = self.suite(262144, "64k, 128k,32k,64k")
        s.run()
        self.assertEqual(done[2:], [("32K", 32768), ("64K", 65536), ("128K", 131072)])

    def test_the_whole_context_is_the_largest_prompt_that_fits(self):
        s, done = self.suite(262144, "256k,max")
        s.run()
        fit = 262144 - sb.LONG_MAX_TOKENS - 256 - 1024
        self.assertEqual(done[3:], [("256K", fit), ("max", fit)])

    def test_a_size_beyond_the_context_keeps_its_value_and_is_skipped(self):
        self.assertEqual(sb.long_targets([524288], 262144), [("512K", 524288)])
        s = sb.Suite("http://x", "", 262144, 1, False, log=lambda *_: None)
        s.run_prompt(524288, "512K")
        self.assertIn("512K", s.out["skipped"])

    def test_a_bad_size_is_named(self):
        with self.assertRaises(SystemExit):
            sb.parse_long_sizes("64k,lots")

    def test_the_option_parses_bare_and_with_sizes(self):
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("--long", nargs="?", const="32k", default=None)
        self.assertEqual(ap.parse_args(["--long"]).long, "32k")
        self.assertEqual(ap.parse_args(["--long", "64k,128k"]).long, "64k,128k")
        self.assertIsNone(ap.parse_args([]).long)


class MixedMachine(unittest.TestCase):
    def test_front_card_and_the_configs_amd_cards(self):
        with mock.patch.object(sb, "amd_cards_local", return_value=AMD):
            m = sb.mixed_split_machine(cfg(), {"gpus": [NV]})
        self.assertEqual(m["names"], [NV["name"], AMD[0]["name"], AMD[1]["name"]])   # not the iGPU
        self.assertEqual(m["vram_mib"], 16376 + 2 * 32624)
        self.assertEqual(m["driver"], "NVIDIA 580.196.07; AMD 6.16.6")
        self.assertEqual(m["used"][0]["card"], NV["name"])

    def test_front_gpu_from_front_arg(self):
        other = {**NV, "name": "NVIDIA GeForce RTX 3060"}
        with mock.patch.object(sb, "amd_cards_local", return_value=AMD):
            m = sb.mixed_split_machine(cfg(["--front-arg", "--gpu", "--front-arg", "1"]), {"gpus": [other, NV]})
        self.assertEqual(m["names"][0], NV["name"])

    def test_vanilla_config_is_left_to_vanilla(self):
        self.assertIsNone(sb.mixed_split_machine({"args": ["--native", "/m.gguf"]}, {"gpus": [NV]}))
        self.assertIsNone(sb.mixed_split_machine(None, {"gpus": [NV]}))

    def test_report_says_mixed_split(self):
        src = (ROOT / "tools" / "strata_bench.py").read_text(encoding="utf-8")
        self.assertIn('gpu = "mixed split: " + gpu', src)
        self.assertIn("(mixed split: CUDA front stage + HIP host)", src)

    def test_amd_slot_link_is_the_narrowest_on_the_way_to_the_cpu(self):
        import tempfile

        def tree(d, root_speed):
            # root port (x8) -> the card's own switch, up and down (x16) -> the GPU (x16): the slot decides
            chain = [("pci0000:00", None), ("0000:00:01.3", (root_speed, "8", "32.0", "8")),
                     ("0000:05:00.0", (root_speed, "8", "32.0", "16")), ("0000:06:00.0", ("32.0", "16", "32.0", "16")),
                     ("0000:07:00.0", ("32.0", "16", "32.0", "16"))]
            node = Path(d)
            for name, link in chain:
                node = node / name
                node.mkdir()
                if link:
                    for f, v in zip(("current_link_speed", "current_link_width", "max_link_speed", "max_link_width"), link):
                        (node / f).write_text(v + (" GT/s PCIe\n" if "speed" in f else "\n"))
            return node
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(sb.amd_slot_link(tree(d, "32.0")), "gen5 x8")
            self.assertIsNone(sb.amd_slot_link(Path(d) / "pci0000:00"))
        with tempfile.TemporaryDirectory() as d:                 # the second R9700 of the test machine, 2026-12-17
            self.assertEqual(sb.amd_slot_link(tree(d, "16.0")), "gen4 x8 (the slot can do gen5 x8)")

    def test_running_mixed_split_config_found_from_url(self):
        import json as _json, subprocess, tempfile, time
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "server.py").write_text("import time\ntime.sleep(30)\n")
            (d / "strata-mixed.json").write_text(_json.dumps(
                {"exe": "x", "args": ["--front-exe", "f", "--front-layers", "15"], "gpu": [0, 1], "port": 8080}))
            (d / "strata-plain.json").write_text(_json.dumps({"exe": "x", "args": [], "gpu": 0}))
            procs = [subprocess.Popen([sys.executable, "server.py", "--config", "strata-mixed.json", "--port", "18093"], cwd=d),
                     subprocess.Popen([sys.executable, "server.py", "--config", "strata-plain.json", "--port", "18094"], cwd=d)]
            try:
                time.sleep(0.5)
                found = sb.mixed_split_running_config("http://127.0.0.1:18093")
                self.assertIsNotNone(found)
                self.assertEqual(found[0], d / "strata-mixed.json")
                self.assertEqual(found[1]["gpu"], [0, 1])
                self.assertIsNone(sb.mixed_split_running_config("http://127.0.0.1:18094"))    # not a mixed split
                self.assertIsNone(sb.mixed_split_running_config("http://127.0.0.1:18095"))    # nothing there
                self.assertIsNone(sb.mixed_split_running_config("http://10.0.0.5:18093"))     # not this machine
            finally:
                for p in procs:
                    p.terminate()          # the test's own sleeping helpers, not GPU processes
                    p.wait()

    def test_version_line_names_the_release_and_the_fork(self):
        line = sb.mixed_split_version_line({"strata_commit": "abcd1234", "engine_version": "0.1.61"})
        self.assertIn("Strata-MixedGPU, commit abcd1234", line)
        self.assertIn("built on Strata 0.2.15 (engine 0.1.61)", line)


if __name__ == "__main__":
    unittest.main()
