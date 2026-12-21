# Handoff 0147

## Tier
2

## Objective
1+1 with 16 front layers, the R9700 at its real 32 GB and simulated at 16 GB, serial against c3 (the drafter on the
R9700), plus a 32 GB reference at 15 front layers (the Human User, 2026-12-21). One quick bench start and one
10-minute pi session per config. No engine change.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines: report 0145's build of `feat/pipelined-1plus1` (`8a1ee942a`), as in report 0146.
- Report 0146 (same build, 16 GB, 15 front layers, one session each): c3 with the R9700 drafter equal to serial in pi
  (+0.4%), +19.7% GPU energy per token. It is this handoff's reference for 16 GB at 15 front layers.
- A 16th front layer fits on the 4070 with all its 512 experts (report 0134: 8,192 front slots); in c3 the 4070's share
  of each window grows with it. The drafter stays on the R9700 in every config here (no room for both on the 4070 at
  16 GB).
- pi runs with thinking on; the pipeline is active (report 0138).

## Tasks
1. Five configs in `out/handoff-0147/configs/` from report 0146's `ser` / `c3r` (front reserve 300 MiB, vision on the
   CPU, shared arena, MTP 4, `auto:16384`), with only these settings changed:

   | Name | Front layers | Host reserve | `--pipeline-windows` |
   | --- | --- | --- | --- |
   | `32-fl15-ser` (reference) | 15 | 300 | 0 |
   | `32-ser` | 16 | 300 | 0 |
   | `32-c3` | 16 | 300 | 2 |
   | `16-ser` | 16 | 16550 | 0 |
   | `16-c3` | 16 | 16550 | 2 |

   The c3 configs set `STRATA_MTP_STAGE0=0`; the serial ones leave it unset. Confirm from each start the pipeline mode,
   the drafter's card, the expert slots per card, resident KV and VRAM per card.
2. **Quick bench:** one `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe` start each, in the
   order of the table.
3. **pi:** one `bench_set.py --tool pi --pi-minutes 10 --sysprobe` session each with report 0128's pi arguments, in
   the order of the table. A session that ends early is a result.
4. `phase_probe.py report`, `system_probe.py report`. Delete the `pi-agent` folders at the end.

## Hardware Test Budget
80 minutes.

## Completion Criteria
- Five quick starts and five pi sessions, or the reason one is missing.

## Reporting
- Per config from the start: pipeline mode, drafter's card, expert slots per card, resident KV, VRAM per card.
- **pi** per config: thinking and tool-call tok/s (median, p25-p75), the effective value at 35 / 65, prompt tok/s by
  new tokens read (the phase report's size table); one session each, no spread (report 0123: 0.8% / 2.6%).
- Comparisons, in percent:
  - 32 GB: `32-ser` against `32-fl15-ser` (the 16th layer), `32-c3` against `32-ser` (the pipeline);
  - 16 GB: `16-ser` and `16-c3` against report 0146's `ser` and `c3r` (the 16th layer), `16-c3` against `16-ser`;
  - 32 GB against 16 GB at 16 front layers.
- **Quick bench** per config (4K / 16K / 32K prompt, chat and agent decode), the same comparisons.
- Energy per token (GPUs, GPUs + CPU package), average power per card; non-finite events, window failures, pauses.
