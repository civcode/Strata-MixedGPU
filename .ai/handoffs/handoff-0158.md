# Handoff 0158

## Tier
1

## Objective
1+2 layers moved from the second R9700 to the first, with heat and fan (the Human User, 2026-12-22: now, before
handoff 0157, which runs overnight): tok/s and how evenly the cards carry the load (power, junction temperature,
fan per physical card), with the drafter on the second R9700 (`c3`) and on the 4070 (`c3df`). One replay per config
of `session-0156c`'s middle slice. No engine change, no build. **Runs before handoff 0157.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `.ai/PROJECT.md`, "Balance and fan noise count too": a config with somewhat lower tok/s but a more even load and a
  quieter fan is an option to offer. The Human User's live records: `layer-split=34` decoded about 5% below `auto`,
  with the second R9700 quieter. Reports 0152-0154: the second R9700 limits `c3`'s decode (about 82% busy, 250 W).
- `"layer_split"` gives the first layer of the second R9700 (report 0153's `c3ds`: `"32"` = R9700 #1 15-31,
  #2 32-47). `auto` here is #1 15-30, #2 31-47.
- The slice: `session-0156c` middle, `--start 45 --limit 34` (`.ai/DATA.md`; about 150K context, 35% thinking /
  65% tool calls, 9.8 minutes while recording). `replay_session.py` warms it up first (request 44, untimed, one
  token; `warmup.json`). Contexts in this recording reach 238,591 tokens: every config must hold at least 245,760.
- `replay_session.py summary` gives prompt tok/s (every token read over all prompt time) and the tokens read.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): no run is added or dropped for a result, and no
  cool-downs (the Human User, 2026-12-22): the replays run back to back, with every card's temperature, fan and power
  at each start recorded; `c3` first and last shows how far the warming over the set moves it. A difference within
  about 3% of `c3` is reported as undecided.
- Engines: report 0155's builds (`aea8877ab`, with the long-prompt fix; `out/handoff-0155/{hip,cuda}/strata`).

## Tasks
1. **Configs** in `out/handoff-0158/configs/`, all with 0155's builds:

   | Name | From | `layer_split` | R9700 #1 / #2 |
   | --- | --- | --- | --- |
   | `c3` | 0155 `c3` | auto | 15-30 / 31-47 + head + drafter |
   | `c3-33` | 0155 `c3` | `"33"` | 15-32 / 33-47 + head + drafter |
   | `c3-34` | 0155 `c3` | `"34"` | 15-33 / 34-47 + head + drafter |
   | `c3df` | 0154 `c3df` | auto | 15-30 / 31-47 + head (drafter and all 7,680 experts on the 4070) |
   | `c3df-32` | 0154 `c3df` | `"32"` | 15-31 / 32-47 + head (as `c3df`) |

   Each must hold a context of at least 245,760; raise it where it is lower, with the setting the config uses. If
   `c3df` cannot start with that context and all 7,680 experts, `c3df` and `c3df-32` run with the 4070's cache on
   auto instead (report 0153's `c3d` layout), named `c3d` and `c3d-32`; say so. From each start: the layer plan per
   card, the drafter's card, expert slots per card against all experts of its layers, VRAM free per card after load,
   the context, the LOW warning if any, and which PCI address is R9700 #1 and which #2.
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, in this order: `c3`, `c3-33`, `c3-34`,
   `c3df`, `c3df-32`, `c3`, back to back (no cool-down).
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
75 minutes of GPU runs (six replays with their starts and warm-ups).

## Completion Criteria
- The six replays, or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- Per replay: wall time, the warm-up's prompt tokens and wall time, requests, prompt mismatches, engine decode tok/s,
  drafts accepted, prompt tok/s and tokens read, phase table. The two `c3` runs and their difference; every config in
  percent against their mean, decode and prompt.
- **One table across the six replays, per physical card (PCI address, and whether #1 or #2; the 4070 too):** busy %,
  power average and peak, junction temperature average and peak, memory temperature peak, fan duty % and RPM (average
  over the timed part, peak, and the time until it settles within 5 percentage points of its last two minutes),
  graphics clock while busy. The values at each replay's start. Whole-machine CPU and CPU package power.
- Which config gives the most even power between the two R9700s and the lowest peak fan of the loud card, and what
  it costs in tok/s against `c3`.
- Non-finite events, window failures, pauses, penalty fallbacks.
