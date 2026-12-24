# Handoff 0176

## Tier
1

## Objective
Find what makes setup's 1+2 config read prompts 0.2 s slower each than the tested one (report 0175), and build the larger conversation cache (the Human User, 2026-12-24).

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Report 0175,** agent-session slice, prompt tok/s: `t12` (tested) 1,515, `s12` (setup's) 1,114. First suspect: `--kv-resident`, 32768 in `s12`, 0 in `t12`. Where the cards hold every
  expert it saves VRAM that nobody needs. Not excluded: `HIP_FORCE_DEV_KERNARG`, split 31 against 32, the reserve.
- **Three replays, each one change away from a config of report 0175:** `s12-kv0` (setup's with 0), `t12-kv32` (the tested one with 32768), `s12-karg` (setup's with
  `HIP_FORCE_DEV_KERNARG=0`). The references are report 0175's `t12` and `s12`, the same day; the engine differs only in the size of the conversation cache.
- **New in this commit** (`.ai/DIVERGENCE.md`, the last two entries), tested without GPUs only:
  - The automatic conversation cache goes up to 16 GB, still 40% of the free RAM. With a front stage, what goes beyond 8 GB is the host's share by layers: about 11,520 MiB on
    1+2 with 45 GB free. 1+1 with little free RAM: as before.
  - Setup no longer estimates "~70 GB of RAM" for 256K where the cards hold every expert.
- **`chat/setup-kv0`** holds the fix that follows if `--kv-resident` is the cause: setup leaves the option out where the cards hold every expert.
- **Fixed plan:** one run each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **A fresh clone** at this handoff's commit in `out/handoff-0176/clone/`; the CPU tests on both backends with the mixed split tests (new: `test_cache_budget`), `python3 -m pytest mixed_split/tests`,
   `check_off_is_vanilla.py`.
2. **Setup in the clone** with every AMD card, as in handoff 0175 (task 2, the first run; the same options and the same limits on `Strata-data`). Move the config to `out/handoff-0176/setup/s12.json`. The RAM
   warning must be gone.
3. `.ai/runs/0176-configs.py out/handoff-0176/clone`; then the three replays in the order of `plan.txt`, detached: `HANDOFF=handoff-0176 .ai/runs/0175-runner.py replay NAME`.
4. **The rule for the fix:** if `s12-kv0` reads at least 1,440 tok/s (within 5% of `t12`) and `t12-kv32` at most 1,300, `--kv-resident` is the cause. Then merge `chat/setup-kv0` into the release branch, pull it
   in the clone, run setup there once more (no model is loaded) and check that the config has no `--kv-resident` and is otherwise the same. In every other case leave the branch alone and report.

## Hardware Test Budget
30 minutes of GPU runs (the build not counted); about 22 expected.

## Completion Criteria
- The build with its tests, the three replays, and the fix merged or left as the rule says; or where it stopped and why.

## Reporting
- **The cause in one sentence.** The three replays beside report 0175's `t12` and `s12`: decode, prompt, warm-up speed, first token, prompt time by prompt length (as in report 0175's table), wall time.
- VRAM free and slots per card, MemAvailable, with `--kv-resident` 0 and 32768.
- **The conversation cache:** the size each run's log names, beside the free RAM at that moment and what the rule gives.
- Setup's messages: is the RAM warning gone; the config after the merge.
- Non-finite events, window failures, link errors, driver pauses, stalls.
