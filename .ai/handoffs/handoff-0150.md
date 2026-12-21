# Handoff 0150

## Tier
2

## Objective
The target check on the same work (the Human User, 2026-12-21): the 4070 alone against 1+1 at 16 GB (`c3r` and the
gate's `g4`), two replays each of report 0149's slice, alternating; plus one replay of `g4` without the front window
priority, to separate it from the gate. No engine change.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- The target (`.ai/PROJECT.md`): 1+1 reads prompts faster than the 4070 alone with decode on par (inside the spread).
  The 4070 alone has only been measured in live pi sessions on another night (report 0133, `nv-fair`).
- Report 0149: one 36-request replay each; engine decode `c3r` 108.1, `g4` 109.3 tok/s; prompts +4.5% for `g4`.
  `g4` = the drafter on the 4070 with the guess gate at theta 0.4 and `STRATA_MIXED_FRONT_PRIO=1`.
- Engines: report 0149's builds (`out/handoff-0149/{hip,cuda}/strata`, `13ec5348b`). The later branch head
  `072388d3b` changes only the gate's log label; no rebuild.

## Tasks
1. Configs in `out/handoff-0150/configs/`:

   | Name | From | Change |
   | --- | --- | --- |
   | `nv` | 0133 `nv-fair` | its engine: 0149's CUDA build |
   | `c3r` | 0149 `c3r` | - |
   | `g4` | 0149 `g4` | - |
   | `g4-np` | 0149 `g4` | without `STRATA_MIXED_FRONT_PRIO` |

   `STRATA_DECODE_TIMING=1` in every `env` (as in 0149). Confirm from each start the cards in use, the drafter's card,
   the expert slots per card, resident KV, and in `g4` the front's "window stream priority" line (none in `g4-np`).
2. Replays with `bench_set.py --tool replay --bench "<recording> --limit 36" --sysprobe --no-thp ...`, the recording
   and slice of report 0149, in this order: `nv`, `c3r`, `g4`, `nv`, `c3r`, `g4`, `g4-np`.
3. `replay_session.py summary` over all seven; `system_probe.py report`.

## Hardware Test Budget
60 minutes of GPU runs.

## Completion Criteria
- Seven replays, or the point where the set stopped and why. If the budget runs short, drop `g4-np` first.

## Reporting
- Per replay: wall time, engine decode tok/s, prompt tok/s (by new tokens read), the phase table, drafts accepted,
  generated tokens; for the 1+1 runs the pipeline lines and the gate's counts.
- Per config with two replays: mean and both values, and the spread in percent.
- In percent: `c3r` and `g4` against `nv` (decode and prompt), `g4` against `c3r`, `g4-np` against `g4`; say for each
  whether the difference is outside the two configs' spreads.
- Average power and utilisation per card while decoding and while reading prompts; VRAM per card; CPU package power;
  non-finite events, window failures, pauses.
