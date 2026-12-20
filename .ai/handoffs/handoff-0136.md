# Handoff 0136

## Tier
2

## Objective
Build and check the new default placement of the front stage's threads (the Human User, 2026-12-20: "do it", with one
quick bench run as the check, no agent runs).

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Commit `40025dd97` (Chat AI, CPU-tested, not built): without explicit front-stage options, the host starts the front
  stage with `--host-core sibling` in serial mode (pipelined keeps report 0093's rule) and with `--pool-cores` set to
  the SMT siblings of the host's pool cores, in both modes. It logs `mixed split: front host core ...` and
  `mixed split: front pool cores ...`. `--front-arg --host-core` / `--pool-cores` still win
  (`mixed_split/front_placement.hpp`, `.ai/DIVERGENCE.md`).
- Report 0135 gave the same placement by hand (`fl15-sep`, `fl17-sep`); its quick numbers are the reference.

## Tasks
1. Build this commit in a fresh clone `out/handoff-0136/mixed` as report 0131 did (CUDA front, HIP host). Run the mixed
   split CPU tests (`mixed_split_tests`) and `check_off_is_vanilla.py`.
2. Configs: report 0134's `fl15` and `fl17` (no front placement options), with this build's engines. Names `fl15-def`,
   `fl17-def`.
3. For each: one detached `bench_set.py --tool quick` run with report 0135's quick options and `--sysprobe`, fresh
   server. Confirm from the start-up lines of both processes that the front stage's main thread and pool moved (and to
   which CPUs).

## Hardware Test Budget
30 minutes (the build not counted).

## Completion Criteria
- The build, the tests, and one quick run per config, or the reason one is missing.

## Reporting
- Test results; the placement lines of both processes per run.
- Quick bench (4K / 16K / 32K prompt, chat and agent decode) per config, next to report 0135's `fl15-sep` / `fl17-sep`
  and report 0134's `fl15` / `fl17`.
- CPU utilisation and package W, per-card power; non-finite events, window failures and pauses per run.
