# Handoff 0146

## Tier
2

## Objective
Decide what of the pipelined 1+1 is worth keeping, on clean numbers: serial, c3 with the drafter on the R9700, and c3
with the drafter on the RTX 4070 Ti SUPER, each with the R9700 simulated at 16 GB and at its real 32 GB, measured with
the quick bench **and the pi agent benchmark** (the Human User, 2026-12-21: "the quick bench is not conclusive wrt
decode speed"). A night run. No engine change.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines: report 0145's build of `feat/pipelined-1plus1` (`8a1ee942a`; c3, the drafter on the front with
  `STRATA_MTP_STAGE0=1`, link protocol 5). Its token checks hold with frozen expert residents (report 0145).
- Reports 0143-0145, quick bench at 16 GB against serial: c3 with the R9700 drafter agent +8.2% (overlap), traced 9.88
  against 10.47 ms per token; c3 with the 4070 drafter prompts +1 to +6% (apart), agent -9.9% (overlap), traced 10.64
  against 10.12. Quick-bench decode scatters too much to decide.
- pi runs with thinking on, so the model card adds no repetition penalty and the pipeline is active (report 0138).
- The base config: report 0145's 1+1 (15 front layers, front reserve 300 MiB, vision on the CPU, shared arena, MTP 4,
  `auto:16384`, its speculation settings).

## Tasks
1. Six configs in `out/handoff-0146/configs/` from report 0145's base, nothing else changed:

   | Name | Host reserve | `--pipeline-windows` | Drafter |
   | --- | --- | --- | --- |
   | `16-ser` | 16550 (simulated 16 GB) | 0 | R9700 (no `STRATA_MTP_STAGE0`) |
   | `16-c3r` | 16550 | 2 | R9700 (`STRATA_MTP_STAGE0=0`) |
   | `16-c3n` | 16550 | 2 | 4070 (`STRATA_MTP_STAGE0=1`) |
   | `32-ser` | 300 (the whole card, the 4070's reserve rule) | 0 | R9700 |
   | `32-c3r` | 300 | 2 | R9700 (`STRATA_MTP_STAGE0=0`) |
   | `32-c3n` | 300 | 2 | 4070 (`STRATA_MTP_STAGE0=1`) |

   Confirm from each start: the drafter's card, the pipeline mode, expert slots per card, resident KV.
2. **Quick bench:** `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe`, three rounds of all six,
   alternating, fresh server each.
3. **pi:** `bench_set.py --tool pi --pi-minutes 15 --sysprobe` with report 0128's pi arguments, three rounds of all six,
   alternating (`16-ser-1 16-c3r-1 16-c3n-1 32-ser-1 32-c3r-1 32-c3n-1 16-ser-2 ...`). A session that ends early is a
   result. Check after the first round that every run's `phases.jsonl` has writing-phase polls.
4. `phase_probe.py report`, `agent_table.py` (with `normalized`), `system_probe.py report`. Delete the `pi-agent`
   folders at the end.

## Hardware Test Budget
420 minutes.

## Completion Criteria
- The six configs' quick bench and pi sessions (three each), or the reason one is missing.

## Reporting
- Per config from the starts: the drafter's card, pipeline mode, expert slots per card, resident KV, VRAM per card.
- **pi** per config: thinking and tool-call tok/s (median, range), the effective value at 35 / 65 (time-weighted,
  stalls included), the normalized session time; each c3 config against its size's serial in percent, with whether the
  difference exceeds the spread between runs.
- **Quick bench** per config: median and range of the three starts (4K / 16K / 32K prompt, chat and agent decode),
  against its size's serial.
- 16 GB against 32 GB for each mode.
- Energy per token (GPUs, GPUs + CPU package), per-card power and junction temperature, RAM and swap.
- Non-finite events, window failures, pauses, sessions that ended early.
