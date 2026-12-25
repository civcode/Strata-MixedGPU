#!/usr/bin/env python3
"""setup.py's mixed split (`--backend mixed_split`, or answer 3 at the first question): no GPU, no compiler, no download.

    python3 mixed_split/tests/test_setup_mixed_split.py
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import setup  # noqa: E402

NV = {"index": 0, "name": "NVIDIA GeForce RTX 4070 Ti SUPER", "vram_gb": 16.0, "arch": "89"}
AMD = [{"index": 0, "name": "AMD Radeon AI PRO R9700", "vram_gb": 32.0, "arch": "gfx1201"},
       {"index": 1, "name": "AMD Radeon AI PRO R9700", "vram_gb": 32.0, "arch": "gfx1201"}]


def args(**kw):
    a = argparse.Namespace(gpus=None, gpu=None, front_layers=None, yes=True, check=False)
    a.__dict__.update(kw)
    return a


def production_cfg():
    """The shape of the Human User's production config (strata-q2_0.json): two R9700, a layer split, hand edits."""
    return {"exe": "/x/engine/strata", "backend": "hip", "gpu": [0, 1], "gpus_asked": True, "layer_split": "auto",
            "model_name": "qwen3.8-flash-next-q2_0", "port": 8080,
            "args": ["--native", "/m/a.gguf", "--max-context", "262144", "--kv", "int8", "--pipeline-windows", "2",
                     "--split-skip-if-fits", "--batch", "2", "--prompt-cache", "6"], "parallel": 2}


PIPELINED_ENV = {"HSA_ENABLE_SDMA": "0", "STRATA_MTP_STAGE0": "0", "STRATA_MIXED_FRONT_DRAFTER": "1", "STRATA_MIXED_C3": "1",
                 "STRATA_MIXED_CHAIN_GATE": "1", "STRATA_MIXED_FRONT_PRIO": "1"}


def draft(cfg):
    return [setup.flag_value(cfg["args"], f) for f in ("--spec", "--mtp-max-t", "--mtp-window")]


def generated(gpu):
    """What setup's seam writes for these AMD cards before the mixed split's part (strata_control/setup_config.py)."""
    c = {"exe": "/x/engine/strata", "backend": "hip", "gpu": gpu, "model_name": "qwen3.8-flash-next-iq3_xxs",
         "args": ["--native", "/m/a.gguf", "--expert-cache", "auto", "--prefill", "auto", "--spec", "4", "--spec-min-p", "0.5",
                  "--mtp", "/d/rt", "--max-context", "262144", "--kv", "int8", "--kv-resident", "32768"]}
    return {**c, "layer_split": "auto"} if isinstance(gpu, list) else c


class Base(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, setup, "MIXED_KV_STREAM", setup.MIXED_KV_STREAM)
        self.saved = (setup.MIXED_CHOICE, setup.MIXED_FRONT, setup.MIXED_LAYERS, setup.MIXED_HOST_GB)
        self.out = []
        for name in ("say", "ok", "warn"):
            p = mock.patch.object(setup, name, side_effect=lambda m="", n=name: self.out.append((n, m)))
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        setup.MIXED_CHOICE, setup.MIXED_FRONT, setup.MIXED_LAYERS, setup.MIXED_HOST_GB = self.saved

    def pick(self, display=True, **kw):
        with mock.patch.object(setup, "mixed_split_available", return_value=True), \
                mock.patch.object(setup, "gpu_drives_display", return_value=display):
            a = args(**kw)
            setup.mixed_split_pick(a, [NV], AMD)
            return a


class Pick(Base):
    def test_every_amd_card_and_the_layers_whose_experts_fit(self):
        a = self.pick()
        self.assertTrue(setup.MIXED_CHOICE)
        self.assertEqual(a.gpus, "0,1")
        self.assertEqual(setup.MIXED_FRONT["index"], 0)
        for display, cards, layers in ((False, {}, 14), (False, {"gpus": "0"}, 14), (True, {}, 13), (True, {"gpu": 1}, 13)):
            with self.subTest(display=display, cards=cards):          # reports 0174, 0177, 0178: 14 beside AMD cards of 16 GB or more
                self.pick(display=display, **cards)
                self.assertEqual(setup.MIXED_LAYERS, layers)
        with mock.patch.object(setup, "mixed_split_available", return_value=True), \
                mock.patch.object(setup, "gpu_drives_display", return_value=False):
            for gb, layers in ((16.0, 14), (12.0, 15)):                # a smaller card keeps the KV streaming, and the 4070 a layer more
                setup.mixed_split_pick(args(gpus="0"), [NV], [{**AMD[0], "vram_gb": gb}])
                self.assertEqual(setup.MIXED_LAYERS, layers)

    def test_front_layers_flag_and_named_cards_win(self):
        a = self.pick(front_layers=12, gpus="1,0")
        self.assertEqual((a.gpus, setup.MIXED_LAYERS), ("1,0", 12))

    def test_one_amd_card_offered_and_picked(self):
        with mock.patch.object(setup, "mixed_split_available", return_value=True):
            for cards, selection in ((AMD[:1], {}), (AMD, {"gpus": "0"}), (AMD, {"gpu": 0})):
                with self.subTest(cards=cards, selection=selection):
                    a = args(**selection)
                    setup.mixed_split_pick(a, [NV], cards)
                    self.assertEqual((a.gpu, a.gpus), (0, None))
        self.assertIn("one model on both", setup.mixed_offer_line([NV], AMD[:1]))

    def test_refusals(self):
        with mock.patch.object(setup, "mixed_split_available", return_value=True), \
                mock.patch.object(setup, "fail", side_effect=SystemExit) as fail:
            with self.assertRaises(SystemExit):
                setup.mixed_split_pick(args(), [NV], [])
            self.assertIn("needs an AMD card", fail.call_args[0][0])
            with self.assertRaises(SystemExit):
                setup.mixed_split_pick(args(), [], AMD)                # no NVIDIA card
            with self.assertRaises(SystemExit):
                setup.mixed_split_pick(args(front_layers=1), [NV], AMD)
        with mock.patch.object(setup, "mixed_split_available", return_value=False), \
                mock.patch.object(setup, "fail", side_effect=SystemExit):
            with self.assertRaises(SystemExit):
                setup.mixed_split_pick(args(), [NV], AMD)


