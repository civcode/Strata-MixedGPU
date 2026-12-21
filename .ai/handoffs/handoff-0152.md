# Handoff 0152

## Tier
1

## Objective
Build and test 1+2 with the 4070 as a pipeline stage of its own (c3 with several host cards, `STRATA_MIXED_C3=1`; the
Human User, 2026-12-21): check the tokens, show from a trace that the 4070 and the first R9700 work on different windows
at the same time, and measure it with replays against 2x R9700 and 1+2 as it runs today. Fix what the build or the
token check finds, within the design.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `.ai/design/c3-several-host-cards.md`: in 1+2 today (report 0077) the 4070 runs inside the first R9700's stage, so
  each window runs on the 4070 and then the first R9700, one after the other; the pipeline overlaps only that pair with
  the second R9700. `STRATA_MIXED_C3=1`: the decode loop runs the front process as front stage 0 (`queue_remote`,
  PlCommit, PlUndo) and the first R9700 as front stage 1 (vanilla's snapshots and undo); the second R9700 is the last
  stage. The first R9700's forwarding to the front (`FrontCalls::pl_launch` / `pl_commit`) is off during the decode loop
  only (`Verifier::set_front_pl`); the prompt's windows and the serial loop keep it. `.ai/DIVERGENCE.md` has the entries.
- Also on the branch, opt-in: the guess gate in every mixed pipeline (`STRATA_MIXED_CHAIN_GATE=1`, reports 0149-0151),
  the drafter on the front stage with several host cards (`STRATA_MIXED_FRONT_DRAFTER=1`), the front window priority
  (`STRATA_MIXED_FRONT_PRIO=1`).
- Engine code: `feat/pipelined-1plus1` at `2b29d2187` (link protocol 6: both engines this build). None of the 1+2
  changes has been built or run; they are syntax-checked against the CUDA headers only.
- Requests with repetition or presence penalties decode serially (vanilla's check): the replays are greedy, so the
  pipeline runs.
- Replays have two-run spreads of 0.02-6% (reports 0150, 0151). The recording is `session-0151` (`.ai/DATA.md`).

## Tasks
0. **Reading only, first:** in the kernel logs of earlier 1+2 runs under `out/` (reports 0077, 0094, 0106, 0119, 0128,
   0131, 0133), count the lines saying a request with repetition penalties decodes serially, per run and benchmark, and
   say which published or reported 1+2 decode numbers were serial decode.
1. Build both engines from `2b29d2187`; CPU tests; `check_off_is_vanilla.py`. Fixes on `feat/pipelined-1plus1`, each
   with its reason in the report and in `.ai/DIVERGENCE.md`.
2. Configs in `out/handoff-0152/configs/`, all from report 0133's `maxperf-lt0` (1+2, drafter on the last R9700) with
   the new builds:

   | Name | Change |
   | --- | --- |
   | `2x` | no front stage: all layers on the two R9700s, every other option as `maxperf-lt0` (report 0119's `2xr9700` for the split) |
   | `m` | - (1+2 as today) |
   | `c3` | `STRATA_MIXED_C3=1` |
   | `c3g` | as `c3`, plus `STRATA_MIXED_CHAIN_GATE=1`, `STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_THETA=0.4` |

   `STRATA_DECODE_TIMING=1` in every `env`. Confirm from each start the layer plan, the cards, the drafter's card, the
   expert slots per card, resident KV, and in `c3` / `c3g` the line "mixed decode pipeline (STRATA_MIXED_C3=1)".
3. **Tokens:** report 0145's same-layout probes (`.ai/runs/0144-tokens.py`; `STRATA_MIXED_PIN_HOST_SLOTS=1`,
   `--adapt-swaps 0`, `STRATA_ROUTE_TAIL_SKIP=0`), `c3` against `m`, then both again with `STRATA_PIPELINE_DEBUG=1
   STRATA_PIPELINE_FORCE_MISS=3` (every third guess wrong: the undo on the front process and on the first R9700).
   Expect exact or within `.ai/RC.md`'s near-tie tolerance. A probe over it: find where it first differs and fix it
   before any replay.
4. **Is it parallel:** one start of `c3` and one of `m`, each with `STRATA_PIPELINE_DEBUG=1
   STRATA_PIPELINE_TRACE=<file>` and the system probe, a few greedy requests. From the trace: for each window the time
   it was queued on the front process, launched on the first R9700 and on the second; how often a window ran on the
   4070 while another ran on the first R9700. Utilisation of the 4070 and the first R9700 while decoding, in both.
5. **Replays** of `session-0151` (whole) with `bench_set.py --tool replay --sysprobe --no-thp`, in this order: `2x`,
   `m`, `c3`, `c3g`, then `c3g`, `c3`, `m`, `2x` as far as the budget allows.
6. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
75 minutes of GPU runs (builds and code reading not counted). If it runs short, drop the repeats from the end.

## Completion Criteria
- The build with the tests, the token comparison and the trace; replays of the four configs, or where the set stopped
  and why.

## Reporting
- Task 0's counts and which 1+2 numbers were serial.
- Build, tests, `check_off_is_vanilla.py`; every fix with its reason.
- Tokens: exact / within / over, with and without forced misses.
- The trace: the overlap of the 4070 and the first R9700 in `c3` against `m`, with the numbers it rests on.
- Per replay: wall time, engine decode tok/s, prompt tok/s, phase table, drafts accepted, generated tokens; pipeline
  and gate counts. Per config with two replays: mean, both values, spread. In percent: `m`, `c3`, `c3g` against `2x`;
  `c3` and `c3g` against `m`; outside the spreads or not.
- Power and utilisation per card while decoding; VRAM per card; non-finite events, window failures, pauses.
