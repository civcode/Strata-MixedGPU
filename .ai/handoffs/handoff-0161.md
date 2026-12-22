# Handoff 0161

## Tier
1

## Objective
1+2 with the drafter on the 4070 (the Human User, 2026-12-22: now, before handoff 0157 overnight): report 0160's
set with the two R9700s in reversed order, to tell whether the louder fan and the last stage's low clock follow the
card or its position; and one long-prompt quick bench of `c3df14-32` against `c3`. No engine change, no build.
**Runs before handoff 0157.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `.ai/ROADMAP_1PLUS1.md`, "The two R9700s swapped, with heat and fan": the plan and how to read it.
- Reports 0158 and 0160: `07:00.0` runs its fan about 8 points above `03:00.0` at equal power; in `c3df14` the most
  even power (split 30) was not the quietest. With the drafter on the 4070, the last stage's card (#2, `07:00.0` so
  far) runs at about 2,300-2,400 MHz while busy against #1's 3,000-3,130, at about 54% busy; it computes the head and
  checks the guesses.
- Reversed order: `"gpu": [1, 0]` with `"gpu_order": "as_given"` (the server passes the list on as
  `HIP_VISIBLE_DEVICES` in that order). Goal: `07:00.0` is R9700 #1 (layers from 14), `03:00.0` is #2 (the last
  stage, the head). Check it from the start log; if the HIP numbers map the other way, use the list that gives this
  goal and say which.
- Report 0155 (`c3d`, 15 front layers, 6,881 of 7,680 experts on the 4070): 64K / 128K prompts 9-10% slower than
  `c3`. `c3df14-32` (14 front layers, all 7,168 experts, 477 MiB free) has not had a long-prompt quick bench.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs,
  every card's temperature, fan and power at each start recorded. A traced run is never compared with an untraced one.
- The slice: `session-0156c` middle, `--start 45 --limit 34` (warm-up first). Engines: report 0155's builds.

## Tasks
1. **Configs** in `out/handoff-0161/configs/`: report 0160's `c3df14-32`, `-31`, `-30` in reversed order, named
   `c3df14-32r`, `c3df14-31r`, `c3df14-30r`; report 0160's `c3df14-32` (usual order) and report 0155's `c3` for the
   traces and the quick benches. From each start: which PCI address is R9700 #1 and #2, the layer plan, expert slots,
   VRAM free per card, the context (at least 245,760).
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back: `c3df14-32r`,
   `c3df14-31r`, `c3df14-30r`, `c3df14-32r`.
3. **Traces:** one short start each of `c3df14-32` and `c3df14-32r` with `STRATA_PIPELINE_DEBUG=1
   STRATA_PIPELINE_TRACE=<file>` and the first 10 requests of the slice (`--start 45 --limit 10`), as in report 0153's
   task 3: the median spacing of last-stage launches, each R9700's window time, the time from a verdict to the next
   last-stage launch, and each card's clock while busy.
4. **Quick benches:** `c3df14-32` and `c3`, one call each, `--bench "--long 64k,128k --think"` (default runs 3).
5. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
55 minutes of GPU runs: about 30 for the replays, 10 for the traces, 10 for the quick benches.

## Completion Criteria
- The four replays, the two traces and the two quick benches; or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- Per replay: wall time, warm-up tokens and seconds, requests, prompt mismatches, engine decode tok/s, drafts
  accepted, prompt tok/s and tokens read, phase table, GPU pauses; the two `c3df14-32r` runs and their difference; the
  others against their mean; beside each, report 0160's same split in the usual order (another session, for
  orientation).
- **Per replay and physical card (PCI address and its position):** busy %, power average and peak, junction average
  and peak, fan duty average and peak, the fan's histogram (5-point bands, share of the timed part), clock while busy
  (median, and the share of busy time below 2,600 MHz); #2 minus #1 power; energy per generated token. The values at
  each start. Next to each, report 0160's same split.
- **Card or position:** whether `07:00.0` stays louder in both orders at equal power, and whether the low clock stays
  with the last stage or with a card. The traces' medians for both orders.
- Quick benches: prompt tok/s per length and decode for `c3df14-32` and `c3`, drafts accepted, any request error.
- Non-finite events, window failures, penalty fallbacks.
