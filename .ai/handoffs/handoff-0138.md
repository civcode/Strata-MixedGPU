# Handoff 0138

## Tier
2

## Objective
Step 0 of `.ai/PIPELINE_1PLUS1.md`: measure where a decode window's time goes in 1+1 at 16 GB, serial and with report
0100's pipelined layout, on a strong and on a limited CPU. Measurement only, no code change (the Human User,
2026-12-20). The numbers replace the concept's estimates and decide whether step 1 (the drafter on the 4070) starts.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines: report 0137's build (`out/handoff-0137/mixed`, `40c59847e`; the engine sources are unchanged since). The
  front stage's threads are on the SMT siblings by default (report 0136).
- Configs: report 0137's `1+1` (fl15, host reserve 16550, vision on the CPU) and `1+1-w4` (`--pool-workers 4`, which
  reaches the front stage too).
- Report 0100's pipelined 1+1 (`--pipeline-windows 2` with one AMD card): the front stage is part of a two-layer HIP
  stage 0 (layers 15-16) and stage 1 (17-47) runs on the same R9700; the drafter goes where vanilla's mtp_first puts it.
  Setup writes `--pipeline-windows 0` for one AMD card; here it is set to 2 on purpose.
- Instrumentation (vanilla's and the mixed split's, logging only): `STRATA_SPLIT_TIMING=1` (the link's round trips,
  the front stage's GPU time per window, each local stage's GPU time, the wait on the ready word), `STRATA_DECODE_TIMING=1`
  (draft, commit / emit per window), and for the pipelined runs `STRATA_PIPELINE_DEBUG=1` with `STRATA_PIPELINE_LOG=1`
  and `STRATA_PIPELINE_TRACE=<file>` (speculative launches, wrong guesses and undos, snapshots). All four runs are
  traced alike; none is compared with an untraced run.

## Tasks
1. Four configs in `out/handoff-0138/configs/`: `ser` and `ser-w4` (0137's `1+1` and `1+1-w4` with
   `--pipeline-windows 0`), `pl` and `pl-w4` (the same with `--pipeline-windows 2`), each with the instrumentation
   above in `env`. Nothing else differs.
2. One detached `bench_set.py --tool quick` run each with report 0137's quick options and `--sysprobe`, fresh server,
   in the order `ser`, `pl`, `ser-w4`, `pl-w4`. From the start-up lines: the stages and their layers, the drafter's
   card and its VRAM (`mtp: draft layer loaded`), expert slots per stage, resident KV, prompt chunk cap, thread
   placement of both processes.
3. Split the timing lines by the suite's parts: the chat replies (prose) and the agent turns (code-like).

## Hardware Test Budget
30 minutes.

## Completion Criteria
- Four quick runs with their timing and trace files, or the reason one is missing.

## Reporting
- Per run and per part (chat / agent), ms per decode window, averaged: the front stage's GPU window, the link round
  trip, each local stage's GPU window (both HIP stages in the pipelined layout), the ready-word wait, drafter, commit /
  emit, the rest; tokens per window.
- Pipelined runs: speculative windows launched, wrong guesses and undos per part, snapshot time per window, how long
  the front stage's speculative window overlapped the R9700's window.
- Per run: VRAM per card, expert slots per stage, the drafter's card and size, prompt chunk cap.
- Quick bench (4K / 16K / 32K prompt, chat and agent decode) for the four runs; pipelined against serial in percent,
  for each CPU case.
- CPU utilisation and package W, per-card power and utilisation; non-finite events, window failures and pauses.
