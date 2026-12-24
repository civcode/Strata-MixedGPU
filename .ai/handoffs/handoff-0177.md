# Handoff 0177

## Tier
1

## Objective
Does keeping the whole context's K/V in VRAM make 1+1 faster, at 32 GB and at 16 GB? (The Human User, 2026-12-24.)

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Report 0176:** on 1+2 `--kv-resident 32768` (the K/V in RAM, 32K cells a layer in VRAM) costs 0.2 to 0.35 s a prompt; without it prompts are 36% faster. 1+1 still runs with it,
  because VRAM is short.
- **What the K/V costs in VRAM:** about 700 MiB on the 4070. With 15 layers it has 679 MiB free, with 14 it had 1,443 and decoded the same (report 0174: -0.5%, undecided). On the R9700 it
  takes expert slots, by my estimate about 900: 6% of them at 32 GB, 14% at 16 GB. At 32 GB, 1,009 slots fewer cost no speed in report 0175.
- **Three variants,** each at 32 and at 16 GB:

  | | 4070 | R9700 |
  |---|---|---|
  | `a`, as now | 15 layers, K/V streamed | K/V streamed |
  | `h` | 15 layers, K/V streamed | whole K/V in VRAM |
  | `b` | 14 layers, whole K/V in VRAM | whole K/V in VRAM |

- `h` gives the two processes different values, which has not run before. Each keeps its own layers' K/V, and the code has no check between them.
- **Fixed plan:** one run each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **No build:** the engines of `out/handoff-0176/clone` (the engine has not changed since). `.ai/runs/0177-configs.py`: check what it prints against the table.
2. **Six replays** of the agent-session slice in the order of `plan.txt` (`32a 32h 32b 16a 16h 16b`), detached: `HANDOFF=handoff-0177 .ai/runs/0175-runner.py replay NAME`. A config that does not start: save
   the logs, note it, go on with the next one.
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
60 minutes of GPU runs; about 48 expected.

## Completion Criteria
- The six replays; or where the set stopped and why.

## Reporting
- **First, per card size: which variant is the best, and by how much against `a`,** in prompt tok/s, decode tok/s and wall time of the slice.
- Prompt time by prompt length (report 0176's table), warm-up speed, first token.
- **Which card's streaming costs the time:** `h` against `a` (the R9700's), `b` against `h` (the 4070's, with one layer less there).
- Slots held of slots needed and VRAM free per card, the K/V window each log names (the engine may lower it by itself), the CPU's load and its share of the expert work, MemAvailable, swap.
- Beside report 0174's `11-32` and `11-16` and the 4070 alone (`nv`) on the same slice.
- **What setup should write for 1+1,** at 16 and at 32 GB: a recommendation, no change.
- Power, fans; non-finite events, window failures, link errors, driver pauses, stalls.
