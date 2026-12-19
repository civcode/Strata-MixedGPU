# Handoff 0130

## Tier
2

## Objective
Investigate what ended agent sessions in report 0129 and in the Human User's daily use (the Human User, 2026-12-19):

1. Why 1+2 with the shared arena still has driver pauses of 17-34 s after report 0127's arena fix (1+1 stayed at
   4 s or less), and whether experts read from the file (`--mmap-experts`, as in the Human User's maxperf, which
   paused at most about 6 s and never failed) avoid them.
2. Whether a longer window limit lets such sessions survive a pause: today a window whose GPU has not finished 20 s
   after its last layer is declared dead (`verify: the window never finished`) and the engine refuses every further
   window until it restarts.
3. Whether vanilla changed the conversation-cache restore path after 0.2.15: the Human User's one non-finite event
   came right after `conversation cache: restored 106783 tokens (checkpoint)`.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0129: `1+2-stage0-2` ended after 11.3 min (`the window never finished`, the engine's longest logged pause
  17,639 ms); its retry after 9.0 min (a 34,167 ms pause, then the same error). `src/core/verify.cpp`: the host waits
  20 s (`Verifier::done`, `Verifier::run` and the adaptive gate), then releases the window's GPU waits.
- New (Chat AI, commit `fb45a859a`, **not built or run**): inside `STRATA_MIXED_SPLIT`, `STRATA_WINDOW_WAIT_MS`
  sets that limit (`g_window_limit_ms`, at least 1000 ms; unset: 20 s). Both engines of a mixed run read it (the front
  stage inherits the environment). `.ai/DIVERGENCE.md`.
- The Human User's daily log (`strata-iq3_xxs-mixed-maxperf.log`, line 25036): one `non-finite logits (#879)` event at
  position 107,233, right after restoring a parked 106,783-token conversation; the server re-read the prompt from token
  0 and the request then succeeded. It is the only such event in his daily logs.
- Report 0127's build is the baseline; `pause_probe.py` records the KFD pause counters per process (`--probe`).

## Tasks
1. **No GPU.** From report 0129's two failed runs (`out/handoff-0129/runs/results/1+2-stage0-2*`,
   `out/handoff-0129/retry/`): a timeline of the last two minutes before each error (requests, pause lines, the error).
2. **No GPU.** In report 0125's v0.2.34 clone: the commits since `c77572806` that touch the conversation cache's park
   and restore, non-finite logits (#879, #3465) or the #267 window limit (`git log` on the files involved, and the
   issue numbers in their messages), with one line each on what changed.
3. Build this commit in a fresh clone `out/handoff-0130/mixed` the way report 0127 built its engines.
4. Four 15-minute pi sessions, alternating, with the pause probe: 0129's `1+2-stage0.json` with the new engines (copy
   it, change only `exe` and `--front-exe`) and `STRATA_WINDOW_WAIT_MS=120000` in `env`, as `arena-1 mmap-1 arena-2
   mmap-2`; the `mmap` runs add `--mmap-experts`. Run them as report 0129 ran its sessions (separate user service,
   `--no-thp`, the memory watchdog); `bench_set.py --probe` adds the probe. A session that ends early is a result, not
   a reason to retry.
5. `pause_probe.py report` over the four probe files; `phase_probe.py report` over the four sessions.

## Hardware Test Budget
75 minutes.

## Completion Criteria
- Tasks 1 and 2 written up; the build; four results folders with probe files, or the reason one is missing.

## Reporting
- The two timelines of task 1.
- Task 2's list, and whether v0.2.34 changed anything that could explain a non-finite event after a restore.
- Per session: minutes run and how it ended; the engine's pause lines (count, longest, total); KFD paused time per
  process and the largest jump (probe); whether a window waited longer than 20 s and finished (the engine logs the
  wait when it is long; say if it does not); thinking and tool-call tok/s.
- arena against mmap in plain words: pauses and speed.
- Each engine's arena registration lines in the `arena` runs (host and front stage): ranges per device.
