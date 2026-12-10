# One NVIDIA + one AMD card, with overlapping windows

**Status after report 0101 (2026-12-10):** c2b is built and correct, but on one AMD card it splits the bottleneck card
and keeps the MTP drafter on it, the case vanilla's own default avoids ("with two stages it loses: the drafter's chain
shares the last card with its window"). Overlap that pays needs **c3 plus option A** (drafter on the NVIDIA card,
`.ai/design/drafter-placement.md`). Backlog after the first release (`.ai/STATUS.md`).

**Outcome (report 0100):** Implemented **c2b**. When one AMD GPU is visible and setup enables `--pipeline-windows 2`,
HIP stage 0 runs the first two layers after the seam. A full HIP stage 1 on the same GPU holds the rest. The last cache
sizes from the same GPU's free VRAM after allocating the first cache and reserving pending buffers for both stages.
The existing split pipeline and the front link were reused unchanged. `--pipeline-windows 0` selects path (b).

On an RTX 4070 Ti SUPER + one R9700 with IQ3_XXS, the stage allocations were 7,680 CUDA and 1,024 + 13,584 HIP expert
slots. The trace showed overlapping windows and successful undo with forced misses. Decode on the short no-penalty
suite was 146.3 tok/s vs 138.4 in serial mode. Python and counting improved; prose and prompt prefill did not. The
recorded pi requests had no explicit penalties, but vanilla still uses its usual per-request serial fallback if the
request's effective settings include them. See [report 0100](../reports/report-0100.md) for measurements and limits.

**Follow-up (report 0101):** The small stage's 1,024-slot cache restricted the entire two-stage prompt read to
1,024-token chunks. The opt-in `STRATA_MIXED_SHARED_PREFILL=1` keeps those experts resident and lends separate
buffer slices to the two prompt paths from the larger cache. No extra permanent buffers or new scheduling.
On the tested pair this raised the chunk ceiling to 8,192 and recovered short and long prompt throughput, but
suite decode was 126.6 vs 138.5 tok/s in serial mode. Stays opt-in; the 0100 layout and defaults remain the
baseline for further decode work. See [report 0101](../reports/report-0101.md).

## Design before 0100

**Update after report 0099 (2026-12-10):** path (b) is built (`single_mixed_host`, commit `3cfcca56e`): one NVIDIA +
one AMD card works, serial decode windows, pipelined prompt reading. Three short runs on one R9700: MixedGPU 116.1
against HIP-only 90.3 tok/s decode (+29%), 1304.7 against 898.5 tok/s prompt (+45%). **Vanilla decodes every request
with repetition penalties serially** (`pl_serial`: "repetition penalties (penalty_last_n)"), also with two AMD cards and
`--pipeline-windows 2`; an agent client that sends `presence_penalty` (pi, report 0094) never gets pipelined decode
windows on any card count. Overlapping decode for 1+1 (c2b below) therefore helps only requests without penalties,
unless penalties are made to work in vanilla's pipelined loop, which is a change to vanilla's speculation code.

Chat AI, 2026-12-10, from reading `src/program/generate.cpp` at `70cff17f` (nothing built or run). Input for the handoff
after 0099. Requirement (Human User, 2026-12-10): MixedGPU must run with **one CUDA and one HIP card, with overlapping
windows**, and decode faster than HIP-only on the same AMD card alone.

## How the front stage is attached today

Everything happens on the host's first-stage verifier `ver`, **inside `if (n_stages > 1)`** (the layer split's setup):

- `stage_ver(0).set_stage(front_lb, split_at[0], mixed_hand_d, hand[0])`: stage 0 starts at `front_lb` and reads the
  front stage's hand-off instead of embedding the tokens;
