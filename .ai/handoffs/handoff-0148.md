# Handoff 0148

## Tier
2

## Objective
1+1 at 16 GB with 16 front layers, serial and c3 (the drafter on the R9700), each with and without vanilla's
cost-aware MTP window (`STRATA_SPEC_COST=1`) (the Human User, 2026-12-21). One quick bench start and one 10-minute pi
session per config. No engine change.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- The target (`.ai/PROJECT.md`): faster prompt reading than the 4070 alone with decode on par. At 16 GB decode is 2-4%
  behind (report 0147: pi effective 107.5 serial, 110.4 c3; the 4070 alone 112.4 in report 0133). 1+1 loses more in
  thinking (-3 to -7%) than in tool calls (0 to -5%).
- MTP 4 is fixed. Thinking accepts fewer drafts per window than tool calls, so it pays for more rejected draft rows and
  more windows per token, each with the split's fixed hand-off cost.
- `STRATA_SPEC_COST=1` (vanilla, off by default; `include/strata/spec/draft_policy.hpp`, "COST-AWARE MTP WINDOW"): the
  drafter proposes one token at a time and stops when another draft is not worth its measured cost (draft probability
  against this machine's measured round time per window size). `--mtp-max-t 4` stays the upper limit. The output is
  unchanged; only which drafts are verified changes. The measured round time includes the hand-off, so the rule sees
  the split's cost.
- Engines: report 0145's build of `feat/pipelined-1plus1` (`8a1ee942a`), as in reports 0146 and 0147.
- pi runs with thinking on; the pipeline is active (report 0138).

## Tasks
1. Four configs in `out/handoff-0148/configs/` from report 0147's `16-ser` / `16-c3` (16 front layers, host reserve
   16550, front reserve 300 MiB, vision on the CPU, shared arena, MTP 4, `auto:16384`), with only this changed:

   | Name | From | `STRATA_SPEC_COST` |
   | --- | --- | --- |
   | `ser` | `16-ser` | unset |
   | `ser-cost` | `16-ser` | `1` |
   | `c3` | `16-c3` | unset |
   | `c3-cost` | `16-c3` | `1` |

   Confirm from each start the pipeline mode, the drafter's card, the expert slots per card, resident KV and VRAM per
   card, and that `STRATA_SPEC_COST=1` reached the HIP host process in the `-cost` configs (its environment).
2. **Quick bench:** one `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe` start each, in the
   order of the table.
3. **pi:** one `bench_set.py --tool pi --pi-minutes 10 --sysprobe` session each with report 0128's pi arguments, in
   the order of the table. A session that ends early, or that spends its time on something other than writing code
   (report 0147's `32-fl15-ser`), is a result; say so.
4. `phase_probe.py report`, `system_probe.py report`. Delete the `pi-agent` folders at the end.

## Hardware Test Budget
60 minutes.

## Completion Criteria
- Four quick starts and four pi sessions, or the reason one is missing.

## Reporting
- Per config from the start: pipeline mode, drafter's card, expert slots per card, resident KV, VRAM per card, the
  `STRATA_SPEC_COST` check.
- **pi** per config: thinking and tool-call tok/s (median, p25-p75, and the stall-inclusive means), the effective value
  at 35 / 65, drafts accepted / offered and tokens per window by phase where the telemetry has them, prompt tok/s by
  new tokens read; one session each, no spread (report 0123: 0.8% / 2.6%).
- Comparisons, in percent: `ser-cost` against `ser`, `c3-cost` against `c3`, `c3` against `ser`, `c3-cost` against
  `ser-cost`; and every config against the 4070 alone in report 0133 (thinking 90.5, tool calls 124.1, effective
  112.4; another night and build, say so).
- **Quick bench** per config (4K / 16K / 32K prompt, chat and agent decode), the same comparisons.
- Average power and utilisation per card while thinking and while writing tool calls; non-finite events, window
  failures, pauses. Energy per token only as a side note.
