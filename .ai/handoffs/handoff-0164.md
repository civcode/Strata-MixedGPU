# Handoff 0164

## Tier
1

## Objective
1+1 decode and fair single-card baselines (the Human User, 2026-12-23, after reports 0157 and 0162): 1+1 at 16 GB
(`g4`) decodes 6-7% behind the 4070 alone and accepts 71% of its drafts against the 4070's 81%. Test 1+1 with report
0163's draft settings, the guess gate's settings and the front priority, and measure with traces whether drafting for
a guessed window (B) delays the 4070's windows; give the 4070 alone and one R9700 alone their own draft-length check;
and break down each process's memory. On the development slice. No engine change, no build.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0162 (`session-0156a` late): decode / prompt tok/s `nv` 108.3 / 421, `r1` 88.9 / 1,280, `g4` 101.6 / 974;
  drafts accepted `nv` 81%, `g4` 71%, `r1` 76.5%. Report 0157: `g4` against `nv` -6.8% decode (median of nine slices).
- **1+1's pipeline:** the 4070 (front, layers 0-14, the drafter) and the R9700 (the rest). The next window (B) starts
  on a guess before window A's verdict; the drafter drafts on for B only when the guess's probability is at least
  theta (`STRATA_PIPELINE_THETA`, needs `STRATA_PIPELINE_DEBUG=1`; `g4` uses 0.4). `STRATA_MIXED_FRONT_PRIO=1` puts
  the 4070's window stream above the drafter's. Stream priority does not interrupt a running kernel: drafts and
  windows share the 4070's compute units. Open: does drafting for B delay the 4070's windows? The engine logs the
  chains "started fresh", "drafted on for B" and "stopped at A's drafts".
- **Vanilla's choice** for two CUDA cards (`--pipeline-windows`, `src/core/mtp.cpp`): the drafter's stream at the
  highest priority, because the next window waits for its drafts.
- **Draft settings:** `--spec N` (window size), `--mtp-max-t M` (MTP drafts per window, 0 = up to N),
  `--spec-min-p P` (a draft stops below that drafter probability). Report 0163 (`c3df14-32`): `--spec 5
  --mtp-max-t 2 --spec-min-p 0.5` best. `nv` and `g4` draft up to 4; `r1` (from `2x`) at most 2. Draft settings
  cannot change the tokens: no token check.
- The slice: **`session-0156a` late**, `--start 66 --limit 42` (the development slice, report 0157; warm-up first).
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs;
  within about 3% of the reference: undecided. A traced run is never compared with an untraced one.
- Configs and engines: report 0162's `nv`, `r1`, `g4` (`out/handoff-0162/configs/`), report 0155's builds.
- **The drafter on the last stage** (vanilla's place): `c3r`, 1+1 at 16 GB with the drafter on the R9700 (report
  0150's `out/handoff-0150/configs/c3r.json`). Reports 0150-0151: on `session-0151` it decoded about 9% behind the 4070
  alone against `g4`'s -4.5%, with up to 4 drafts; never run with report 0163's settings or on the new recordings.

## Tasks
1. **Configs** in `out/handoff-0164/configs/`. First give each reference's own `--spec`, `--mtp-max-t`,
   `--spec-min-p`, theta and front priority (from its args, environment and start log).

   | Name | From | Change |
   | --- | --- | --- |
   | `g4` | 0162 `g4` | - |
   | `g4-m2` | `g4` | `--spec 5 --mtp-max-t 2 --spec-min-p 0.5` |
   | `g4-m2-t02` | `g4-m2` | theta 0.2 |
   | `g4-m2-noB` | `g4-m2` | theta 1.1 (never drafts on for B) |
   | `g4-m2-noprio` | `g4-m2` | `STRATA_MIXED_FRONT_PRIO` unset (the drafter's and the windows' streams at the same priority) |
   | `c3r-m2` | 0150 `c3r` (16 GB, on 0155's builds) | `--spec 5 --mtp-max-t 2 --spec-min-p 0.5`; check from the start log that the drafter is on the R9700 and the R9700 is limited to 16 GB as in `g4` |
   | `nv` | 0162 `nv` | - |
   | `nv-m2`, `nv-m3` | `nv` | `--mtp-max-t 2`, `--mtp-max-t 3` |
   | `r1` | 0162 `r1` | - |
   | `r1-m3`, `r1-m4` | `r1` | `--mtp-max-t 3`, `--mtp-max-t 4` |

   If a variant equals its reference, run it anyway and say so. From each start: the drafter's card, expert slots per
   card, VRAM free per card, and **each engine process's memory** from `/proc/<pid>/smaps_rollup` after load (Rss,
   Pss, Pss_Anon, Pss_File, Pss_Shmem, Shared_Clean, Shared_Dirty, Private_Clean, Private_Dirty, Locked) with
   MemAvailable; for `g4`, which of the two processes holds the RAM copy of which experts, as far as the start log
   says.
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back, in this order: `g4`,
   `g4-m2`, `g4-m2-t02`, `g4-m2-noB`, `g4-m2-noprio`, `c3r-m2`, `g4`, `nv`, `nv-m2`, `nv-m3`, `r1`, `r1-m3`, `r1-m4`.
3. **Traces:** one short start each of `g4-m2` and `g4-m2-noB` with `STRATA_PIPELINE_TRACE=<file>` and the first 15
   requests of the slice (`--start 66 --limit 15`), as in report 0153's task 3: the 4070's window time (median, p90),
   the spacing of the R9700's launches, the time from a verdict to the next launch, and the 4070's busy share while
   drafting for B.
4. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
135 minutes of GPU runs: about 120 for the thirteen replays, 15 for the traces.

## Completion Criteria
- The thirteen replays and the two traces, or where the set stopped and why.

## Reporting
- Per start: the items of task 1, the memory breakdown as a table per config and process.
- Per replay: engine decode tok/s, thinking and tool-call tok/s apart, drafts accepted (all; and, for the `g4` runs,
  split into A's windows and the drafts for B that were thrown away, as far as the counters allow), mean accepted
  length, the gate's counts (started fresh, drafted on for B, stopped at A's drafts), prompt tok/s, wall time, GPU
  pauses; the 4070's and the R9700's busy %, power, fan average; energy per token; MemAvailable minimum.
- The two `g4` runs and their difference; every `g4` variant and `c3r-m2` against their mean (`c3r-m2` against
  `g4-m2` too: the drafter on the last stage against the drafter on the 4070); `nv-m2`, `nv-m3` against `nv`;
  `r1-m3`, `r1-m4` against `r1`; then the best of each against each other (the 1+1 decode gap with every setup at its
  best draft setting).
- **Traces:** whether drafting for B lengthens the 4070's windows (`g4-m2` against `g4-m2-noB`), and by how much.
- Non-finite events, window failures, penalty fallbacks.
