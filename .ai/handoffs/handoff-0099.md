# Handoff 0099

## Tier

1. The mixed split must run with **one NVIDIA card and one AMD card**, which the current code does not support, and the
right change depends on what the engine does on the cards: whether a single-stage AMD host can take the front stage
with small fixes, or needs more. Each step has to be judged by a build and a run.

## Objective

Make MixedGPU work with **one NVIDIA card plus one AMD card**, end to end through setup, correct and stable, before
publication (Human User, 2026-12-10: "the majority of people who want to try this will only have one CUDA and one AMD
card"). Two or more AMD cards must keep working exactly as now.

GPU runs are allowed (Human User, 2026-12-10). First rule (`.ai/PROJECT.md`): `HSA_ENABLE_SDMA=0` in every GPU process.

## Context

Chat AI read the code (not built or run):

- **Setup refuses one AMD card** in `mixed_split_pick` ("two or more AMD cards") and in `mixed_split_config`
  ("this model is set up on one AMD card ... it runs without it").
- **The engine requires the host's layer split:** `generate.cpp` near "the host needs an explicit --layer-split for
  its own cards". The front stage attaches to stage 0 of that split (`stage_ver(st).set_stage(st == 0 ? front_lb ...,
  hand_first)` near "the first stage starts at front_lb and reads the front stage's hand-off"; the pipelined `ver_b`
  near "the odd windows' hand-off from the front stage").
- **With one AMD card**, `--layer-split auto` clears itself ("one GPU visible, so no split"), so no stage gets the
  front stage's hand-off. Many `front_lb` places already treat the host's first stage generally (session sizing,
  trimmed weights, prefill `pf_parts`, `set_remote_in`), but the verifier wiring is inside the split setup.
- **Vanilla pipelines windows only with two or more stages** (`pipe = o.pipeline_windows > 0 && n_stages >= 2 &&
  !split_same ...`). In the current design the front stage is part of the host's stage 0, so with one AMD card the
  windows would run serially unless the design changes.
- **Vanilla's same-card split** (`--layer-split K --split-device 0`, `split_same`) gives two stages on one card. It
  disables the pipeline and refuses conversation parking ("conversation parking does not support a layer split on one
  GPU"). It may make the current mixed code run with one AMD card unchanged: a cheap first experiment, not
  necessarily the answer.
- To run with one AMD card on the test machine, use only the first R9700 (config `"gpu": [0]`, setup `--gpus 0`, or
  `HIP_VISIBLE_DEVICES=0` for the HIP process). The second R9700 stays idle.

## Tasks

1. **Find the working path**, in this order, and stop at the first that meets the completion criteria:
   - (a) the same-card split with the current code, if it runs correctly;
   - (b) a single-stage host: wire the front stage into the host's only stage, so no host layer split is needed;
   - (c) only if (b) works and serial windows are much slower than the two-card setup per token: a design note on
     pipelining the front stage as a stage of its own (report it; build it only if it is small and inside the
     boundaries below).
2. **Setup:** allow one AMD card for MixedGPU, writing the options the chosen path needs (for example the same-card
   split's `--layer-split K --split-device 0` and `--conversation-cache-mib 0`, or nothing extra for (b)). Keep the two-card
   behaviour unchanged. Update `mixed_split/tests/test_setup_mixed_split.py`.
3. **Run it:** install through setup from this checkout with one AMD card (`./setup.sh --setup --backend mixed_split
   --gpus 0 ...`, the existing IQ3_XXS files via `--gguf-dir`), start, chat, stop with Ctrl-C.
4. **Check it:**
   - correctness: short greedy prompts against the HIP-only build on the same single R9700; the first answer tokens
     match, or differ only by the near-tie criterion of `.ai/RC.md`;
   - a session with cached conversations (several turns, one restore), as in `mixed_split/tools/agent_session.py`;
   - speed: decode and prompt tok/s against HIP-only on one R9700, a few short runs each, alternating;
   - two AMD cards: one start and one chat with the current two-card config still work.
5. **Docs:** `docs/MIXED_SPLIT.md` (requirements, Limits, Tuning), `README.md` ("You need ..."), `.ai/DIVERGENCE.md` for
   every engine change, with what was measured.

## Constraints

- The project rules apply (`.ai/PROJECT.md`): vanilla code wherever possible; every engine change inside
  `#if defined(STRATA_MIXED_SPLIT)`; `check_off_is_vanilla.py` stays 6 of 6 (or names a new changed file, still
  vanilla with the option off); `setup.py` changes only in the marked `MIXED_SPLIT` block and hooks.
- Design decisions inside these boundaries are yours; record each in the report. A change to vanilla's scheduling,
  speculation or cache logic, or a new link protocol message, is outside them: report it instead.
- Work on copies of the Human User's run files. Commit with the machine's git identity.

## Hardware Test Budget

Up to **90 minutes** of GPU time. Runs sequential; short prompts except the cached-conversation session.

## Completion Criteria

- One NVIDIA + one AMD card: setup installs it, the server starts, answers correctly (criterion above), survives a
  conversation restore, stops cleanly.
- Two AMD cards: unchanged and still working.
- CPU checks: `check_off_is_vanilla.py`, the mixed split's CPU tests, `test_setup_mixed_split.py`, vanilla's
  `tools/test_setup_*.py`.
- Docs updated as in task 5.

## Reporting

- The path taken and why; each design decision; every engine change with its place.
- The speed table (one AMD card: HIP-only against MixedGPU), and whether windows are pipelined.
- What does not work with one AMD card yet (for example parking with the same-card split), for the Limits section.