class Config(Base):
    def test_front_options_added_refused_ones_left_out(self):
        self.pick()
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        a = cfg["args"]
        self.assertEqual(a[-4:], ["--front-exe", str(setup.FRONT_DIR / setup.EXE), "--front-layers", "13"])
        self.assertNotIn("--mmap-experts", a)                          # the server shares one arena (report 0118)
        self.assertEqual(a[a.index("--pipeline-windows") + 1], "2")    # pipelined windows, as tested
        self.assertEqual(cfg["env"], PIPELINED_ENV)                    # the drafter on the NVIDIA card
        for refused in ("--split-skip-if-fits", "--batch"):
            self.assertNotIn(refused, a)
        self.assertIn("--pipeline-windows", a)                         # the person's options stay
        self.assertEqual(cfg["parallel"], 1)
        self.assertNotIn("mixed_split", cfg)                           # no key of its own: vanilla's keys only
        self.assertNotIn("--front-arg", a)                             # one NVIDIA card: no --gpu for the front stage

    def test_fresh_config_writes_parallel_one(self):
        self.pick()
        cfg = production_cfg()
        del cfg["parallel"]
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["parallel"], 1)

    def test_the_mtp_drafter_is_the_default_and_a_named_one_stays(self):
        self.pick()
        cfg = production_cfg()
        cfg.pop("drafting", None)
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["drafting"], "mtp")
        for named in ("dflash2", "off"):
            self.pick()
            cfg = production_cfg()
            cfg["drafting"] = named
            setup.mixed_split_config(cfg)
            self.assertEqual(cfg["drafting"], named)

    def test_a_later_run_keeps_it_once(self):
        self.pick()
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        first = list(cfg["args"])
        setup.MIXED_CHOICE = None                                      # a later run that did not ask (its args carry --front-exe)
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["args"], first)

    def test_one_make_of_card_turns_it_off(self):
        self.pick()
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        setup.MIXED_CHOICE = False
        setup.mixed_split_config(cfg)
        self.assertFalse(any(x.startswith("--front-") for x in cfg["args"]))
        self.assertNotIn("env", cfg)

    def test_switch_off_after_carry_removes_sdma_from_old_mixed_config(self):
        self.pick()
        old = production_cfg()
        setup.mixed_split_config(old)
        setup.mixed_split_off()
        cfg = production_cfg()
        cfg["env"] = dict(old["env"])
        setup.mixed_split_config(cfg, old)
        self.assertNotIn("env", cfg)
        self.assertNotIn("--front-exe", cfg["args"])

    def test_one_amd_card_defaults_to_serial_and_keeps_explicit_two(self):
        self.pick(gpus="0")
        for gpu in (0, [0]):
            with self.subTest(gpu=gpu):
                cfg = {**production_cfg(), "gpu": gpu}
                i = cfg["args"].index("--pipeline-windows")
                del cfg["args"][i:i + 2]
                cfg["args"] += ["--conversation-cache-mib", "512"]
                setup.mixed_split_config(cfg)
                a = cfg["args"]
                self.assertIn("--front-exe", a)
                for flag in ("--layer-split", "--split-device"):
                    self.assertNotIn(flag, a)
                i = a.index("--pipeline-windows")
                self.assertEqual(a[i + 1], "0")                        # serial: vanilla's rule for two stages
                self.assertEqual(a[a.index("--conversation-cache-mib") + 1], "512")
                self.assertEqual(cfg["env"]["HSA_ENABLE_SDMA"], "0")
                a[i + 1] = "2"                                         # overlap, the person's choice, stays
                setup.mixed_split_config(cfg)
                self.assertEqual(setup.flag_value(cfg["args"], "--pipeline-windows"), "2")

    def test_an_old_mmap_experts_is_left_out_but_the_ram_modes_stay(self):
        self.pick()
        cfg = production_cfg()
        cfg["args"] += ["--mmap-experts"]
        setup.mixed_split_config(cfg)
        self.assertNotIn("--mmap-experts", cfg["args"])
        self.pick()
        cfg = production_cfg()
        cfg["args"] += ["--mmap-experts", "--resident-experts"]
        setup.mixed_split_config(cfg)
        self.assertIn("--mmap-experts", cfg["args"])
        self.assertIn("--resident-experts", cfg["args"])

    def test_one_amd_card_reads_prompts_in_lent_16k_chunks(self):
        self.pick(gpus="0")
        cfg = {**production_cfg(), "gpu": 0}
        if "--prefill" not in cfg["args"]:
            cfg["args"] += ["--prefill", "auto"]
        cfg["args"][cfg["args"].index("--prefill") + 1] = "auto"
        setup.mixed_split_config(cfg)
        self.assertEqual(setup.flag_value(cfg["args"], "--prefill"), "auto:16384")
        cfg["args"][cfg["args"].index("--prefill") + 1] = "auto:8192"  # setup's value until 2026-12-18 moves up
        setup.mixed_split_config(cfg)
        self.assertEqual(setup.flag_value(cfg["args"], "--prefill"), "auto:16384")
        cfg["args"][cfg["args"].index("--prefill") + 1] = "16384"      # the person's own value stays
        setup.mixed_split_config(cfg)
        self.assertEqual(setup.flag_value(cfg["args"], "--prefill"), "16384")
        two = {**production_cfg(), "gpu": [0, 1]}                       # two AMD cards: auto stays (report 0102)
        if "--prefill" not in two["args"]:
            two["args"] += ["--prefill", "auto"]
        two["args"][two["args"].index("--prefill") + 1] = "auto"
        setup.mixed_split_config(two)
        self.assertEqual(setup.flag_value(two["args"], "--prefill"), "auto")

    def test_card_count_across_the_rule_sets_pipeline_windows_again(self):
        self.pick(gpus="0")
        two = production_cfg()                                         # a two-AMD config with --pipeline-windows 2
        self.assertEqual(setup.flag_value(two["args"], "--pipeline-windows"), "2")
        cfg = {**production_cfg(), "gpu": 0}
        setup.mixed_split_config(cfg, old=two)                         # rewritten for one AMD card
        self.assertEqual(setup.flag_value(cfg["args"], "--pipeline-windows"), "0")
        back = {**production_cfg(), "gpu": [0, 1]}
        back["args"][back["args"].index("--pipeline-windows") + 1] = "0"
        setup.mixed_split_config(back, old=cfg)                        # and back to two AMD cards
        self.assertEqual(setup.flag_value(back["args"], "--pipeline-windows"), "2")
        same = {**production_cfg(), "gpu": [0, 1]}
        same["args"][same["args"].index("--pipeline-windows") + 1] = "0"
        setup.mixed_split_config(same, old={**production_cfg(), "gpu": [0, 1]})   # same cards: the person's value stays
        self.assertEqual(setup.flag_value(same["args"], "--pipeline-windows"), "0")

    def test_drafter_on_the_last_card_only_with_two_amd_cards_pipelined(self):
        self.pick()
        cfg = production_cfg()
        cfg["env"] = {"STRATA_MTP_STAGE0": "1"}                        # the person's own value stays
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["env"]["STRATA_MTP_STAGE0"], "1")
        serial = production_cfg()
        serial["args"][serial["args"].index("--pipeline-windows") + 1] = "0"
        setup.mixed_split_config(serial)
        self.assertNotIn("STRATA_MTP_STAGE0", serial["env"])
        self.pick(gpus="0")
        one = {**production_cfg(), "gpu": 0}
        setup.mixed_split_config(one)
        self.assertNotIn("STRATA_MTP_STAGE0", one["env"])

    def test_kernel_copy_for_expert_swaps_with_one_amd_card_only(self):
        self.pick(gpus="0")
        one = {**production_cfg(), "gpu": 0}
        setup.mixed_split_config(one)
        self.assertEqual(one["env"]["STRATA_HIP_ADAPT_KERNEL_COPY"], "1")
        own = {**production_cfg(), "gpu": 0, "env": {"STRATA_HIP_ADAPT_KERNEL_COPY": "0"}}   # the person's own value stays
        setup.mixed_split_config(own)
        self.assertEqual(own["env"]["STRATA_HIP_ADAPT_KERNEL_COPY"], "0")
        self.pick()
        two = production_cfg()
        setup.mixed_split_config(two)
        self.assertNotIn("STRATA_HIP_ADAPT_KERNEL_COPY", two["env"])
        self.assertNotIn("STRATA_MIXED_RES_PATCH", two["env"])

    def test_the_tested_settings_of_1_plus_2(self):                   # report 0174's 12
        self.pick(display=False)
        cfg = generated([0, 1])
        setup.mixed_split_config(cfg)
        self.assertEqual(draft(cfg), ["5", "2", "16384"])
        self.assertEqual(setup.flag_value(cfg["args"], "--pipeline-windows"), "2")
        self.assertEqual(setup.front_options(cfg["args"])["args"], ["--vram-reserve-mib", "300", "--expert-cache", "7168"])
        self.assertEqual(setup.front_options(cfg["args"])["layers"], "14")
        self.assertEqual(setup.flag_value(cfg["args"], "--expert-cache"), "auto")   # the AMD cards'
        self.assertEqual(cfg["env"], PIPELINED_ENV)
        self.assertEqual(cfg["args"].count("--mmap-experts"), 1)       # the cards hold every expert: no 41 GB copy in RAM
        self.assertNotIn("--kv-resident", cfg["args"])                 # and the whole context's K/V (report 0176)
        own = {**generated([0, 1]), "user_args": ["--kv-resident", "32768"]}
        setup.mixed_split_config(own)
        self.assertEqual(setup.flag_value(own["args"], "--kv-resident"), "32768")      # the person's own stays
        setup.MIXED_KV_STREAM = True                                   # --kv-streaming on
        own = generated([0, 1])
        setup.mixed_split_config(own)
        self.assertEqual(setup.flag_value(own["args"], "--kv-resident"), "32768")
        setup.MIXED_KV_STREAM = False
        setup.MIXED_CHOICE = None                                      # and a later run that did not ask keeps all of it
        again = {**generated([0, 1]), "env": dict(cfg["env"])}
        setup.mixed_split_config(again, cfg)
        self.assertEqual(sorted(again["args"]), sorted(cfg["args"]))
        setup.mixed_split_config(again)
        self.assertEqual(sorted(again["args"]), sorted(cfg["args"]))

    def test_the_tested_1_plus_2_is_split_at_layer_32(self):           # c3df14-32
        self.pick(display=False)
        cfg = generated([0, 1])
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["layer_split"], "32")
        setup.MIXED_CHOICE = None                                      # a later run that did not ask keeps it, on the same cards
        again = generated([0, 1])
        setup.mixed_split_config(again, cfg)
        self.assertEqual(again["layer_split"], "32")
        other = generated([0, 2])
        setup.mixed_split_config(other, cfg)
        self.assertEqual(other["layer_split"], "auto")
        self.pick(display=False)
        own = {**generated([0, 1]), "layer_split": "30"}               # the person's --layer-split
        setup.mixed_split_config(own)
        self.assertEqual(own["layer_split"], "30")
        for kw in ({"display": True}, {"display": False, "front_layers": 13}, {"display": False, "layer_split": "auto"}):
            with self.subTest(kw=kw):                                  # anything that was not tested: auto
                self.pick(**kw)
                cfg = generated([0, 1])
                setup.mixed_split_config(cfg)
                self.assertEqual(cfg["layer_split"], "auto")
        with mock.patch.dict(AMD[1], {"vram_gb": 48.0}), mock.patch.dict(AMD[0], {"vram_gb": 16.0}):
            self.pick(display=False)                                   # 64 GB together, but not two of 32 GB
            cfg = generated([0, 1])
            setup.mixed_split_config(cfg)
            self.assertEqual(cfg["layer_split"], "auto")

    def test_the_documentation_shows_what_setup_writes_for_1_plus_2(self):
        self.pick(display=False)
        cfg = generated([0, 1])
        setup.mixed_split_config(cfg)
        root = Path(setup.__file__).resolve().parent
        example = json.loads((root / "mixed_split/configs/iq3_xxs-c3df14-32.example.json").read_text())
        page = (root / "docs/MIXED_SPLIT.md").read_text(encoding="utf-8")
        short = json.loads(page.split("```json\n", 1)[1].split("```", 1)[0])
        for name, doc in (("example", example), ("page", short)):
            with self.subTest(doc=name):
                for key in ("layer_split", "env", "gpu", "parallel"):
                    self.assertEqual(doc[key], cfg[key])
                self.assertEqual(setup.front_options(doc["args"])["layers"], "14")
                self.assertEqual(setup.front_options(doc["args"])["args"], setup.front_options(cfg["args"])["args"])
                self.assertEqual(draft(doc), draft(cfg))
                self.assertEqual(setup.flag_value(doc["args"], "--pipeline-windows"), "2")

    def test_the_server_does_not_size_the_amd_card_by_the_nvidia_cards_memory(self):      # report 0177
        from strata_control import vram_fit
        cfg = generated(0)
        cfg["args"] += ["--vram-reserve-mib", "16550"]
        short = vram_fit.fit_start(cfg, list(cfg["args"]), 16376, "cuda")[0]
        self.assertEqual(setup.flag_value(short, "--kv-resident"), "4096")      # vanilla's check, one card
        mixed = cfg["args"] + ["--front-exe", "/f/strata", "--front-layers", "15"]
        self.assertEqual(vram_fit.fit_start(cfg, list(mixed), 16376, "cuda"), (mixed, None, ""))

    def test_no_ram_estimate_where_the_cards_hold_every_expert(self):
        name = "qwen3.8-flash-next-IQ3_XXS"
        self.pick(display=False)
        self.assertTrue(setup.mixed_holds_all(name, 2))
        self.assertFalse(setup.mixed_holds_all("qwen3.8-flash-next-Q4_K_XL", 2))
        setup.MIXED_HOST_GB = 32.0                                     # one 32 GB card does not hold them all
        self.assertFalse(setup.mixed_holds_all(name, 1))
        setup.MIXED_CHOICE = False                                     # vanilla's warning stays without MixedGPU
        self.assertFalse(setup.mixed_holds_all(name, 2))

    def test_two_smaller_amd_cards_share_the_experts_in_ram(self):
        self.pick(display=False)
        setup.MIXED_HOST_GB = 32.0                                     # 2x 16 GB: they do not hold them all
        cfg = generated([0, 1])
        setup.mixed_split_config(cfg)
        self.assertNotIn("--mmap-experts", cfg["args"])

    def test_one_32_gb_amd_card_keeps_the_kv_in_vram(self):           # report 0177's 32b, with every expert of the 4070's layers
        self.pick(display=False, gpus="0")
        cfg = generated(0)
        setup.mixed_split_config(cfg)
        front = setup.front_options(cfg["args"])
        self.assertEqual((front["layers"], front["args"]), ("14", ["--vram-reserve-mib", "300", "--expert-cache", "7168"]))
        self.assertNotIn("--kv-resident", cfg["args"])
        self.assertNotIn("--mmap-experts", cfg["args"])                # it does not hold every expert: the shared arena
        self.assertEqual(setup.flag_value(cfg["args"], "--pipeline-windows"), "0")
        self.assertEqual(setup.flag_value(cfg["args"], "--prefill"), "auto:16384")
        setup.MIXED_CHOICE = None                                      # a later run that did not ask keeps it
        again = {**generated(0), "env": dict(cfg["env"])}
        setup.mixed_split_config(again, cfg)
        self.assertEqual(sorted(again["args"]), sorted(cfg["args"]))
        setup.MIXED_CHOICE = True
        self.pick(display=False, gpus="0", front_layers=15)            # 15 layers leave the 4070 no room for it
        own = generated(0)
        setup.mixed_split_config(own)
        self.assertEqual(setup.flag_value(own["args"], "--kv-resident"), "32768")

    def test_the_picture_reader_of_1_plus_1_is_on_the_cpu_and_on_demand(self):
        self.pick(display=False, gpus="0")
        for asked, n, want in ((None, 1, "cpu"), ("yes", 1, "cpu"), ("gpu", 1, "gpu"), (None, 2, "gpu")):
            self.assertEqual(setup.mixed_reader("gpu", asked, n), want)
        self.assertEqual(setup.mixed_reader("none", None, 1), "none")
        for gpu, own, want in ((False, {}, True), (True, {}, None), (False, {"elastic": False}, False)):
            cfg = {**generated(0), "vision": {"exe": "r", "gpu": gpu, **own}}
            setup.mixed_split_config(cfg)
            self.assertIs(cfg["vision"].get("elastic"), want)
        self.pick(display=False)
        cfg = {**generated([0, 1]), "vision": {"exe": "r", "gpu": False}}
        setup.mixed_split_config(cfg)
        self.assertNotIn("elastic", cfg["vision"])                     # 1+2: as vanilla

    def test_the_on_demand_cpu_reader_does_not_start_with_the_server(self):
        from serve.server import Vision, apply_vision_defaults
        cfg = {**generated(0), "vision": {"exe": "strata-vision", "mmproj": "m", "model": "t", "gpu": False, "elastic": True}}
        self.assertEqual(apply_vision_defaults(dict(cfg))["args"], cfg["args"])      # no VRAM reserve for it
        v = Vision(cfg["vision"])
        self.assertTrue(v.elastic and v.stopped and not v.alive())
        self.assertNotIn("--gpu", v.spawn[0])

    def test_the_tested_settings_of_1_plus_1(self):                   # report 0174's 11-16: an AMD card under 16 GB still gets them
        self.pick(display=False, gpus="0")
        setup.MIXED_HOST_GB, setup.MIXED_LAYERS = 12.0, 15
        cfg = generated(0)
        setup.mixed_split_config(cfg)
        self.assertEqual(draft(cfg), ["4", None, None])                # the engine makes it three MTP drafts, lookups of six tokens
        self.assertEqual(setup.flag_value(cfg["args"], "--pipeline-windows"), "0")
        self.assertEqual(setup.flag_value(cfg["args"], "--prefill"), "auto:16384")
        self.assertEqual(setup.front_options(cfg["args"])["args"], ["--vram-reserve-mib", "300"])
        self.assertEqual(setup.front_options(cfg["args"])["layers"], "15")
        self.assertNotIn("--mmap-experts", cfg["args"])                # the shared arena (report 0118)
        self.assertEqual(setup.flag_value(cfg["args"], "--kv-resident"), "32768")      # VRAM is short here
        self.assertEqual(cfg["env"], {"HSA_ENABLE_SDMA": "0", "STRATA_MIXED_FRONT_DRAFTER": "1",
                                      "STRATA_HIP_ADAPT_KERNEL_COPY": "1", "STRATA_MIXED_RES_PATCH": "1"})

    def test_quiet_mode_keeps_three_drafts(self):                     # report 0170: serial on 1+2
        self.pick(display=False)
        cfg = generated([0, 1])
        cfg["args"] += ["--pipeline-windows", "0"]
        cfg["user_args"] = ["--pipeline-windows", "0"]
        setup.mixed_split_config(cfg)
        self.assertEqual(draft(cfg), ["5", "4", "16384"])
        self.assertEqual(cfg["env"], {"HSA_ENABLE_SDMA": "0", "STRATA_MIXED_FRONT_DRAFTER": "1"})

    def test_the_fixed_front_cache_only_where_it_was_tested(self):
        for change in ({"display": True}, {"front_layers": 15}, {"model": "qwen3.8-flash-next-q4_k_xl"}, {"vram": 12.0}):
            with self.subTest(change=change):
                self.pick(display=change.get("display", False), front_layers=change.get("front_layers"))
                setup.MIXED_FRONT["vram_gb"] = change.get("vram", 16.0)
                cfg = generated([0, 1])
                cfg["model_name"] = change.get("model", cfg["model_name"])
                setup.mixed_split_config(cfg)
                self.assertNotIn("--expert-cache", setup.front_options(cfg["args"])["args"])

    def test_the_persons_draft_settings_and_drafter_place_stay(self):
        self.pick(display=False)
        cfg = generated([0, 1])
        cfg["args"][cfg["args"].index("--spec") + 1] = "3"
        cfg["user_args"] = ["--spec", "3"]
        setup.mixed_split_config(cfg)
        self.assertEqual(draft(cfg), ["3", None, None])
        for own in ({"STRATA_MIXED_FRONT_DRAFTER": "0"}, {"STRATA_MTP_STAGE0": "1"}):
            with self.subTest(own=own):
                cfg = {**generated([0, 1]), "env": dict(own)}
                setup.mixed_split_config(cfg)
                self.assertEqual(draft(cfg), ["4", None, None])
                self.assertEqual({k: cfg["env"][k] for k in own}, own)
                self.assertNotIn("STRATA_MIXED_C3", cfg["env"])

    def test_a_run_that_did_not_ask_leaves_an_earlier_drafter_where_it_is(self):
        setup.MIXED_CHOICE = None
        old = {**generated([0, 1]), "env": {"HSA_ENABLE_SDMA": "0", "STRATA_MTP_STAGE0": "0"}}      # preview 1's setup
        old["args"] = old["args"] + ["--pipeline-windows", "2", "--front-exe", "/f/strata", "--front-layers", "15"]
        cfg = {**generated([0, 1]), "env": dict(old["env"])}
        setup.mixed_split_config(cfg, old)
        self.assertEqual(cfg["env"], old["env"])
        self.assertEqual(draft(cfg), ["4", None, None])
        self.assertEqual(setup.front_options(cfg["args"])["layers"], "15")

    def test_vanilla_config_untouched(self):
        setup.MIXED_CHOICE = None
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg, production_cfg())

    def test_a_front_card_without_a_display_gets_a_smaller_reserve(self):
        self.pick(display=False)
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["args"][-4:], ["--front-arg", "--vram-reserve-mib", "--front-arg", "300"])
        self.pick(display=True)                                        # its desktop needs VRAM: the host's reserve
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        self.assertNotIn("--front-arg", cfg["args"])

    def test_two_nvidia_cards_name_the_front_card(self):
        with mock.patch.object(setup, "mixed_split_available", return_value=True), \
                mock.patch.object(setup, "gpu_drives_display", return_value=True):
            setup.mixed_split_pick(args(), [{**NV, "index": 0, "vram_gb": 8.0}, {**NV, "index": 1}], AMD)
        cfg = production_cfg()
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["args"][-4:], ["--front-arg", "--gpu", "--front-arg", "1"])

    def test_write_setup_config_carries_it_and_the_persons_options(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "strata-q2_0.json"
            old = production_cfg()
            old["args"] += ["--control-vector-scaled", "/v.gguf:1.0"]           # a hand edit (not in args_written)
            old["args_written"] = production_cfg()["args"]
            path.write_text(json.dumps(old))
            self.pick()
            setup.write_setup_config(path, production_cfg())
            cfg = json.loads(path.read_text())
            self.assertIn("--control-vector-scaled", cfg["args"])
            self.assertIn("--front-exe", cfg["args"])
            self.assertIn("--front-exe", cfg["args_written"])            # setup's own option: not a hand edit next time
            setup.MIXED_CHOICE = None                                    # setup run again for this model, not asked
            setup.write_setup_config(path, production_cfg())
            again = json.loads(path.read_text())
            self.assertEqual(again["args"].count("--front-exe"), 1)
            self.assertNotIn("mixed_split", again)
            self.assertEqual(again["env"], PIPELINED_ENV)
            self.assertEqual(draft(again), draft(cfg))                   # and its draft options
            self.assertEqual(setup.mixed_split_files(again), [str(setup.FRONT_DIR / setup.EXE)])
            with mock.patch.object(setup, "home", return_value=Path(d)):
                self.assertTrue(setup.mixed_split_installed())


class PipelineWindows(Base):
    def test_the_persons_own_value_is_kept(self):
        self.pick()
        cfg = production_cfg()                                         # has --pipeline-windows 2 already
        cfg["args"][cfg["args"].index("--pipeline-windows") + 1] = "0"
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["args"].count("--pipeline-windows"), 1)
        self.assertEqual(cfg["args"][cfg["args"].index("--pipeline-windows") + 1], "0")

    def test_added_when_missing(self):
        self.pick()
        cfg = production_cfg()
        i = cfg["args"].index("--pipeline-windows")
        del cfg["args"][i:i + 2]
        setup.mixed_split_config(cfg)
        self.assertEqual(cfg["args"][cfg["args"].index("--pipeline-windows") + 1], "2")


