# Handoff 0175

## Tier
1

## Objective
1. Does a fresh setup of the merged release branch give a user the speeds of report 0174, on 1+2 and on 1+1?
2. The fair test with three agents at once (the Human User, 2026-12-24): 1+2 against two R9700s, both with room for all three conversations.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **The merge:** the release branch now has the engine of `feat/pipelined-1plus1` at `9de4dd5f5`: report 0173's and 0174's (`8477530fd`) plus one line, the read ahead past
  checkpoints is on by default. `setup.py` is new (`.ai/DIVERGENCE.md`, the last entry): it writes the drafter on the NVIDIA card with the tested options.
  Tested without GPUs only (142 Python tests, the link tests, `check_off_is_vanilla.py` 13 of 13).
- **Setup's configs will differ a little from the tested ones:** `layer_split` auto against 32, `--kv-resident 32768` against 0 on 1+2, the VRAM reserve, vision, a few ROCm variables. The
  replays show whether that costs anything. `0175-configs.py` prints every difference.
- **Three agents:** in report 0172 two R9700s evicted 12 conversations at the automatic maximum of 8 GB, with 45 GB of RAM free. Three conversations of 150 to 180K tokens need about
  11 GB for a moment, because the engine parks the old one before it takes the new one out. Now both setups get `--conversation-cache-mib 12288`.
- **Fixed plan:** one run each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **A fresh clone** of `release/mixed-split-preview` at this handoff's commit in `out/handoff-0175/clone/`. CPU tests: `python3 -m pytest mixed_split/tests`, `check_off_is_vanilla.py`.
2. **Setup in the clone,** as a user would, twice, with `STRATA_SETTINGS_FILE=<clone>/settings.json`, `ROCM_PATH=/opt/rocm/core-10.1`:
   `./setup.sh --setup --backend mixed_split --family qwen --model IQ3_XXS --context 262144 --data-dir ~/workspace/Strata-data --gguf-dir <the IQ3_XXS folder> --yes --no-start`
   - first with every AMD card (it builds both engines): move the run config to `out/handoff-0175/setup/s12.json`, so the next run finds none;
   - then the same with `--gpu 0`: copy it to `out/handoff-0175/setup/s11.json`.
   - If setup would download, change, add or delete a model, pack or drafter file, stop and report. Its bookkeeping files in `Strata-data` are allowed.
   - Expected: `s12` 14 layers, front `--expert-cache 7168`, `--spec 5 --mtp-max-t 2 --mtp-window 16384`, `--pipeline-windows 2`, `--mmap-experts`; `s11` 15 layers, no fixed cache, `--spec 4`,
     `--pipeline-windows 0`, `auto:16384`, no `--mmap-experts`. If the 4070 is taken to drive a display, one layer fewer: report it. **Anything else that differs: report it, change nothing, go on.**
3. **Configs:** `.ai/runs/0175-configs.py out/handoff-0175/clone`: all six on the clone's engines; put what it prints into the report.
4. **The runs,** in the order of `plan.txt`, detached, each with `.ai/runs/0175-runner.py MODE NAME`:
   - replays of the agent-session slice: `t12` (tested), `s12` (setup's), `t11` (tested, 32 GB), `s11` (setup's);
   - three agents for 10 minutes each: `m2x`, `m12`.
   - A setup config that does not start: save the logs, note it, go on with the next run.
5. `replay_session.py summary`; `replay_clients.py compare` and `.ai/runs/0172-compare.py` for `m2x`, `m12`; `system_probe.py report`.

## Hardware Test Budget
75 minutes of GPU runs (the build not counted): about 30 for the replays, 28 for the two client runs.

## Completion Criteria
- The build by setup, both configs, the six runs; or where it stopped and why.

## Reporting
- **First: is what setup writes as fast as the tested configs?** `s12` against `t12`, `s11` against `t11`: decode, prompt, warm-up speed, first token; beside them report 0174's `b-late` figures.
- **Setup:** how long it took, its messages about MixedGPU, the two configs' differences from the tested ones, slots held of slots needed per card, the drafter's card, VRAM free, MemAvailable.
- **Three agents:** `m12` against `m2x` in one table (steps, tokens per second over all clients, first token and waiting, tokens read again, parked / skipped / evicted / restored, RAM), beside
  report 0172's `12` and `2x`. Does each keep all three conversations? What are fast prompts worth then?
- What the automatic maximum of 8 GB should be, from the RAM left in both runs: a proposal, no change.
- Power, fans, CPU; non-finite events, window failures, link errors, restarts, driver pauses, stalls.
