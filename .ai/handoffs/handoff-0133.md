# Handoff 0133

## Tier
2

## Objective
A night run in three blocks (the Human User, 2026-12-19):
1. **Fair comparison:** the RTX 4070 Ti SUPER alone against 1+1 at a simulated 16 GB, with identical speculation
   settings (`.ai/runs/fair-4070-vs-1plus1-16gb.md`). Prompt reading speed and agent work.
2. **Lookup drafting in the Human User's maxperf config:** `--lookup-max-t` 0 (as now), 8 and 12, on agent work.
3. **Power, temperatures and clocks** of every card in every run (`--sysprobe`), with the two R9700 side by side.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines: report 0131's build `out/handoff-0131/mixed` (`7e7826bd2`, with the three checkpoint backports): its CUDA
  engine for the 4070 alone and as every front stage, its HIP engine as every host. Vision helpers as report 0131
  (report 0127's).
- Configs:
  - `nv-fair` and `1+1-16GB-fair`: the two configs of `.ai/runs/fair-4070-vs-1plus1-16gb.md`, `<0127>` replaced by
    the 0131 clone where it names an engine, the paths of `.ai/DATA.md`, and the vision helper **on the CPU** in both
    (`"gpu": false`; the Human User). `1+1-16GB-fair` adds `"STRATA_WINDOW_WAIT_MS": "120000"` to `env`.
  - `maxperf-lt0`: report 0131's `new.json` (0128's maxperf with the 0131 engines and `STRATA_WINDOW_WAIT_MS=120000`),
    with the vision helper **on the GPU** (`"gpu": true`; the Human User). `maxperf-lt8` and `maxperf-lt12`: copies
    with `--lookup-max-t 8` and `--lookup-max-t 12` added to the host's `args`. Nothing else differs.
- `--lookup-max-t` above 8 is untested on a layer split (its buffers are sized for 8 rows), hence the check in task 2.
- The pi task and options as report 0128: `.ai/runs/pi-sysgpu/`, `--provider strata --model qwen3.8-flash-next-iq3_xxs
  --no-extensions --no-session`, one agent.
- Run conditions as reports 0130 and 0131, because systemd-oomd killed report 0128's first attempt while the 4070
  alone loaded its ~47 GB RAM arena: the whole night in a separate transient user service (not the terminal's scope),
  `--no-thp`, the memory-pressure watchdog. New here: `nv-fair` and `1+1-16GB-fair` keep a RAM arena **and** run the
  vision helper on the CPU, which 0128's configs did not. Before task 3, start each of the two once and report
  `MemAvailable` when the server is ready; under 4 GiB, stop and report before the night instead of running it.
- Report 0123: three 15-minute sessions of one config agree within 0.8% (thinking) and 2.6% (tool calls).

## Tasks
1. Write the five configs to `out/handoff-0133/configs/`. Report one table of every option of the five, side by side.
2. **Check `--lookup-max-t 12`:** one detached `bench_set.py --tool quick --bench "--runs 1"` run of `maxperf-lt12`.
   If the engine fails, emits non-finite logits or the after-run check is not normal, drop `maxperf-lt12` from task 4
   and report why; that is a result.
3. **Prompt bench:** `bench_set.py --tool quick --bench "--runs 3 --long 64k,128k" --sysprobe`, one run each of
   `nv-fair`, `1+1-16GB-fair`, `maxperf-lt0`, each on a fresh server. A length a config cannot hold is reported as
   such; do not change the config to make it fit.
4. **pi rounds:** `bench_set.py --tool pi --pi-minutes 15 --sysprobe` with report 0128's pi arguments, three rounds of
   all five in this order: `nv-fair-1 1+1-16GB-fair-1 maxperf-lt0-1 maxperf-lt8-1 maxperf-lt12-1 nv-fair-2 ...`.
   Check after the first round that every run's `phases.jsonl` has writing-phase polls. A session that ends early is a
   result, not a reason to retry.
5. `phase_probe.py report` over all pi runs and `system_probe.py report` over every run with a probe file.

## Hardware Test Budget
360 minutes.

## Completion Criteria
- The configs, the lookup-12 check, the prompt bench of three configs and 15 pi sessions (12 if lookup 12 was
  dropped), or the reason one is missing.

## Reporting
- From each engine's `engine.json` and start-up lines: effective speculation (`spec`, `mtp_max`, lookup), resident KV,
  prompt chunk, where the vision helper runs. A value an engine changed on its own is reported.
- **Prompt bench:** tok/s per length (4K to 128K) and config, median and range; chat and agent decode; `1+1-16GB-fair`
  against `nv-fair` in percent, with whether the ranges are apart.
- **pi:** per variant thinking and tool-call tok/s (median, range), the effective value at 35 % thinking / 65 % tool
  calls (time-weighted, stalls included), and the same token count per run in post-processing (`agent_table.py`
  `normalized`). `1+1-16GB-fair` against `nv-fair`; `maxperf-lt8` and `-lt12` against `maxperf-lt0`, each with
  whether the gain exceeds the spread between runs.
- **Power and heat** (`system_probe.py report`): per config J per token for the GPUs and for GPUs + CPU, in the prompt
  bench also J per prompt token; per card average and peak power, utilisation, junction temperature, lowest clock while
  busy, fan; the 4070's share of time with its clock held down. The two R9700 side by side: does the hotter card run
  a lower clock while busy?
- Non-finite events, window failures and pauses per run, as report 0131.
