# Handoff 0159

## Tier
1

## Objective
1+2 with the drafter on the 4070 (the Human User, 2026-12-22: now, before handoff 0157 overnight): free VRAM on the
4070, whose 159 MiB left brought the LOW warning and GPU pauses in report 0158, in two ways: a smaller drafter window,
and one layer fewer on the 4070 with all its experts. One replay each of `session-0156c` middle against `c3df-32`.
No engine change, no build. **Runs before handoff 0157.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0158: `c3df-32` (drafter and all 7,680 experts on the 4070, R9700 #1 15-31, #2 32-47) gave the quietest
  fans (every card 48.6% or below) at -1.9% decode and -4.4% prompt against `c3`; the 4070 had 159 MiB free, the LOW
  warning ("add `--vram-reserve-mib 909`") and one GPU pause (`c3df`: 11, the longest 6.6 s).
- **The drafter window** (`--mtp-window`, default 32,768): the draft layer attends to its last N cells, and its K/V is
  a ring of that window over a pinned host copy; if the host copy cannot be pinned the whole K/V stays in VRAM
  ("no pinned RAM left for the draft layer's K/V copy"). The engine passes `--mtp-window` on to the 4070 process with
  its other arguments. The Human User's own sessions use 16K.
- **14 front layers:** `--front-layers 14` with a fixed `--front-arg --expert-cache --front-arg 7168` (all experts of
  14 layers); report 0154's `c3d14` used the auto cache and held only 6,905 of 7,168. Estimated 0.5-0.8 GB free.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs,
  every card's temperature, fan and power at each start recorded. Within about 3% of `c3df-32`: undecided.
- The slice: `session-0156c` middle, `--start 45 --limit 34` (warm-up first), as in report 0158.
- Engines: report 0155's builds (`aea8877ab`).

## Tasks
1. **Configs** in `out/handoff-0159/configs/`, from report 0158's `c3df-32`:

   | Name | Change |
   | --- | --- |
   | `c3df-32` | - |
   | `c3df-32-w16` | drafter window 16,384 (`--mtp-window 16384`). If `c3df-32` already runs a window of 16,384 or less, this run uses 8,192 instead; say so |
   | `c3df14-32` | `--front-layers 14`, `--front-arg --expert-cache --front-arg 7168`, `"layer_split": "32"` (R9700 #1 14-31, #2 32-47). If it cannot start with 7,168, it runs with the 4070's cache on auto; say how many it holds |

   Every config keeps a context of at least 245,760. From each start: the layer plan per card, expert slots per card
   against all experts of its layers, VRAM free per card after load, the LOW warning if any, the drafter's window and
   where its K/V lives (ring over a host copy, or whole in VRAM) with its MiB, the drafter's total VRAM.
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back: `c3df-32`, `c3df-32-w16`,
   `c3df14-32`, `c3df-32`.
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
35 minutes of GPU runs.

## Completion Criteria
- The four replays, or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- Per replay: wall time, warm-up tokens and seconds, requests, prompt mismatches, engine decode tok/s, drafts
  accepted, prompt tok/s and tokens read, phase table, **GPU pauses (count, longest, total)**. The two `c3df-32` runs
  and their difference; the others in percent against their mean. Report 0158's `c3` mean (147.11 decode, 1,864.6
  prompt) beside them for orientation (another session).
- Per replay and physical card (as in report 0158): busy %, power average and peak, junction average and peak, fan
  duty average and peak, clock while busy; the values at each start.
- Whether either change removes the LOW warning and the pauses, and what each costs or gains.
- Non-finite events, window failures, penalty fallbacks.
