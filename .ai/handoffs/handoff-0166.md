# Handoff 0166

## Tier
1

## Objective
Build and measure the fix for the drafter on the 4070 (report 0165), see whether 1+1's pipeline gains anything, and
give 1+1 at 16 GB its like-for-like baseline: one R9700 alone limited to 16 GB (the Human User, 2026-12-23).

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- **The fix:** `feat/pipelined-1plus1` at `49c8d50c2`. After a checkpoint restore (every agent turn) the front stage's
  drafter had its cell floor raised to the restored position and saw only the turn's new text. Now `Restore` keeps its
  cells, as vanilla does; `Unpark` still starts fresh (`.ai/DIVERGENCE.md`, the 1+1 front drafter entry). CPU tests and
  `check_off_is_vanilla.py` passed on a machine without GPUs; the engines were not compiled. Drafts are verified: no
  token check.
- Report 0165 (MTP the only draft source, serial loop, old engine): three drafts `nv-a3` 81.7% accepted, `g4-a3` 76.7%;
  `g4-a3` 100.3 tok/s against `nv-a3` 107.9.
- Report 0164 (normal operation, old engine): `g4` 98.7 / 100.3 tok/s (71% of MTP drafts accepted), `nv` 108.8 (82%).
  The serial `g4-a3` was as fast as the pipelined `g4`, in another session.
- `c3df14-32` (1+2) has its drafter on the 4070 too, with one MTP draft per window.
- 16 GB baseline: report 0162 compared `g4` (R9700 limited to 16 GB) with an R9700 using 32 GB. Reports 0118 / 0119 have
  the 16 GB pair as a quick bench on older engines (1+1 with 15 front layers +10 / -6 / +13 / +13 / +11% at 4K to 128K).
  Report 0164: a single R9700 (32 GB) is best at windows of 4 tokens (`r1-m4`).
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs;
  within about 3%: undecided.
- The slice: `session-0156a` late, `--start 66 --limit 42` (warm-up first).

## Tasks
1. **Build** both engines from `feat/pipelined-1plus1` at `49c8d50c2` into `out/handoff-0166/{hip,cuda}/`, with report
   0155's script and flags; the CPU tests on each backend and `check_off_is_vanilla.py`. Fixes on
   `feat/pipelined-1plus1`, each with its reason.
2. **Configs** in `out/handoff-0166/configs/`. **Old** = report 0155's builds, **new** = this build (host and front
   from the same build):

   | Name | From | Engine | Change |
   | --- | --- | --- | --- |
   | `nv` | 0164 `nv` | new | - |
   | `g4-old` | 0164 `g4-1` | old | - |
   | `g4-new` | 0164 `g4-1` | new | - |
   | `g4-new-serial` | 0164 `g4-1` | new | `--pipeline-windows 0`; lookup and everything else as in `g4` |
   | `g4-a3-new` | 0165 `g4-a3` | new | - (MTP only, serial, three drafts) |
   | `c3df-old` | 0162 `c3df14-32` | old | - |
   | `c3df-new` | 0162 `c3df14-32` | new | - |
   | `r1-16` | 0164 `r1-m4` | new | the R9700's `--vram-reserve-mib` set to `g4`'s host reserve (16550), nothing else |

   From each start: expert slots of all experts there, VRAM free after load, the drafter's card, resident K/V cells,
   prompt chunk, context (at least 245,760), any LOW warning. `g4` and `r1-16` must leave about the same amount of the
   R9700 unused. Whether the front stage logs that the drafter's K/V is not kept: expected on the old engine; the new
   one says it only after an unpark, so not in these replays. If `r1-16` cannot start with that context, leave it out
   and say what it needs.
3. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back, in this order: `nv`, `g4-old`,
   `g4-new`, `g4-new-serial`, `g4-a3-new`, `c3df-old`, `c3df-new`, `r1-16`, `nv`. `STRATA_SPEC_DEPTH=1` and
   `STRATA_SPEC_TRACE` only in `g4-a3-new`, as report 0165 had them.
4. **Quick benches:** `g4-new`, then `r1-16`, one call each, `--bench "--long 64k,128k --think"` (default runs 3).
5. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
110 minutes of GPU runs (the build not counted): about 85 for the nine replays, the rest for the quick benches.

## Completion Criteria
- The build with its tests, the nine replays and the two quick benches; or where it stopped and why.

## Reporting
- Build, tests, `check_off_is_vanilla.py`; every fix with its reason. Per start: the items of task 2.
- Per replay: engine decode tok/s, thinking and tool-call tok/s, MTP and lookup drafts accepted apart, tokens per window,
  ms per window, prompt tok/s (and median), wall time, GPU pauses; RAM (MemAvailable minimum), CPU % and package W, busy
  %, power and fan average per card, energy per token. For the pipelined runs the gate counts (B launched, held, thrown
  away).
- **Is the cause proven?** `g4-a3-new`'s acceptance, overall and per draft position, against report 0165's `g4-a3` and
  `nv-a3`, with the same table by tokens since the restore.
- **What the fix gives in normal operation:** `g4-new` against `g4-old`, `c3df-new` against `c3df-old`, decode and
  acceptance; `g4-new` against the mean of the two `nv` runs (the 1+1 gap now).
- **Does the pipeline pay in 1+1?** `g4-new` against `g4-new-serial`.
- **16 GB like for like:** `g4-new` against `r1-16` in the replay (decode, prompt, seconds spent reading) and in the
  quick benches (each length, median and range, whether the ranges overlap), beside report 0119's pair.
- The two `nv` runs and their difference.
- Non-finite events, window failures, link errors, penalty fallbacks.
