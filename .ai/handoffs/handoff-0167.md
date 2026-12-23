# Handoff 0167

## Tier
1

## Objective
A short diagnosis (the Human User, 2026-12-23): why serial 1+1 at 16 GB needs 1.0 ms more per window for drafting and
0.9 ms more waiting for expert swaps than the 4070 alone. Those two are about the size of 1+1's decode gap (report
0166). Traces with the engine's own timers; no engine change, no build.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0166, ms per serial window: `nv` 27.2 (verify 24.1, draft 2.7, adapt wait 0.4), `g4-new-serial` 28.4 (23.3, 3.7,
  1.2). With the old engine (no context after a restore) the 1+1 drafter needed 3.0.
- **Chat AI's code reading** (`49c8d50c2`): the front stage runs the same captured draft graphs as a single card; its
  window kernel (`window_ids_floor`) does the same work as `window_ids`. What differs: (1) per window the host copies the
  rows off the R9700 (synchronous), sends one link call, and the front process wakes from a blocking `poll()`; (2) the
  4070 is about 26% busy, against 93% alone, so its clocks may be lower; (3) the draft graphs start on an idle card.
- **Timers in the engine** (environment, both processes inherit it):
  - `STRATA_DRAFT_TIMING=1`: per draft round, the round graph's and the steps' GPU time, the gaps between graphs, the
    host's staging, launch calls and waits (`strata mtp draft timing`, every 300 rounds, cumulative).
  - `STRATA_MTP_PROFILE=1`: GPU time per section of the draft layer (attention, MLP, head).
  - `STRATA_SPLIT_TIMING=1`: the host's time per link operation and the front stage's own time in the `MtpDraft` call.
  - `STRATA_DECODE_TIMING=1`: the window's parts and swaps per window (on in these configs).
- `--adapt-async 1` (opt-in, vanilla) moves the expert swaps to a helper thread between windows; check that it is accepted
  with a layer split, else leave that run out and say so.
- Configs and engines: report 0166's `nv-1`, `g4-new-serial` (`out/handoff-0166/configs/`) and report 0155's builds for the
  old-engine run.
- The slice: `session-0156a` late, its first 15 requests (`--start 66 --limit 15`, warm-up first). A traced run is
  compared with traced runs only.

## Tasks
1. **Without the GPUs,** from report 0166's probe files: the 4070's graphics and memory clock while busy (median, and the
   10th percentile) and its clock-event reasons over the timed part, for `nv-1`, `g4-new-serial` and `g4-new`.
2. **Four traced starts** (configs in `out/handoff-0167/configs/`), back to back, `bench_set.py --tool replay --sysprobe
   --no-thp`, each with all four timers on:

   | Name | From | Change |
   | --- | --- | --- |
   | `nv-t` | 0166 `nv-1` | timers |
   | `g4s-t` | 0166 `g4-new-serial` | timers |
   | `g4s-old-t` | 0166 `g4-new-serial` | timers; report 0155's builds (host and front) |
   | `g4s-async-t` | 0166 `g4-new-serial` | timers; `--adapt-async 1` |

3. **The drafting time split up**, per window, `nv-t` beside `g4s-t` and `g4s-old-t`: GPU time of the round graph and per
   step, GPU time per section, gaps between graphs, host waits; the front's `MtpDraft` time; the host's `MtpDraft` time;
   the row copy off the R9700 (as what is left if no timer covers it); steps per round and rows per round, so the
   configs are compared at the same amount of work.
4. **The swap wait split up:** each config's adaptive settings (`--adapt-every`, `--adapt-swaps`, the start log's lines on
   overlap, lag and async), swaps per window, the wait per window and per swap, and which card's experts are swapped.

## Hardware Test Budget
25 minutes of GPU runs.

## Completion Criteria
- The clock table, the four traced starts and the two breakdowns; or where it stopped and why.

## Reporting
- The clock table (task 1).
- **Where the extra drafting milliseconds are,** as one table that adds up: 4070 GPU time, gaps between graphs, the front
  process's own time, the link, the row copy. If the GPU time per step is higher: whether the clock explains it (the
  ratio of the clocks against the ratio of the times).
- **Where the extra swap wait is,** and whether `--adapt-async 1` removes it: adapt wait, verify and ms per window against
  `g4s-t` (15 requests: an indication, not a benchmark).
- What change each finding suggests, engine or setting. No engine change in this handoff.
- Non-finite events, window failures, link errors, pauses.