- `ver.set_handoff_flags(mixed_flag_h, mixed_flag_d, ...)`: its window waits (bounded) on the front stage's ready word;
- `ver.set_front(fc)`: run, commit, `pl_launch(0, ...)`, `pl_commit(0, ...)` go to the front stage first;
- with `--pipeline-windows`, the same for the odd windows' `ver_b` (`mixed_hand_b_d`, `pl_run(1, ...)`).

With one AMD card `n_stages == 1` (`--layer-split auto` clears itself: "one GPU visible, so no split"), so none of the
three is called and the front stage is never wired. Much else is already general for "the host's first stage" (session
sizing `session_bytes(..., front_lb, hi0)`, trimmed weights, PLE, `pf_parts`, `Prefill::set_remote_in`, snapshots and
parking through `MixedSplitHost`).

**Path (b), the serial single-stage host,** is therefore mainly: make the three calls for `n_stages == 1` too
(`set_stage(front_lb, -1, mixed_hand_d, nullptr)`, the flags, `set_front`), and drop the engine's "the host needs an
explicit --layer-split" refusal for that case. Serial windows only.

## Why one AMD card does not overlap

Vanilla's pipelined decode (`pipe`) needs `n_stages >= 2` and real stage objects:
`pipe = o.pipeline_windows > 0 && n_stages >= 2 && !split_same && stages.size() == n_stages - 1`. The loop keeps two
windows in flight (A and B). Every stage but the last is a **front stage** (`pl_nf = n_stages - 1`): a window advances
through the front stages one at a time (`w.fr`), each front stage takes a GDN snapshot before a launch (`snap_take`) so
a wrong guess can be undone, and only the **last** stage waits for the previous window's verdict. Verifiers are reached
as `VF(st, w) = stage_ver_p(st, parity)`, i.e. `ver` / `ver_b` for stage 0 and `stages[st-1]->ver` / `->ver_b` after.

