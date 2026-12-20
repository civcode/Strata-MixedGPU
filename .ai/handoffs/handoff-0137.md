# Handoff 0137

## Tier
2

## Objective
How much do the RTX 4070 Ti SUPER alone and 1+1 at 16 GB each depend on the strong CPU (Ryzen 9 9950X)? The 4070
alone computes 17.7% of its expert uses on the CPU, 1+1 7.0% (report 0133's request history). The same quick bench
with the full CPU pool and with 4 workers shows which loses more (the Human User, 2026-12-20: "lets do it").

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- This commit also changes `src/core/verify.cpp` (the window limit's uses each have a guarded vanilla `#else`, not
  built yet) and `check_off_is_vanilla.py` (its reference now includes the cherry-picked backports). The build
  below is the first of the `verify.cpp` change.
- `--pool-workers N` is an existing option (the CPU expert pool's worker count; default: every physical core but the
  host thread's).
- Configs: report 0133's `nv-fair` (vision on the CPU) and report 0134's `fl15` (1+1, host reserve 16550, vision on
  the CPU). With this build, 1+1's front stage is placed on the SMT siblings by default (report 0136).

## Tasks
1. Build this commit in a fresh clone `out/handoff-0137/mixed` as report 0136 did. Run `mixed_split_tests` and
   `check_off_is_vanilla.py` (expected: 11 of 11).
2. Four configs in `out/handoff-0137/configs/` with this build's engines: `nv` and `nv-w4` (from `nv-fair`), `1+1` and
   `1+1-w4` (from 0134's `fl15`). The `-w4` copies add `--pool-workers 4` to the engine's own options (for 1+1 the
   host's; the front stage holds all its experts and has no CPU work). Nothing else differs.
3. One detached `bench_set.py --tool quick` run each with report 0135's quick options and `--sysprobe`, fresh server,
   in the order `nv`, `1+1`, `nv-w4`, `1+1-w4`. Confirm the pool's worker count from each engine's start-up line.

## Hardware Test Budget
40 minutes (the build not counted).

## Completion Criteria
- The build, the two checks, and four quick runs, or the reason one is missing.

## Reporting
- Test results; each run's pool line (workers, CPUs).
- Quick bench (4K / 16K / 32K prompt, chat and agent decode) for the four runs; for each config the change from the
  full pool to 4 workers in percent.
- Expert hit rate per run from the request history (`hit_rate` weighted by `engine_generated`, as report 0133's
  numbers), CPU utilisation and package W, per-card power; non-finite events, window failures and pauses.
