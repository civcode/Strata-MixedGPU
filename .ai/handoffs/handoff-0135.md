# Handoff 0135

## Tier
2

## Objective
A short check (the Human User, 2026-12-20: about 30 minutes of GPU time): does 1+1 get faster when the front stage's
threads stop sharing logical CPUs with the host's?

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- From the source (Chat AI, not confirmed on the card): each process pins its main thread to the first physical core
  and its CPU expert pool to one worker per other physical core (`src/kernels/cpu/pool.cpp`). Pool workers spin for
  20 ms after each batch before they sleep (`kSpinBeforeSleep`), so during decode they never sleep. The mixed split
  moves the front stage's main thread off the host's core only with `--pipeline-windows` (`front_placement.hpp`,
  report 0093's collapse fix); serial 1+1 is unchanged. So in serial 1+1 both main threads are on the same logical CPU
  and both pools on the same logical CPUs.
- Report 0134: fl17 (the front stage no longer holds all its experts, so its pool works) was 20% slower than fl15 on
  agent work, at the same CPU load (16 of 32 logical CPUs at 100%). This check asks whether the shared CPUs are why.
- Existing options, no code change: `--host-core sibling` (the main thread on the first core's other hardware thread)
  and `--pool-cores LIST` (the pool on exactly these logical CPUs), passed to the front stage with `--front-arg`.
- Baseline: report 0134's `fl15` and `fl17` (same engines, same configs, same machine), not run again.

## Tasks
1. From report 0134's engine logs (`out/handoff-0134/`), the start-up lines of both processes that say where the main
   thread and the pool workers run, for `fl15` and `fl17`. Read the core layout (`lscpu -e` or
   `/sys/devices/system/cpu/cpu*/topology/thread_siblings_list`): which logical CPU is the first core's sibling, and
   which logical CPUs are the siblings of the host's pool cores.
2. Two configs in `out/handoff-0135/configs/`, copies of report 0134's `fl15` and `fl17`, with these front-stage
   options added (and nothing else changed): `--front-arg --host-core --front-arg sibling` and
   `--front-arg --pool-cores --front-arg <the siblings of the host's pool cores>` (on the usual Linux numbering of a
   16-core, 32-thread CPU: `17-31`). Names `fl15-sep`, `fl17-sep`. Confirm from their start-up lines that the front
   stage's threads moved.
3. For each of the two: `bench_set.py --tool quick --bench "--runs 1" --sysprobe` (no 64K / 128K), then one
   `bench_set.py --tool pi --pi-minutes 10 --sysprobe` session with report 0128's pi arguments. Fresh server each.
4. `phase_probe.py report` and `system_probe.py report` over the runs.

## Hardware Test Budget
40 minutes.

## Completion Criteria
- The placement lines of 0134 and of the two new configs; the quick bench and one pi session per config, or the reason
  one is missing.

## Reporting
- Where each process's main thread and pool workers ran in 0134 and in the new runs.
- Quick bench (4K / 16K / 32K prompt, chat and agent decode) and pi (thinking, tool calls, effective 35/65) for
  `fl15-sep` and `fl17-sep`, next to report 0134's `fl15` and `fl17` (another session: one run each against 0134's
  three; say whether a difference lies outside 0134's spread).
- CPU utilisation, CPU package W and per-card power from the system probe.
- Non-finite events, window failures and pauses per run, as report 0131.
