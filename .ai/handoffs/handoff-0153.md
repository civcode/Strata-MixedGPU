# Handoff 0153

## Tier
1

## Objective
1+2 decode with the second R9700 relieved (the Human User, 2026-12-21): `c3` (report 0152) against `c3` with the
drafter on the 4070, and against that with one layer moved from the second R9700 to the first. Replays of
`session-0151`, two each. First run of the drafter on the front stage with two host cards: check the tokens first.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0152: 1+2 `c3` (the 4070 as a decode stage of its own) decodes 145.8 tok/s on `session-0151`, `m` 143.1,
  2x R9700 133.0. The overlap is real, but the last stage's launch spacing stayed at 8.8 ms against a second-R9700
  window of 7.0-7.3 ms: the second R9700 (layers 31-47, head, drafter, verdict, commit, the drafter's chain) limits
  decode. Utilisation while decoding: 4070 37%, first R9700 81%, second R9700 84%.
- `STRATA_MIXED_FRONT_DRAFTER=1` (`.ai/DIVERGENCE.md`; on `feat/pipelined-1plus1` since `eed6d4d47`, never run): the
  drafter on the front stage with any number of host cards; the host copies its rows from the last host card
  (`rows_dev`). If the 4070 cannot load it, the host keeps it (log line). The guess gate (`STRATA_MIXED_CHAIN_GATE=1`)
  at the default theta 0.2 stops only drafting no guess can use (report 0149); 0152's theta 0.4 dropped good guesses
  (MTP 2: about 70% of guesses hold). `STRATA_MIXED_FRONT_PRIO=1`: the 4070's windows above its drafter.
- Engines: report 0152's builds (`2b29d2187`). The branch head `26862cfa6` only removes `AGENTS.md`; no rebuild.
- Report 0152's token controls: `m` against `m` already exceeds the near-tie tolerance in some probes (first-output
  logprobs differ before any undo, also with no guesses). Judge the new configs against that control, not against
  zero.

## Tasks
1. Configs in `out/handoff-0153/configs/`, from report 0152's `c3`:

   | Name | Change |
   | --- | --- |
   | `c3` | - |
   | `c3d` | `STRATA_MIXED_FRONT_DRAFTER=1`, `STRATA_MIXED_CHAIN_GATE=1`, `STRATA_MIXED_FRONT_PRIO=1` |
   | `c3ds` | as `c3d`, plus `"layer_split": "32"` (the host's second card from layer 32: first R9700 15-31, second 32-47) |

   Confirm from each start the layer plan, the drafter's card (the front stage's log line that it loaded the drafter),
   the expert slots per card, resident KV, VRAM per card, the front's "window stream priority" line, and the
   "mixed decode pipeline (STRATA_MIXED_C3=1)" line. If `c3ds` cannot place the split, say why and leave it out.
2. **Tokens** (report 0152's method: `.ai/runs/0144-tokens.py`, `STRATA_MIXED_PIN_HOST_SLOTS=1`, `--adapt-swaps 0`,
   `STRATA_ROUTE_TAIL_SKIP=0`, fixed slots): `c3d` against `c3`, ordinary and with `STRATA_PIPELINE_DEBUG=1
   STRATA_PIPELINE_FORCE_MISS=3`; plus one `c3` against `c3` control. A result clearly worse than the control (more
   probes over, or larger gaps, or a first difference after the drafter's first chain rather than at the first output)
   stops the replays of that config: find where it first differs.
3. **Trace:** one short start each of `c3` and `c3d` (`STRATA_PIPELINE_DEBUG=1 STRATA_PIPELINE_TRACE=<file>`, a few
   greedy requests): the median spacing of last-stage launches, the second R9700's window time, and the time from a
   verdict to the next last-stage launch, as in report 0152.
4. **Replays** of `session-0151` (whole), `bench_set.py --tool replay --sysprobe --no-thp`, in this order: `c3`, `c3d`,
   `c3ds`, `c3ds`, `c3d`, `c3`.
5. **Quick bench** (the Human User, 2026-12-21): one call per config, in the order `c3`, `c3d`, `c3ds`:
   `bench_set.py --tool quick --bench "--long 64k,128k --think" --sysprobe --no-thp` (the default runs, 3; the default
   prompt lengths plus 64K and 128K).
6. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
95 minutes of GPU runs (70 for tasks 2-4, about 25 for the quick bench). If it runs short, drop the second `c3`
replay first; keep the quick bench.

## Completion Criteria
- The token comparison with its control, the two traces, six replays and three quick benches; or where the set stopped
  and why.

## Reporting
- Per start: layer plan, drafter's card, expert slots and VRAM per card, the log lines asked for.
- Tokens: exact / within / over for each comparison, the control beside them.
- Trace: the three medians for `c3` and `c3d`.
- Per replay: wall time, engine decode tok/s, prompt tok/s, phase table, drafts accepted, generated tokens, pipeline
  and gate counts. Per config: mean, both values, spread. In percent: `c3d` and `c3ds` against `c3`, `c3ds` against
  `c3d`; outside both spreads or not. Also against report 0152's `m` and `2x` (another day; say so).
- Quick bench per config: prompt tok/s per length (median and range of the three runs; 64K and 128K included), chat and
  agent decode; in percent `c3d` and `c3ds` against `c3`, and against report 0152's single-start 64K / 128K values
  (`2x` 5,477 / 5,792, `m` 5,199 / 5,362, `c3` 5,169 / 5,366; another day).
- Power and utilisation per card while decoding; non-finite events, window failures, pauses.
