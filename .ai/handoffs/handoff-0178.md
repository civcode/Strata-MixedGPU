# Handoff 0178

## Tier
1

## Objective
1. 1+1 at 32 GB: keep report 0177's speed at a lower CPU load (the Human User, 2026-12-24: "if we can keep performance and lower cpu utilization that would be good"), and confirm the
   config setup will write.
2. 1+1 at 16 GB with the K/V window a real card has, now that the server no longer lowers it.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Report 0177, `32b`:** 14 layers and the whole K/V in VRAM, prompts +31%, decode on par, but 57% CPU against 24%. The 4070 was 38 experts short, and CPU load jumps whenever that happens
  (report 0174). `--front-arg --expert-cache --front-arg 7168` gives it all of them, as on 1+2; 725 MiB were free and it needs about 55.
- **What to expect:** `32h` had every expert on the 4070 and 34% CPU. The R9700 is about 3,000 slots short either way, so 24% is not likely.
- **The server's check is fixed** (`34e1c53be`, `strata_control/vram_fit.py`): beside a front stage it no longer lowers `--kv-resident`. The 16 GB runs before had 4,096 cells, and `16a` now has the
  32,768 its config says.
- **`chat/setup-1plus1-kv`** (`9185c0241`): beside one AMD card of 30 GB or more, setup writes 14 layers, the fixed cache and no `--kv-resident`. `s32` is that config.
- **Fixed plan:** one run each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Setup, no build:** in `out/handoff-0176/clone` fetch and check out `chat/setup-1plus1-kv` (the engine sources are the same; if setup wants to build anyway, stop and report). `python3 -m pytest mixed_split/tests`. Setup
   as in handoff 0175, the second run (`--gpu 0`), with no run config there beforehand; copy the config to `out/handoff-0178/setup/s32.json`.
   The limits on `Strata-data` stay.
2. **Configs:** `.ai/runs/0178-configs.py`; put what it prints into the report.
3. **Four replays** of the agent-session slice in the order of `plan.txt` (`32p s32 16a 16p`), detached, from the release checkout: `HANDOFF=handoff-0178 .ai/runs/0175-runner.py replay NAME`. A config that does not
   start: save the logs, note it, go on with the next one. **Check each log's K/V window** ("KV streaming: N of 262144 cells", or no such line).
4. **The rule for setup:** if `s32` reads at least 1,300 tok/s, decodes at least 119 and averages at most 45% CPU, merge `chat/setup-1plus1-kv` into the release branch. In every other case leave it alone and report.
5. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
40 minutes of GPU runs; about 32 expected.

## Completion Criteria
- The four replays, and setup's change merged or left as the rule says; or where it stopped and why.

## Reporting
- **32 GB first:** `32p` and `s32` beside report 0177's `32a`, `32h`, `32b`: prompt, decode, wall time, first token, prompt time by length, **CPU % average and peak, CPU package W**, slots held of needed
  and VRAM free per card, J per token. In one sentence: did the fixed cache lower the CPU load, and what is left of it?
- **What the picture reader and the 700 MiB reserve cost** (`s32` against `32p`): slots, CPU, speed.
- **16 GB:** `16a` against report 0177's `16a` (4,096 cells) and the 4070 alone (`nv`, report 0174): is 1+1 at 16 GB still on par in decode? `16p` against `16a`: does the whole K/V in VRAM
  pay off there?
- **What setup should write at 16 GB:** a recommendation, no change.
- Non-finite events, window failures, link errors, driver pauses, stalls; MemAvailable, swap.
