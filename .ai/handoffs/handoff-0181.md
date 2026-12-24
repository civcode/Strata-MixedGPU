# Handoff 0181

## Tier
1

## Objective
Does the sound level of the Human User's SLM-441 meter arrive in the benchmark data? The Human User, 2026-12-24: "lets make a quick test run. just a few minutes", and the agent starts the meter's service.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- `system_probe.py` reads `slm watch --json` beside fan, power and temperature (`093c061a2`). Tested with `slm`'s simulated meter only. `slm`: https://github.com/civcode/slm-441.
- `slm serve` lets several programs use the meter at once. The Human User has the meter connected, switched on, and its "auto off" turned off.

## Tasks
1. **Meter:** `slm list` shows it. If `slm` is not installed, install it as its README says, without `sudo`; if the udev rule is missing, or a sandbox hides `/dev/hidraw*`, stop and tell the Human User what to run.
2. **Service:** if none is running, start `slm serve --weighting A --response slow` detached (a transient user service, for example), with its log in `out/handoff-0181/`. If one is running, use it and set
   `slm config --weighting A --response slow`. `slm read` must give a level. **Leave the service running** after the test; the next runs use it.
3. **The test,** detached, no build: `python3 .ai/runs/0181-sound.py`. 60 seconds idle, then 25 requests with 1+2 on report 0176's engines, then `out/handoff-0181/sound.md`. It starts nothing on the GPUs if no level arrives.
   Keep the machine otherwise quiet: no other jobs.

## Hardware Test Budget
10 minutes; about 5 expected. One run.

## Completion Criteria
- `sound.md`; or where it stopped and why.

## Reporting
- **First: does it work?** Readings against seconds sampled (about one a second expected), gaps, weighting A throughout.
- **The levels:** average (Leq), median, L90 and loudest, idle and under load, and the table by 30 seconds with fan % and W per card. Does the level follow the fans? How far above the idle room is it?
- How the service was started and how to stop it. The after-run check.
- No device paths, serial numbers, host or user names in the repository.
