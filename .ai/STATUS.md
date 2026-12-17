# Status

Turn holder: **Coding Agent** (handoff 0107 open, 2026-12-17).

- **Milestone:** preview 1 published (tag `mixed-split-0.2.15-preview-1`); work continues on `release/mixed-split-preview`,
  merged to `main` on the Human User's request. Workflow 1.6 adopted 2026-12-17 (`.ai/PROJECT.md`: storage, the
  after-run check).
- **Last known-good:** tag `mixed-split-0.2.15-preview-1`; the release engines on the test machine (2026-12-17
  benchmarks, commit `d9a00194`).
- **2026-12-17 benchmarks (Human User, `tools/strata_bench.py --long`, thinking off, medians):** 2x R9700 32K prompt
  5,497 tok/s, agent decode 78; NVIDIA + 2x R9700 4,333 / 107; NVIDIA + 1 R9700 with `--pipeline-windows 0`
  2,825 / 103 (with 2: 1,753); one R9700 3,490 / 96. The second R9700's slot runs at PCIe gen4 x8 (trained down from
  gen5; no AER errors); the Human User investigates.
- **Reports 0102-0103:** 1+2 reads prompts fastest with `auto` (8K chunks); larger chunks are slower. 1+1 had a
  bug in the release: a prompt longer than one chunk failed at its first checkpoint (the front stage read ahead).
  Fixed (`pf_snapshot_due` for one AMD card, built and checked in 0103). With lent 8K chunks (`auto:8192`, setup's
  1+1 default since 0103) 1+1 reads 32K prompts at 3,527 tok/s (bare `auto` 2,763; same-session HIP-only 3,085),
  decode unchanged.
- **Report 0104:** the build and the checkpoint fix do not change decode (ranges overlap at each context); the
  context does: NVIDIA + 2x R9700 chat decode 97.8 at 64K, 82.9 at 262K, on the installed engines too. Not a
  regression of this branch. Report 0105: the cause is the front stage's expert cache (7,513 of its 7,680 experts at
  262K with a 450 MiB reserve); a 300 MiB reserve fills it and brings chat decode back (98). Setup now writes 300 on
  an NVIDIA card without a display. (0105's handoff assumed `--kv-resident 32768` in the source config; it had none.)
- **Report 0106 (same session, same HIP engine, 262K, front reserve 300):** NVIDIA + 2x R9700 against the two
  R9700s at vanilla's own default (`v-auto`: pipelined, drafter on the first card): chat decode 99.5 vs 92.3 (+8%),
  agent decode 103.4 vs 95.5 (ranges overlap with `v-serial`'s 103.8: no measurable gain), prompt 4K/16K/32K
  2,535/3,867/4,282 vs 2,734/3,937/4,474 (-7/-2/-4%). The earlier "+37% agent decode, -20% prompt" came from a weaker
  baseline (78 tok/s; config not recorded; the Human User's HIP-only config puts the drafter on the last card).
  `--front-layers 12`: prompt +2-4%, decode -2-5%; a CUDA front stage with MMQ (with or without MMQ_DIRECT): no gain.
  The trace marks chunk starts only, so per-stage durations stay unmeasured.
- **Correction (2026-12-17):** reports 0102-0106 ran 262K with all of the K/V in VRAM: their source config was written
  for a smaller context and `--max-context` raised it. Setup writes `--kv-resident 32768` there on this PC
  (`kv_streaming_wanted`), as in the Human User's 5,497 run. Relative comparisons within one report stand; absolute
  numbers are low, and the vanilla-vs-MixedGPU picture must be measured again with setup's configs.
  `chunk_sweep.py` now refuses such variants (`--allow-resident-kv` to run them on purpose).
- **Handoff 0107:** the MMQ hypothesis on 2x R9700 (MMQ build vs not, fused prompt experts on/off), with the
  config as setup writes it, `h-ref` reproducing 5,497, and the calibration's `--adapt-*` on and off.
- **Next (Human User, 2026-12-17):** (1) an R9700 limited to 16 GB (`--vram-reserve-mib` ~16,900) alone vs with the
  NVIDIA card: the case where the extra VRAM should matter; (2) one synthetic agent session
  (`agent_session.py --context 131072 --compactions 1`) to measure its duration before a MixedGPU-vs-vanilla comparison
  on long contexts; (3) a preview 2 with the checkpoint fix, `auto:8192` for one AMD card and the 300 MiB front reserve.
- **Preview 2 candidate:** the checkpoint fix (prompts longer than one chunk on one AMD card) and `auto:8192`.
- **Setup since the release:** one-AMD default `--pipeline-windows 0` set again when the AMD card count changes;
  answer 4 (NVIDIA + one AMD card); the benchmark report's layout summary and PCIe links.
- **Two agents on one slot (`parallel: 1`):** non-finite logits after conversation switches; the restore path is the
  suspect (`.ai/HARDENING.md`: host-to-GPU restore copies still read pageable memory). Not yet investigated.

## Backlog: after the first release (Human User, 2026-12-10)

1. **Overlapping decode for one NVIDIA + one AMD card that really pays** (`.ai/design/overlap-1plus1.md`):
   - **c3:** the front stage as a pipeline stage of its own, the AMD card one stage (no split on one card); a change to
     vanilla's pipelined loop, which needs the Human User's agreement to the contract change;
   - **option A** of report 0095 (`.ai/design/drafter-placement.md`): the MTP drafter on the NVIDIA card, about
     1,500-2,500 lines, link protocol 5, the drafter's state across processes. Vanilla's own rule: a two-stage pipeline
     pays off only with the drafter on the first stage's card.
2. **More than one NVIDIA card** (`.ai/design/cuda-side-split.md`), together with 1: the NVIDIA side becomes a real
   pipeline stage there too.

## Fresh-clone run-through (Human User, 2026-12-10, commit 33baffaec)

Setup from a fresh clone with the existing data folder and the model-folder question, then `./bench.sh`:
- **1 NVIDIA + 2 AMD:** config `"gpu": [0, 1]`, `layer_split auto`, `--pipeline-windows 2`; starts, serves, ends cleanly.
  Suite at setup's own options (`--spec 4`, not the tuned config): decode 99.2 short / 100.7 agent tok/s, prompt
  2,556 (4K) / 3,870 (16K) tok/s.
- **1 NVIDIA + 1 AMD (`--gpu 0`):** config `"gpu": 0`, no layer split, `--pipeline-windows 0`; one AMD stage, 32,768
  prompt rows; starts, serves, ends cleanly. Decode 98.7 short / 106.2 agent tok/s, prompt 2,256 / 2,791 tok/s.
- No GPU fault lines in the kernel log. Short-chat decode ranges are wide (one run of 32.8 tok/s in the 1+1 suite).
- Collector fixes from these reports: the newest server start only, hit rates summarised, the NVIDIA link at its
  maximum generation (an idle card reads gen1), the AMD link through the card's own switch (the slot's x8, not x16),
  the in-kernel amdgpu as the driver, kernel lines limited to faults and warnings, setup's installed vision helper
  accepted by the launch check.