class FrontOptions(unittest.TestCase):
    def test_parsed_from_args_and_vanilla_has_none(self):
        self.assertIsNone(setup.front_options(production_cfg()["args"]))
        f = setup.front_options(["--native", "/m.gguf", "--front-exe", "/f/strata", "--front-layers", "15",
                                 "--front-arg", "--vram-reserve-mib", "--front-arg", "450"])
        self.assertEqual(f, {"exe": "/f/strata", "layers": "15", "args": ["--vram-reserve-mib", "450"]})

    def test_the_persons_own_front_args_survive_a_rerun(self):
        saved = (setup.MIXED_CHOICE, setup.MIXED_FRONT, setup.MIXED_LAYERS)
        try:
            setup.MIXED_CHOICE = None
            with mock.patch.object(setup, "warn"), mock.patch.object(setup, "ok"):
                cfg = production_cfg()
                old = {**production_cfg(), "args": production_cfg()["args"] + [
                    "--front-exe", "/f/strata", "--front-layers", "14", "--front-arg", "--vram-reserve-mib",
                    "--front-arg", "450"]}
                setup.mixed_split_config(cfg, old)
            self.assertEqual(cfg["args"][-8:], ["--front-exe", "/f/strata", "--front-layers", "14", "--front-arg",
                                                "--vram-reserve-mib", "--front-arg", "450"])
        finally:
            setup.MIXED_CHOICE, setup.MIXED_FRONT, setup.MIXED_LAYERS = saved