In the mixed split the front stage is **not** a pipeline stage of its own: it rides along with stage 0 (its `pl_launch`
is stage 0's `set_front` call). With two AMD cards that overlaps [front + HIP0] of window K+1 with HIP1 of window K.
With one AMD card there is no later stage to overlap with.

What we want instead: **the NVIDIA card computes window K+1 (on the guess) while the AMD card verifies window K.** The
front stage already has everything for that on its side: two verifiers per parity, a GDN snapshot before each launch,
`PlUndo` (restore and replay the commit with the real count). What is missing is the host's loop treating the front
stage as a front stage.

## Options for the overlap

**(c1) Same-card split, pipelined.** `--layer-split K --split-device 0` gives two stages on the AMD card (`split_same`).
Not enough to switch `pipe` on: in that mode stage 2 is a bare `ver_same` with no odd-window verifier, there is no
`GpuStage`, and both stages share one session, while the pipeline's snapshot / undo and vanilla's parking assume one
session per stage ("conversation parking does not support a layer split on one GPU"). Needs per-parity verifiers and a
per-stage session story for `split_same`: changes inside vanilla's pipeline logic. **Not recommended.**

**(c2) A zero-layer local stage 0, the front stage's stand-in (recommended to try first).** Let the host run a
layer split whose stage 0 owns **no layers** (`[front_lb, front_lb)`): its verifier only takes the front stage's
hand-off and passes it on, and all of the host's layers are in stage 1, a `GpuStage` on the **same** AMD card. Then
`n_stages == 2`, `pl_nf == 1`, and vanilla's pipelined loop runs unchanged: stage 0's `pl_launch` is the front stage's
window (through `set_front`), its GDN snapshot is empty, and stage 1 is the last stage that waits for the verdict. The
overlap is exactly the wanted one: front stage (NVIDIA) on K+1 while stage 1 (AMD) on K. What has to be allowed,
under `STRATA_MIXED_SPLIT` and only when `front_lb > 0`:
- a stage at `split_devs` 0 (vanilla demands `split_devs[i] > 0`), as a full `GpuStage`, not `split_same`;
- `split_at[0] == front_lb` (vanilla demands `split_at[0] >= 2`; mixed demands `> front_lb`);
- a `Verifier` / `Prefill` with an empty layer range that copies its hand-off in to its hand-off out (or stage 1
  reading the front stage's hand-off directly, with stage 0's run reduced to the front call and the ready word);
- the planner (`--layer-split auto`) choosing this layout when there is one AMD card.
Open questions for the build: does anything in stage 0 assume layers (embedding, PLE, the drafter's source rows, the
expert cache's sizing with zero layers, graph capture of an empty window); the VRAM of a second `GpuStage` on the same
card (its own expert cache next to stage 0's empty one); the hand-off copy's cost (a few rows of `n_embd`).

**Two ways to build (c2)**, checked further in the code (still not built):

- **(c2a) zero layers in stage 0.** `Verifier::init` refuses an empty range (`verify.cpp`: `if (lb_ < 0 || lb_ >= le_ ||
  ...)` is an error), so it needs a guarded exception there. Past that, a window of a later stage reads its hand-off
  into `R_`, `bo_`, `inj2_`, runs its layers and writes the same buffers to its hand-off out (near "in a later stage of
  a layer split, the previous stage's residual"), so with no layers it is a pass-through. `Prefill` has no such range
  check but has not been read for zero layers; the local stage 0's weights, session and expert cache would be sized for
  zero layers (untested).
- **(c2b) a small stage 0 (recommended first).** Stage 0 keeps vanilla's minimum of two AMD layers
  (`[front_lb, front_lb + 2)`), stage 1 the rest, as a full `GpuStage` **on the same card**. No zero-layer case: the
  only exception is a later stage on device 0 beside stage 0 when `front_lb > 0` (vanilla requires `split_devs[i] > 0`,
  and its own same-card mode `split_same` is the restricted one above). Overlap: the NVIDIA card's 15 layers of window
  K+1 run beside stage 1's window K; stage 0's two layers of K+1 share the AMD card with stage 1. Open: two expert caches
  on one card (both take a share of its VRAM: the planner must split it), the free-VRAM readings of two stages on one
  device (loaded one after the other), and two streams of one card in the pipeline (`pl_stream`).

**(c3) The front stage as a pipeline stage in the loop.** Teach the pipelined loop that `pl_nf` counts the remote front
stage (`VF(0, w)` = a front-only call, `snap_take` = the front stage's own snapshot). Cleanest in concept, but a
change to vanilla's scheduling code, which `.ai/PROJECT.md` rules out without the Human User's agreement. Fallback if
(c2) fails.

## More than one NVIDIA card

The design target is one or more cards on each side (`.ai/PROJECT.md`). Today the front stage refuses a layer split of
its own ("--front-stage K ... takes no --layer-split, --batch or --mtp"), so the NVIDIA side is one card. The
extension follows the same principle as everything else: the CUDA process runs vanilla's layer split over its NVIDIA
cards, and its **last** stage writes the hand-off to the HIP process (where today its only stage does). With
`--pipeline-windows`, the CUDA process's stages would pipeline among themselves as vanilla's do, and its last stage is
the one the HIP side's loop treats as the front stage (c2's stand-in or c3).

Whatever is built for one AMD card must not tie the front stage to one card: the hand-off, the ready word, the session
operations and `PlUndo` belong to "the front stage's process", not to "the NVIDIA card". Testable here only with
vanilla's same-card split on the one NVIDIA card; that exercises the code path (stages, hand-offs, snapshots across two
stages in the CUDA process) though not two real cards.

## Measuring success

Same AMD card, same model and options, short replays or live sessions as the Human User chooses: MixedGPU 1+1 with
overlap must decode faster than HIP-only on that card, and should be compared with MixedGPU 1+1 serial (path b) to show
what the overlap gives. The pipeline's trace (`STRATA_PIPELINE_TRACE=<file>`; report 0095 analysed one with a script kept in the local archive) shows whether windows
really overlap.
