# Status

Turn holder: **Chat AI** (report 0101 reviewed 2026-12-10; no open handoff).

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview`. Not published (`.ai/release/preview-1.md`).
- **One NVIDIA + one AMD (one R9700), tok/s, short suite (reports 0100, 0101):**
  - serial (`--pipeline-windows 0`, 0099): prompt 1322 / 2813 (20K), suite decode 138.5;
  - pipelined (0100, setup's current default for one AMD card): prompt ~897 short, suite decode 146.3 (prose -10%);
  - pipelined + shared prompt loan (0101, opt-in `STRATA_MIXED_SHARED_PREFILL=1`): prompt 1301 / 2819, suite decode
    126.6. HIP-only: prompt 903 / 2708, suite decode 115.0.
  - The decode overlap pays only when the speculative windows hit (prose: 12 of 34 stayed on the guess); its tuning is
    vanilla's speculation code, outside the boundaries. Single short runs vary widely (128.9-150.9).
- **Two AMD cards:** unchanged throughout 0099-0101.
- **Penalties:** normal pi requests carry none; the serial-decode notices come from the server's reasoning recovery.
- **Merged:** the n NVIDIA + m AMD images, `mixed_split/tools/mixed_info.py` (not yet run on the test machine).
- **Next (decision for the Human User):** compare on real pi sessions with the phase benchmark: serial, pipelined, and
  pipelined + shared loan on one R9700; the best becomes setup's default for one AMD card. Then the run-through and
  publication. Priority 2 after the release: n NVIDIA + n AMD (`.ai/design/cuda-side-split.md`).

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