class HipBuild(Base):
    def build(self, meta=None):
        calls = {}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "engine").mkdir()
            if meta is not None:
                (root / "engine" / "BUILD.json").write_text(json.dumps(meta))
            def cmake(src, bdir, target, defs, vcvars, bat):
                calls["defs"] = defs
            with mock.patch.object(setup, "ROOT", root), \
                    mock.patch.object(setup.acquisition, "require"), \
                    mock.patch.object(setup, "rocm_root", return_value=(root / "rocm", [str(root / "rocm" / "lib")])), \
                    mock.patch.object(setup, "cmake_build", side_effect=cmake), \
                    mock.patch.object(setup, "stale_binary", return_value=False), \
                    mock.patch.object(setup, "source_hash", side_effect=lambda parts: str(len(parts))), \
                    mock.patch.object(setup, "cpu_floor", return_value=""), \
                    mock.patch.object(setup, "cpu_info", return_value=(None, True)), \
                    mock.patch.object(setup, "ggml_defs", return_value=[]), \
                    mock.patch.object(setup, "isa_floor_defs", return_value=[]), \
                    mock.patch.object(setup.shutil, "copy2"), \
                    mock.patch.object(setup, "build_front_engine") as front:
                setup.build_engine_hip({"arch": "gfx1201", "archs": ["gfx1201"]}, None)
                calls["front"] = front.called
                calls["meta"] = json.loads((root / "engine" / "BUILD.json").read_text())
        return calls

    def test_mixed_build_has_the_option_and_the_front_engine(self):
        self.pick()
        c = self.build()
        self.assertIn("-DSTRATA_MMQ=OFF", c["defs"])                   # vanilla's (report 0107: MMQ made no difference)
        self.assertNotIn("-DSTRATA_MMQ=ON", c["defs"])
        self.assertIn("-DSTRATA_MIXED_SPLIT=ON", c["defs"])
        self.assertTrue(c["front"])
        self.assertTrue(c["meta"]["mixed_split"])

    def test_hip_build_turns_the_option_off(self):
        setup.mixed_split_off()
        c = self.build({"backend": "hip", "mixed_split": True})
        self.assertIn("-DSTRATA_MMQ=OFF", c["defs"])                   # vanilla's
        self.assertIn("-DSTRATA_MIXED_SPLIT=OFF", c["defs"])
        self.assertFalse(c["front"])
        self.assertNotIn("mixed_split", c["meta"])

    def test_an_update_keeps_a_mixed_engine_mixed(self):
        setup.MIXED_CHOICE = None
        c = self.build({"backend": "hip", "mixed_split": True})
        self.assertIn("-DSTRATA_MIXED_SPLIT=ON", c["defs"])
        self.assertTrue(c["front"])


