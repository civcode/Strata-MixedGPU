# Handoff 0134

## Tier
2

## Objective
1+1 at a simulated 16 GB with the corrected host reserve, at 15, 16 and 17 front layers (the Human User, 2026-12-20).
Report 0133 measured it with `--vram-reserve-mib 17000`, which assumed setup's 700 MiB reserve on a 16 GB card; the
4070 in the same comparison keeps only 300. With a 300 MiB reserve the host gets the same VRAM as the 4070 (16,076
MiB). The question: does the host then keep more resident KV than 4,096, and do 16 or 17 front layers (more of the
model on the 4070, less on the host) make 1+1 at 16 GB faster on prompts and on agent work?

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Base config: `out/handoff-0133/configs/1+1-16GB-fair.json` (report 0133: the 0131 engines, vision helper on the CPU,
  `STRATA_WINDOW_WAIT_MS=120000`, a shared RAM arena).
- **Host reserve:** read the host card's total VRAM (`mem_info_vram_total` of the AMD card the config's `"gpu": 0`
  selects, bytes / 1048576) and set the host's `--vram-reserve-mib` to that total − 16,068 (a 16 GB card's 16,368 MiB
  less the 300 MiB reserve), rounded down to a multiple of 10. About 16,550 for a 32,624 MiB card. Report the total
  and the value. The front stage's `--front-arg --vram-reserve-mib --front-arg 300` stays.
- RAM: in report 0133 this config peaked at 59.6 GB used of about 60.5 GiB, with swap in use; the watchdog stopped a
  later start. Run conditions therefore as reports 0130 to 0133: the whole run in a separate transient user service,
  `--no-thp`, the memory-pressure watchdog, detached through `bench_set.py`, cooperative stops only.
- `system_probe.py` now counts generated tokens from the server's history and leaves out the processor's built-in
  graphics; the CPU package counter is readable for the Human User's group (udev rule), so `--sysprobe` records CPU
  package power too. Pull first.
- The pi task and options as report 0128 (`.ai/runs/pi-sysgpu/`, one agent).

## Tasks
1. Three configs in `out/handoff-0134/configs/`, copies of the base with the new host reserve: `fl15`, `fl16`, `fl17`
   (`--front-layers` 15, 16, 17). Nothing else differs; report the diff against the base.
2. **Start check**, each config once (a `bench_set.py --tool quick --bench "--runs 1"` run is enough): from `engine.json`
   and the start-up lines of both stages, the host's resident KV and expert slots, the front stage's expert slots, the
   VRAM in use on the 4070 and on the host card, and `MemAvailable` when the server is ready. Under 4 GiB: stop and
   report before task 3.
3. **Prompt bench:** `bench_set.py --tool quick --bench "--runs 3 --long 64k,128k" --sysprobe`, one run each of `fl15`,
   `fl16`, `fl17`, each on a fresh server. A length a config cannot hold is reported as such; do not change the config.
4. **pi:** `bench_set.py --tool pi --pi-minutes 15 --sysprobe` with report 0128's pi arguments, three rounds, alternating
   `fl15-1 fl16-1 fl17-1 fl15-2 ...`. Check after the first round that every run's `phases.jsonl` has writing-phase
   polls. A session that ends early is a result, not a reason to retry.
5. `phase_probe.py report` over the pi runs and `system_probe.py report` over every run with a probe file.
6. When the benchmarks are finished, delete every `pi-agent` folder under `out/handoff-0134/` (`.ai/PROJECT.md`, pi
   benchmarks; added on the Human User's word, 2026-12-20).

## Hardware Test Budget
240 minutes.

## Completion Criteria
- The three configs, the start check, the prompt bench of three configs and nine pi sessions, or the reason one is
  missing.

## Reporting
- The host card's total VRAM and the reserve used.
- Per config, from the start check: host resident KV and expert slots, front expert slots, VRAM in use on both cards,
  `MemAvailable` at ready. Whether the host kept more than 4,096 resident KV.
- **Prompt bench:** tok/s per length (4K to 128K), chat and agent decode, median and range, per config; 16 and 17
  against 15 in percent, with whether the ranges are apart.
- **pi:** per config thinking and tool-call tok/s (median, range) and the effective value at 35 % thinking / 65 % tool
  calls (time-weighted, stalls included); 16 and 17 against 15, with whether the difference exceeds the spread
  between runs.
- **Power and RAM** (`system_probe.py report`): J per token for the GPUs and for GPUs + CPU package, CPU package W
  average, CPU utilisation, RAM used average and peak, swap peak, per card power, junction temperature, lowest clock
  while busy, fan.
- For reference, report 0133's `1+1-16GB-fair` (reserve 17000) and `nv-fair` values next to these, marked as another
  night's runs.
- Non-finite events, window failures and pauses per run, as report 0131.
