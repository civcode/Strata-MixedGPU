# Handoff 0100

## Tier

1. Overlapping decode windows with one NVIDIA and one AMD card need a new stage layout in the host (two stages on one
card, one of them very small), and whether vanilla's pipeline runs correctly and faster that way can only be judged on
the cards.

## Objective

With **one NVIDIA card and one AMD card**, MixedGPU decodes with **overlapping (pipelined) windows**: the NVIDIA card
computes window K+1 while the AMD card verifies window K. It must decode faster than the serial path built in 0099,
stay correct, keep conversation restores working, and leave two AMD cards unchanged. This is the release condition
(Human User, 2026-12-10).

GPU runs are allowed. First rule (`.ai/PROJECT.md`): `HSA_ENABLE_SDMA=0` in every GPU process.

## Context

- Read first: `.ai/design/overlap-1plus1.md` (how the front stage is wired, why one AMD card does not overlap, options).
- 0099 built path (b): `single_mixed_host` in `generate.cpp` wires the front stage into the only host stage
  (`attach_front`) and switches `--pipeline-windows` off for one host GPU. Serial windows, pipelined prompt reading. On
  one R9700: decode 116.1 tok/s (HIP-only 90.3), prompt 1304.7 (HIP-only 898.5).
- **The layout to build first (c2b in the design note):** with one AMD card and `--pipeline-windows`, the host runs a
  layer split on that card whose stage 0 is small (vanilla's minimum of two layers, `[front_lb, front_lb + 2)`) and
  whose stage 1 holds the rest, as a full `GpuStage` on the **same** device (not vanilla's restricted `split_same`).
  Then `n_stages == 2`, the front stage rides along with stage 0 as it does with two AMD cards, and vanilla's pipelined
  loop runs unchanged. Exceptions it needs, guarded and only when `front_lb > 0`: a later stage on device 0; the planner
  choosing this layout for one AMD card; whatever else the build shows. Open questions are listed in the design note
  (two expert caches on one card, VRAM readings, two streams on one card).
- **(c2a)** (a zero-layer stage 0) is the alternative if c2b's second stage on one card does not work.
- **Vanilla decodes requests with repetition penalties serially** (`pl_serial`, "a request with repetition penalties
  (penalty_last_n) decodes serially") on any card count. Measure it, do not change it (see Constraints).

## Tasks

1. Build c2b (or c2a if c2b fails), keeping 0099's serial path as the fallback when the pipeline is off or a request
   decodes serially.
2. Setup: for one AMD card, write what the pipelined layout needs (and `--pipeline-windows 2`), unless the person set
   their own values. Update `mixed_split/tests/test_setup_mixed_split.py`.
3. Check, one AMD card (the first R9700), the same setup-built binaries throughout:
   - correctness: greedy against HIP-only on the same card (`.ai/RC.md` near-tie rule), including a run with
     `STRATA_PIPELINE_FORCE_MISS` so wrong guesses and their undo are exercised;
   - a conversation restore (as in 0099);
   - the pipeline really overlaps: `STRATA_PIPELINE_TRACE=<file>` on one run, and the start line ("two verifiers per
     stage, 2 stages overlap across windows");
   - speed, alternating, three runs each, requests **without** penalties: HIP-only, MixedGPU serial (0099's path:
     `--pipeline-windows 0`), MixedGPU pipelined;
   - VRAM: the expert-cache slots of both stages and the front stage.
4. Two AMD cards: one start and one chat with the current config, unchanged.
5. **How often decode is serial in practice:** count the "decodes serially" line and its reason in the Human User's
   server logs (`~/workspace/Strata-heterogeneous/strata-*.log*`, read only), and report how many requests of the
   recorded pi session (`~/workspace/strata-local-archive/recordings/`) carry repetition penalties. Report only counts.
6. Docs: `docs/MIXED_SPLIT.md` (Limits, Tuning, run config reference), `.ai/DIVERGENCE.md`, `.ai/design/overlap-1plus1.md`
   (what was built and measured).

## Constraints

- The project rules apply (`.ai/PROJECT.md`): engine changes inside `#if defined(STRATA_MIXED_SPLIT)`;
  `check_off_is_vanilla.py` stays clean; setup only in the marked block and hooks.
- **Boundaries for your design decisions:** the stage layout, the planner's choice for one AMD card, and the exceptions
  that let a second full stage live on the first stage's device. **Outside them, report instead:** changes to vanilla's
  pipelined loop or its speculation logic (including making penalties work in it), new link messages, changes that
  tie the front stage to one NVIDIA card (`.ai/PROJECT.md`, target configurations).
- Work on copies of the Human User's run files. Commit with the machine's git identity.

## Hardware Test Budget

Up to **120 minutes** of GPU time. Runs sequential.

## Completion Criteria

- One NVIDIA + one AMD card: pipelined decode windows run (start line and trace), correct (near-tie, with forced
  misses), a conversation restore works, decode **faster than 0099's serial path** on requests without penalties.
- Two AMD cards: unchanged and working.
- CPU checks as in 0099; docs updated.

## Reporting

- The layout built and why; each design decision; every engine change with its place.
- The speed table (HIP-only, MixedGPU serial, MixedGPU pipelined; one R9700), with ranges.
- The serial-decode counts from task 5.
- Anything that needs a change outside the boundaries, with the reason.
