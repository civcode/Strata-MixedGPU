# Handoff 0160

## Tier
1

## Objective
1+2 with the drafter on the 4070 (the Human User, 2026-12-22: now, before handoff 0157 overnight): even out the two
R9700s in `c3df14-32` by moving one or two layers from R9700 #1 to #2, measuring tok/s and the load per card. One
replay each of `session-0156c` middle. No engine change, no build. **Runs before handoff 0157.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0159: `c3df14-32` (4070 0-13 with all 7,168 experts and the drafter, R9700 #1 14-31, #2 32-47 + head) left
  477 MiB free on the 4070 (no LOW), had 2 GPU pauses, read prompts +7.4% faster than `c3df-32` at the same decode,
  fans at 51% or below. But with the drafter off R9700 #2, #1 carries most of the work: 78.6% busy, 197 W average,
  against #2's 53.8%, 134 W.
- Report 0158 for the opposite case: with the drafter on #2, moving layers to #1 (`c3-34`) evened the power at no
  measurable cost.
- `"layer_split"` gives the first layer of R9700 #2.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs,
  every card's temperature, fan and power at each start recorded. Within about 3% of `c3df14-32`: undecided.
- The slice: `session-0156c` middle, `--start 45 --limit 34` (warm-up first), as in reports 0158 and 0159.
- Engines: report 0155's builds (`aea8877ab`).

## Tasks
1. **Configs** in `out/handoff-0160/configs/`, from report 0159's `c3df14-32`:

   | Name | `layer_split` | R9700 #1 / #2 |
   | --- | --- | --- |
   | `c3df14-32` | `"32"` | 14-31 / 32-47 + head |
   | `c3df14-31` | `"31"` | 14-30 / 31-47 + head |
   | `c3df14-30` | `"30"` | 14-29 / 30-47 + head |

   From each start: the layer plan per card, expert slots per card against all experts of its layers, VRAM free per
   card after load, the context (at least 245,760), the LOW warning if any.
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back: `c3df14-32`, `c3df14-31`,
   `c3df14-30`, `c3df14-32`.
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
35 minutes of GPU runs.

## Completion Criteria
- The four replays, or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- Per replay: wall time, warm-up tokens and seconds, requests, prompt mismatches, engine decode tok/s, drafts
  accepted, prompt tok/s and tokens read, phase table, GPU pauses (count, longest, total). The two `c3df14-32` runs
  and their difference; the others in percent against their mean.
- Per replay and physical card (as in reports 0158 and 0159): busy %, power average and peak, junction average and
  peak, fan duty average and peak, clock while busy; #2 minus #1 power; the values at each start. Whole-machine CPU
  and CPU package power.
- Energy per generated token: the three cards' average power plus the CPU package's, over the replay's wall time,
  over its generated tokens (an estimate from averages).
- Which split gives the most even R9700s, and what it costs or gains.
- Non-finite events, window failures, penalty fallbacks.