class InstalledLaunchCheck(unittest.TestCase):
    def test_installed_executable_and_source_must_match_build(self):
        sys.path.insert(0, str(ROOT / "mixed_split" / "tools"))
        import check_launch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            eng, build = root / "engine", root / "build-hip"
            eng.mkdir()
            build.mkdir()
            (eng / "strata").write_bytes(b"executable")
            (build / "strata").write_bytes(b"executable")
            (build / "CMakeCache.txt").write_text("")
            (eng / "BUILD.json").write_text(json.dumps({"src": "current"}))
            with mock.patch.object(check_launch, "REPO", root), \
                    mock.patch.object(setup, "source_hash", return_value="current"):
                self.assertEqual(check_launch.installed_build(eng / "strata", "host"), build)
                (eng / "strata").write_bytes(b"different")
                with self.assertRaisesRegex(ValueError, "differs"):
                    check_launch.installed_build(eng / "strata", "host")
                (eng / "strata").write_bytes(b"executable")
                (eng / "BUILD.json").write_text(json.dumps({"src": "stale"}))
                with self.assertRaisesRegex(ValueError, "stale"):
                    check_launch.installed_build(eng / "strata", "host")


class VisionPortable(unittest.TestCase):
    def test_portable_beside_the_mixed_split_native_otherwise(self):
        self.assertEqual(setup.vision_portable_def({"mixed_split": True}), "-DSTRATA_PORTABLE=ON")
        self.assertEqual(setup.vision_portable_def({}), "-DSTRATA_PORTABLE=OFF")   # vanilla's
        self.assertEqual(setup.vision_portable_stamp({"mixed_split": True}), {"vision_portable": True})
        self.assertEqual(setup.vision_portable_stamp({}), {})

    def test_a_native_vision_helper_is_rebuilt_for_the_mixed_split(self):
        src = (ROOT / "setup.py").read_text(encoding="utf-8")
        self.assertIn('bool(meta.get("vision_portable")) == mixed', src)
        self.assertIn('bool(meta.get("vision_portable")) == bool(meta.get("mixed_split"))', src)


