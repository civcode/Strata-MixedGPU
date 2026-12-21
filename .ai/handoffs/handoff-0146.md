# Handoff 0146

## Tier
2

## Objective
A one-hour check of the pipelined 1+1 at 16 GB on agent work (the Human User, 2026-12-21: "the quick bench is not
conclusive wrt decode speed"; at most one hour, 10-minute agent sessions): serial, c3 with the drafter on the R9700,
and c3 with the drafter on the RTX 4070 Ti SUPER, one quick bench and one pi session each. No engine change.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines: report 0145's build of `feat/pipelined-1plus1` (`8a1ee942a`; c3, the drafter on the front with
  `STRATA_MTP_STAGE0=1`, link protocol 5).
- Reports 0143-0145, quick bench at 16 GB against serial: c3 with the R9700 drafter agent +8.2% (overlap), traced 9.88
  against 10.47 ms per token; c3 with the 4070 drafter prompts +1 to +6% (apart), agent -9.9% (overlap), traced 10.64
  against 10.12.
- pi runs with thinking on, so no repetition penalty and the pipeline is active (report 0138).
- One session per mode: a first look, no spread. The Human User chose this over two sessions of two modes.

## Tasks
1. Three configs in `out/handoff-0146/configs/` from report 0145's base (15 front layers, host reserve 16550, front
   reserve 300 MiB, vision on the CPU, shared arena, MTP 4, `auto:16384`), nothing else changed:
   - `ser`: `--pipeline-windows 0`, the drafter on the R9700 (no `STRATA_MTP_STAGE0`);
   - `c3r`: `--pipeline-windows 2`, `STRATA_MTP_STAGE0=0`;
   - `c3n`: `--pipeline-windows 2`, `STRATA_MTP_STAGE0=1`.
   Confirm from each start the drafter's card, the pipeline mode and the expert slots per card.
2. **Quick bench:** one `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe` start each, in the
   order `ser`, `c3r`, `c3n`.
3. **pi:** one `bench_set.py --tool pi --pi-minutes 10 --sysprobe` session each with report 0128's pi arguments, in the
   order `ser`, `c3r`, `c3n`. A session that ends early is a result.
4. `phase_probe.py report`, `agent_table.py` (with `normalized`), `system_probe.py report`. Delete the `pi-agent`
   folders at the end.

## Hardware Test Budget
60 minutes.

## Completion Criteria
- Three quick starts and three pi sessions, or the reason one is missing.

## Reporting
- Per config from the start: the drafter's card, pipeline mode, expert slots per card, VRAM per card.
- **pi** per config: thinking and tool-call tok/s (median, p25-p75), the effective value at 35 / 65 (time-weighted,
  stalls included), the normalized session time; `c3r` and `c3n` against `ser` in percent. Say that one session each
  gives no spread; report 0123 measured 0.8% (thinking) and 2.6% (tool calls) between 15-minute sessions of one config.
- **Quick bench** per config (4K / 16K / 32K prompt, chat and agent decode), against `ser`.
- Energy per token (GPUs, GPUs + CPU package); non-finite events, window failures, pauses.
