# Handoff 0179

## Tier
1

## Objective
The Human User, 2026-12-24: "i only want to test the auto vision loader and the effect of the free vram in 1+1". Nothing else.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **The loader is vanilla's:** `"elastic": true` in the config's `"vision"` section starts the picture reader with the first picture and stops it after 120 s without one. On AMD vanilla leaves it off.
- **On 1+1** the reader on the R9700 takes about 1.3 GB, the room of about 770 experts. On the CPU and on demand it takes neither VRAM nor RAM between pictures. Read from the code, this pair works;
  no measurement of it is known.
- **`chat/setup-1plus1-reader`** (`68583268b`): setup writes that for one AMD card. Its other change, the settings of report 0178 also for a 16 GB card, does not show on this machine (the R9700 has 32 GB).
- **The runs:** `pic` (pictures), `32-off` (setup's config from that branch), `16-on` and `16-off` (the reader on the card and off it, the R9700 limited to 16 GB). `32-on` is report 0178's `s32`, the same day:
  prompts 1,413, decode 126.3 tok/s, CPU 41%, 13,441 slots on the R9700.
- **A real 16 GB AMD card** gets the CPU reader from setup anyway, loaded all the time. `16-on` shows what the reader's VRAM is worth, not what such a user has.
- **Fixed plan:** one run each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Setup, no build:** in `out/handoff-0176/clone` fetch and check out `chat/setup-1plus1-reader`; `python3 -m pytest mixed_split/tests` (147). Setup as in handoff 0178 (`--gpu 0`, no `--vision` option, no run
   config there beforehand); copy the config to `out/handoff-0179/setup/s11.json`. If setup wants to build or download, stop and report. Its `"vision"` section must have the CPU reader and `"elastic": true`.
2. **Configs:** `.ai/runs/0179-configs.py`; put what it prints into the report.
3. **Four runs** in the order of `plan.txt`, detached, from the release checkout: `.ai/runs/0179-runner.py MODE NAME`. `pic` asks for the colour of a square in three drawn pictures and waits 150 s in between; its exit
   code 1 means a step was not as expected: note it and go on with the replays.
4. `replay_session.py summary`; `system_probe.py report`. **Merge nothing;** the Human User decides after the report.

## Hardware Test Budget
40 minutes of GPU runs; about 30 expected.

## Completion Criteria
- The four runs; or where the set stopped and why.

## Reporting
- **The loader, first:** does it start with the first picture, read all three right and stop when idle? Seconds for the first picture (with the reader's start), the second, and the one after the
  stop; the reader's RAM while it runs, MemAvailable before, during and after; the server's lines about images (one may say the expert cache did not make room, although the CPU reader needs none).
- **The free VRAM,** `32-off` against `32-on` and `16-off` against `16-on`: slots on the R9700, CPU % average and peak and package W, prompt and decode tok/s, CPU expert time, MemAvailable, J per token.
- In one sentence per card size: is it worth it?
- Non-finite events, window failures, link errors, driver pauses, stalls.