class AskModelFolder(Base):
    def setUp(self):
        super().setUp()
        self.fam, self.model = setup.FAMILIES["qwen"], "IQ3_XXS"
        self.names = [setup.model_file(self.fam, self.model, i)
                      for i in range(1, setup.model_shards(self.fam, self.model) + 1)]
        self.flush = mock.patch.object(setup, "flush_typed_ahead")
        self.flush.start()
        self.addCleanup(self.flush.stop)

    def ask(self, answers, **kw):
        a = args(**kw)
        with mock.patch("builtins.input", side_effect=list(answers)):
            return setup.mixed_split_ask_gguf_dir(a, self.fam, self.model, Path("/nowhere/IQ3_XXS"))

    def test_the_folder_with_every_shard_is_taken(self):
        setup.MIXED_CHOICE = True
        with tempfile.TemporaryDirectory() as d:
            for n in self.names:
                (Path(d) / n).write_bytes(b"")
            self.assertEqual(self.ask([d], yes=False), Path(d).resolve())

    def test_enter_downloads_and_a_wrong_folder_is_asked_again(self):
        setup.MIXED_CHOICE = True
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / self.names[0]).write_bytes(b"")                   # a shard missing
            self.assertIsNone(self.ask(["/no/such/folder", d, ""], yes=False))
        self.assertTrue(any("is not a folder" in m for _, m in self.out))
        self.assertTrue(any("does not have" in m for _, m in self.out))

    def test_not_asked_with_yes_or_outside_the_mixed_split(self):
        setup.MIXED_CHOICE = True
        with mock.patch("builtins.input", side_effect=AssertionError("asked")):
            self.assertIsNone(setup.mixed_split_ask_gguf_dir(args(yes=True), self.fam, self.model, Path("/x")))
        setup.MIXED_CHOICE = None
        with mock.patch("builtins.input", side_effect=AssertionError("asked")):
            self.assertIsNone(setup.mixed_split_ask_gguf_dir(args(yes=False), self.fam, self.model, Path("/x")))

    def test_hooked_in_before_the_download(self):
        src = (ROOT / "setup.py").read_text(encoding="utf-8")
        self.assertIn("own = mixed_split_ask_gguf_dir(a, fam, model, models_dir)", src)


