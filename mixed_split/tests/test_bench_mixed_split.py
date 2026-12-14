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
        with tempfile.TemporaryDirectory() as d:
            # root port (x8, gen5) -> the card's own switch (x16) -> the GPU (x16): the slot decides
            chain = [("pci0000:00", None), ("0000:00:01.1", ("32.0 GT/s PCIe", "8")),
                     ("0000:01:00.0", ("32.0 GT/s PCIe", "16")), ("0000:02:00.0", ("32.0 GT/s PCIe", "16")),
                     ("0000:03:00.0", ("32.0 GT/s PCIe", "16"))]
            node = Path(d)
            for name, link in chain:
                node = node / name
                node.mkdir()
                if link:
                    (node / "current_link_speed").write_text(link[0] + "\n")
                    (node / "current_link_width").write_text(link[1] + "\n")
            self.assertEqual(sb.amd_slot_link(node), "gen5 x8")
            self.assertIsNone(sb.amd_slot_link(Path(d) / "pci0000:00"))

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
