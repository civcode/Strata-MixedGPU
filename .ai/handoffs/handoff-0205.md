# Handoff 0205: 1+2 with the layers divided in four ways (Q2_0)

**Agent tier: 2.** Written by Chat AI on 2027-01-02, on the Human User's word; he agreed to the plan and the rule before.

## Objective
The first R9700 does much more work than the second and is the loudest card. Find the division of layers that takes load and fan noise off it without costing speed, and show why it is so much busier.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Start:** the head of branch `chat/layer-sweep` (from `main`).
- **The four divisions:**

| | 4070 | First R9700 | Second R9700 |
|---|---:|---:|---:|
| `a` (today) | 14 | 18 | 16 |
| `b` | 15 | 17 | 16 |
| `c` | 15 | 16 | 17 |
| `d` | 15 | 15 | 18 |

- **Eight runs, the order fixed:** a b c d d c b a. Each is `session-0156b`, 54 requests, one agent, 256K context, as report 0203's replay.
- **Known:** first R9700 197 W and 81% busy, second 133 W and 52% (report 0203). With 14/16/18 the first was still busier (75 against 60%, report 0160).
- **A likely reason, to be measured:** the first R9700 gets a fresh step at once and waits *on the card* until the 4070 is done with it (`wait_handoff_kernel`); that counts as busy. In report 0152 a fresh step took it 8.76 ms and one that the 4070 already had 5.52 ms. The step trace, on in every run, separates waiting from computing.
- **Nothing is built.** AMD engine: `out/handoff-0204/hip/strata` (with the swap fix). NVIDIA engine, pack and options: as in `out/handoff-0203/configs/replay.json`.
- The 15th layer on the 4070 should fit: 1,517 MiB were free with 14. Not tried with this model.

## The rule, fixed before the runs
On the means of the two runs:
1. Out: thinking, tool calls or prompts more than 3% slower than `a`.
2. Of the rest: the lowest average fan of the louder R9700, second half of each run.
3. Fans within 2 points of the lowest: the smaller difference in power between the two R9700s.

`tables` applies it. Do not change it.

## Before the start
- The Mistral project and simd-bench use the same cards: start only when nothing runs there. If the Human User's server is running, wait for his word.
- No changes to fan curves, power limits or other system settings.

## Tasks
1. `python3 -m pytest mixed_split/tests` (188; without the module `regex` 186 and 2 skipped).
2. `python3 .ai/runs/0205-runner.py prepare`. Exit 3: stop and report. Put its output in the report, also the `check on` lines: they show the waiting in older traces, if those are still there.
3. **The runs,** detached in a transient user service with the user's `PATH`: `python3 .ai/runs/0205-runner.py series` (`touch out/handoff-0205/stop` ends it after the current run; never `systemctl stop`). It begins with an idle minute.
4. `python3 .ai/runs/0205-runner.py tables > out/handoff-0205/tables.md`, then the report.

- **Nothing is stopped, repeated, tuned or added because of a result,** also not if 15 layers leave little memory on the 4070, or if a run is slower or louder than expected. No cool-downs.
- **A fault of the script is yours to fix** (commit it, rename the failed run's folder to `...-try-1`, run the series again, say so).
- **A symptom in an after-run check, or an engine or server still running after a run,** ends the series: report, and kill nothing.

## Constraints
- Nothing in `~/data/models`, `~/models`, `~/workspace/Strata`, `~/workspace/Strata-data` and the folders of earlier handoffs is changed or deleted.
- The Human User's own `strata-*.json` files and engines in the checkout are left alone.
- **Never delete `out/handoff-0176/clone`, `out/handoff-0190/cuda`, `out/handoff-0191/hip`, `out/handoff-0196/hip`, `out/handoff-0198/clone`, `out/handoff-0199/pack`, `out/handoff-0202/pack`, `out/handoff-0203/pack` or `out/handoff-0204/hip`.**

## Hardware Test Budget
120 minutes, above the default of 30: eight runs of about 10 minutes.

## Completion Criteria
- All eight runs done and the tables made; or where it stopped and why.

## Reporting
- **First, in a few sentences:** which division the rule chose; what it changes against today for the first R9700 (W, fan, hottest spot) and for the second; speed for thinking, tool calls and prompts, each on its own; whether the 15th layer fits (free memory, `LOW` lines, experts lent for prompts).
- **Then why the first R9700 is busier:** computing and waiting per step, for each division; the clocks while busy.
- **The tables,** whole.
- How far the two runs of each division are apart. Driver pauses, lowest free RAM, swap, errors, after-run checks.
- Numbers only; no home paths, host or user names.
