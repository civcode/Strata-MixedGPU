# Handoff 0129

## Tier
2

## Objective
Three changes on report 0128's agent benchmark (the Human User, 2026-12-19), three 15-minute pi sessions each, in
alternating order, each compared with its report 0128 counterpart:

| Name | Config | Change |
| --- | --- | --- |
| `2xr9700-serial` | 0128's `2xr9700.json` | `--pipeline-windows 0` (serial windows) |
| `maxperf-hwq2` | 0128's `maxperf.json` | env `GPU_MAX_HW_QUEUES=2` |
| `1+2-stage0` | 0128's `1+2.json` | env `STRATA_MTP_STAGE0=0` (the drafter on the last card) |

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0128: same engines (report 0127's build), task (`.ai/runs/pi-sysgpu/`), pi options and configs
  (`out/handoff-0128/configs/`). Run this set the same way so the comparison holds: a separate user service, `--no-thp`
  for every run, and the memory-pressure watchdog of report 0128.
- `2xr9700`: setup's config has no `--pipeline-windows`; on two gfx12 cards the engine turns pipelining on by itself
  when the draft head's subset file exists (report 0106 shows its line `--pipeline-windows 2 is on by default`), so
  report 0128's `2xr9700` most likely ran pipelined. This variant runs the serial loop instead (the Human User,
  2026-12-19); in report 0106 serial had the best agent decode on 2x R9700 (103.8 against 95.5 tok/s, wide range).
- Report 0095: `GPU_MAX_HW_QUEUES=2` removed a hardware-queue conflict on the last card in 1+2 (+14-19% after a
  compaction); `STRATA_MTP_STAGE0=0` was 131.7 against 117.2 tok/s with the drafter on the first card.

## Tasks
1. Write `out/handoff-0129/configs/`: `2xr9700-serial.json`, `maxperf-hwq2.json` and `1+2-stage0.json` as copies of 0128's
   configs with only the change above (env entries added to `"env"`).
2. Check report 0128's three `2xr9700` server logs for the engine's pipelining line and its draft-layer line.
3. Nine sessions, `2xr9700-serial-1 maxperf-hwq2-1 1+2-stage0-1 2xr9700-serial-2 ...`, with `bench_set.py --out
   out/handoff-0129/runs --tool pi`, the pi options of report 0128, each as
   `NAME-N=out/handoff-0127/mixed:out/handoff-0129/configs/NAME.json`.
4. `phase_probe.py report` over the nine runs and, for the comparison, over them together with report 0128's
   `2xr9700`, `maxperf` and `1+2` runs (`--markdown out/handoff-0129/phases.md`).

## Hardware Test Budget
180 minutes.

## Completion Criteria
- The three configs, `summary.md`, `finished`, nine results folders and `phases.md`, or the reason one is missing.

## Reporting
- Per variant, median of three and the range: thinking and tool-call tok/s, drafts accepted / offered, stalled
  seconds, requests; and against its 0128 counterpart in percent per phase, saying where the ranges overlap.
- The effective tok/s of each variant and of its 0128 counterpart: 1 / (0.348 / thinking + 0.652 / tool calls),
  with the medians.
- From the engine logs: whether report 0128's `2xr9700` already ran pipelined, and where each variant's draft layer
  was loaded.
