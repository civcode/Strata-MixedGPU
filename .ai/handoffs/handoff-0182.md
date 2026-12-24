# Handoff 0182

## Tier
1

## Objective
Remove the builds in the working directory that nothing uses any more. The Human User, 2026-12-24: "there are so many builds in [the working directory] i dont need any more. i only need the one from my config", and:
"determine which you need. then lets make a new handoff to clean unused build".

**No GPU runs, no builds. Run it after handoff 0181 is reported, with no engine or benchmark running.**

## Context
- **The Human User needs** the four builds in his run config: `build-0093-hip`, `build-0093-cuda`, `build-0093-vision-hip`, `build-0093-vision-cpu`.
- **Chat AI needs** `out/handoff-0176/clone` (HIP engine, CUDA front engine and what setup put beside them): the engines of reports 0176 to 0181 and of the planned night run; and the picture readers which the
  configs for the 4070 alone and the whole R9700 name. The script finds both.
- **Everything else can be built again** from its commit; results, logs, configs and recordings stay. This handoff is the Human User's word for deleting builds inside `out/` too, an exception to the rule that agents
  delete nothing there. It covers builds only.
- `.ai/runs/0182-clean-builds.py` finds the builds, keeps what the configs name and the libraries those programs load, and leaves out folders with tracked files, run data or a running program. Tested on a made-up
  folder only.

## Tasks
1. **List:** `python3 .ai/runs/0182-clean-builds.py list RUN_CONFIG`, with the Human User's config that starts `build-0093-hip/strata` with 15 front layers (its log is `strata-iq3_xxs-mixed-maxperf.log`).
   Read it only. Check that the four builds and the clone are under STAY.
2. **Show the whole list to the Human User** (STAY, GO with sizes, and his other run files that would no longer start) **and wait for his OK.** If he wants to keep a folder, take it out of `out/handoff-0182/plan.json`.
3. **Delete:** the same command with `delete`. It takes only what is on the list. Nothing else is deleted, and nothing by hand.
4. **Check:** the last line says that everything kept is still there; `git status` is unchanged; free disk space before and after (`df`).

## Hardware Test Budget
None.

## Completion Criteria
- The builds on the approved list are gone; or what stopped it.

## Reporting
- Number of folders and GB freed, free space before and after; what stayed and why; what the script left out as "run data" or "tracked".
- The five largest things left in the working directory, for the Human User to decide on. Delete none of them.
- Paths relative to the working directory; no home paths, host or user names.
