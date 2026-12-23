# Handoff 0174

## Tier
1

## Objective
The night run (the Human User, 2026-12-23): does 1+1 at 16 GB and at 32 GB hold up against the 4070 alone over whole sessions with the newest engine,
and are 14 front layers (1+2) and 15 (1+1 at 16 GB) still the best.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **It follows handoff 0172 in the same night.** Start only when report 0172 is pushed and none of its after-run checks was abnormal. These files are on
  `chat/handoff-0174` because 0172 was running: merge that branch into `release/mixed-split-preview` first (new files only). `chat/ckpt-ahead-default` is
  Chat AI's to merge; leave it.
- **No build.** Report 0173's engines, `out/handoff-0173/{hip,cuda}/strata` (`8477530fd`), with `STRATA_MIXED_CKPT_AHEAD=1` in every mixed config: the read ahead past
  checkpoints is right (report 0173) and becomes the default.
- **The four setups:** `nv` (the 4070 alone), `11-16` and `11-32` (1+1, 15 front layers, serial, drafter on the 4070, table patch and kernel copy;
  the R9700 limited to 16 GB, or whole), `12` (`c3df14-32`). `11-32` has not run on this engine yet, and report 0162's `g4-32` was its last replay.
- **13 layers in 1+2:** 13 / 18 / 17 layers (`layer_split` 31) and 6,656 slots on the 4070, all of its experts. Report 0170 calculated 3 to 5% faster prompts once the
  read ahead works.
- **14 to 17 layers in 1+1 at 16 GB:** the 4070 fills itself with the experts of its layers. From 16 on, they and the drafter may not all fit;
  what is missing is computed on the CPU. The earlier 16 and 17 (reports 0134, 0147) had the drafter on the R9700.
- **Fixed plan:** every run is set, one each, back to back, no cool-downs, none added or left out for a result. Within about 3%: undecided.
- **`nv`, `11-16`, `11-32`, `12` keep their layer counts in part 3** whatever parts 1 and 2 show. If another count wins, that is a later handoff.

## Tasks
1. `python3 .ai/runs/0174-configs.py`: 50 configs, `plan.txt` (the order) and `runs.json` (the slices). Check what it prints against Context.
2. **The runs,** in the order of `plan.txt`, detached, each with `.ai/runs/0174-runner.py MODE NAME`:
   - **Part 1, 1+2** (5 runs): quick benches with 14 and 13 layers, then replays 14, 13, 14 on the development slice. These two quick benches also read **192K and 256K**
     (the Human User, 2026-12-23; the runner sets it). At a context of 262,144 "256K" is the largest prompt that fits, in practice about 255K tokens. The sizes run last, so the
     figures up to 128K compare with report 0173.
   - **Part 2, 1+1 at 16 GB** (9 runs): quick benches with 15, 14, 16, 17 layers, then replays 15, 14, 16, 17, 15 on the development slice.
   - **Part 3, the nine slices** (36 replays): `nv`, `11-16`, `11-32`, `12` per slice; the late slices of the three recordings first, then middle, then early, so a night
     that is cut short still has whole rounds.
3. **When something goes wrong:** an abnormal after-run check ends the runs (`.ai/PROJECT.md`). A config that does not load, a failed request or an engine restart with a normal check:
   save the logs, note it, go on with the next run. The same setup failing three times in a row: leave its remaining runs out and say so.
4. `replay_session.py summary` over all replays; `system_probe.py report`.

## Hardware Test Budget
440 minutes of GPU runs, overnight. Expected: about 380 (part 1 31, part 2 57, part 3 293, from report 0157's 8.2 minutes per replay).

## Completion Criteria
- The 50 runs; or where the set stopped and why.

## Reporting
- **The answer first:** per setup the median over the nine slices, decode and prompt tok/s, and each against `nv` in percent. Is 1+1 clearly ahead, on par or behind, at 16 and at 32 GB?
- **Per slice:** decode and prompt tok/s of the four setups and the difference to `nv`; the slice's thinking / tool-call mix (report 0157's table); on how many of the nine
  slices the sign agrees, per recording and per segment. Decode of thinking and of tool calls apart.
- **The agent-session slice** (`b-late`) as a table of its own, beside report 0171's and 0173's figures for it.
- **Against report 0157** (older engine, another night): how the 1+1 gap (-6.8% decode over the nine) and the 1+2 figures moved. Only the difference to the same session's
  `nv` compares between the two nights.
- Drift: `nv` on `a-late` and `b-late` against report 0171, and the 15- and 14-layer references first and last.
- **Part 1:** 13 against 14 layers: prompt speed 4K to 256K with ranges and the real token counts, decode, first token, power and fan per card. Does the speed hold beyond 128K
  (projected from report 0173: about 7,400 tok/s at 192K and 256K)? Driver pauses per length.
- **Part 2:** per layer count: slots held of slots needed on both cards, VRAM free, the CPU's share of the expert work where the log gives it, prompt speed 4K to 128K, decode, CPU %.
- **Per setup over the nine slices:** time to first token, warm-up speed, power, busy % and fan (average, peak) per card, J per token, CPU %, MemAvailable minimum, swap.
- Non-finite events, window failures, link errors, restarts, driver pauses, and any stall (two so far while a long prompt was read: reports 0168, 0169).