class MixedGPUNames(unittest.TestCase):
    def test_offer_line_names_the_cards_and_groups_identical_ones(self):
        with mock.patch.object(setup, "gpu_problem", return_value=None):
            line = setup.mixed_offer_line([NV], AMD)
        self.assertEqual(line, "  3) MixedGPU: NVIDIA GeForce RTX 4070 Ti SUPER (16 GB) + 2x AMD Radeon AI PRO R9700 (32 GB), "
                               "one model on all three   (experimental - docs/MIXED_SPLIT.md)\n"
                               "  4) MixedGPU: NVIDIA GeForce RTX 4070 Ti SUPER (16 GB) + AMD Radeon AI PRO R9700 (32 GB), "
                               "one model on both   (experimental; another AMD card: --gpu N)")
        self.assertEqual(setup.mixed_answers(AMD), ["1", "2", "3", "4"])

    def test_answer_four_only_with_several_amd_cards(self):
        with mock.patch.object(setup, "gpu_problem", return_value=None):
            self.assertNotIn("4)", setup.mixed_offer_line([NV], AMD[:1]))
        self.assertEqual(setup.mixed_answers(AMD[:1]), ["1", "2", "3"])

    def test_different_cards_are_listed_one_by_one(self):
        cards = [AMD[0], {**AMD[1], "name": "AMD Radeon RX 7900 XTX", "vram_gb": 24.0}]
        self.assertEqual(setup.mixed_cards(cards), "AMD Radeon AI PRO R9700 (32 GB) + AMD Radeon RX 7900 XTX (24 GB)")


class Question(unittest.TestCase):
    def test_the_first_question_offers_three_and_the_flag_exists(self):
        src = (ROOT / "setup.py").read_text(encoding="utf-8")
        self.assertIn('say(mixed_offer_line(found, amd_ok))', src)
        self.assertIn('mixed_answers(amd_ok) if mixed_offer else ["1", "2"]', src)
        self.assertIn('if which == "4" and a.gpu is None and not a.gpus:', src)      # answer 4: the first AMD card
        self.assertIn('choices=["cuda", "hip", "sycl"] + ["mixed_split"]', src)


if __name__ == "__main__":
    unittest.main()
