#!/usr/bin/env python3
"""serve/server.py's MIXED_SPLIT hook mixed_split_arena: one shared memfd arena for a MixedGPU config. No GPU.

    python3 mixed_split/tests/test_server_arena.py
"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from serve import replicas as rp  # noqa: E402
from serve import server  # noqa: E402

MIXED = {"args": ["--pack", "p", "--front-exe", "f", "--front-layers", "15"]}


class Arena(unittest.TestCase):
    def tearDown(self):
        for path, fd in list(rp._MEMFDS.items()):
            os.close(fd)
            rp._MEMFDS.pop(path, None)

    def test_a_mixed_config_gets_one_shared_memfd(self):
        with mock.patch.object(rp, "_mem_available", return_value=64 << 30):
            out = server.mixed_split_arena(MIXED)
        a = out["args"]
        path = a[a.index("--shared-expert-arena") + 1]
        self.assertTrue(path.startswith(f"/proc/{os.getpid()}/fd/"))
        self.assertTrue(os.path.exists(path))
        self.assertNotIn("--shared-expert-arena", MIXED["args"])          # the config itself is not changed

    def test_other_configs_and_ram_modes_are_left_alone(self):
        plain = {"args": ["--pack", "p"]}
        self.assertIs(server.mixed_split_arena(plain), plain)
        for mode in ("--mmap-experts", "--resident-experts"):
            cfg = {"args": MIXED["args"] + [mode]}
            self.assertEqual(server.mixed_split_arena(cfg), cfg)

    def test_without_ram_it_falls_back_to_the_file_cache(self):
        with mock.patch.object(rp, "_mem_available", return_value=1 << 30):
            out = server.mixed_split_arena(MIXED)
        self.assertIn("--mmap-experts", out["args"])
        self.assertNotIn("--shared-expert-arena", out["args"])


if __name__ == "__main__":
    unittest.main()
