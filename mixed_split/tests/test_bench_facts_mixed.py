#!/usr/bin/env python3
"""strata_cli/bench_facts.py's MIXED_SPLIT hook: the cards of a HIP or mixed run config. No GPU.

    python3 mixed_split/tests/test_bench_facts_mixed.py
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from strata_cli import bench_facts as bf  # noqa: E402

R9700 = {"name": "AMD Radeon AI PRO R9700", "memory_bytes": 32 << 30, "memory_kind": "dedicated", "power_limit_w": None}
AMD = [{**R9700, "device_index": 0}, {**R9700, "device_index": 1}]
NV = [{"device_index": 0, "name": "NVIDIA GeForce RTX 4070 Ti SUPER", "memory_bytes": 16 << 30, "memory_kind": "dedicated",
       "power_limit_w": 285.0}]


class Cards(unittest.TestCase):
    def setUp(self):
        self.p = [mock.patch.object(bf, "other_gpus", return_value=(AMD, "6.16")),
                  mock.patch.object(bf, "nvidia_gpus", return_value=(NV, "580.196.07", "13.0"))]
        for p in self.p:
            p.start()

    def tearDown(self):
        for p in self.p:
            p.stop()

    def test_hip_only_names_its_amd_cards(self):
        cards, driver, cuda = bf.mixed_split_cards({"backend": "hip", "args": []}, [0, 1])
        self.assertEqual([c["name"] for c in cards], [R9700["name"]] * 2)
        self.assertIsNone(cuda)
        cards, _, _ = bf.mixed_split_cards({"backend": "hip", "args": []}, [0])
        self.assertEqual(len(cards), 1)

    def test_mixed_names_the_front_card_then_the_host_cards(self):
        cards, driver, cuda = bf.mixed_split_cards({"backend": "hip", "args": ["--front-exe", "x"]}, [0, 1])
        self.assertEqual([c["name"] for c in cards], [NV[0]["name"], R9700["name"], R9700["name"]])
        self.assertEqual(cuda, "13.0")
        self.assertIn("NVIDIA 580.196.07", driver)

    def test_cuda_configs_and_no_config_keep_vanillas_way(self):
        self.assertIsNone(bf.mixed_split_cards({"backend": "cuda", "args": []}, [0]))
        self.assertIsNone(bf.mixed_split_cards(None, []))

    def test_hardware_uses_them(self):
        why = bf.Why() if hasattr(bf, "Why") else mock.Mock()
        with mock.patch.object(bf, "ram_bytes", return_value=1), mock.patch.object(bf, "cpu_name", return_value="cpu"), \
             mock.patch.object(bf, "storage_of", return_value=None), mock.patch.object(bf, "rocm_version", return_value="10.1"):
            block, sw = bf.hardware(why, selected=[0, 1], served_gpu="AMD Radeon", model_dir=None, declared_background=[],
                                    config={"backend": "hip", "args": ["--front-exe", "x"]})
        self.assertEqual(len(block["gpus"]), 3)
        self.assertEqual(sw["rocm"], "10.1")


if __name__ == "__main__":
    unittest.main()
