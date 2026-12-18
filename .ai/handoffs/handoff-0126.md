# Handoff 0126

## Tier
2

## Objective
The 15-minute pi agent test (report 0123's task) on 2x R9700 with vanilla v0.2.34 and with 0.2.15, one session each
(the Human User, 2026-12-18), so the two releases can be compared on agent work per phase.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0125: v0.2.34 clone and HIP engine in `out/handoff-0125/v0234-hip`, its config `out/handoff-0125/2xr9700.json`
  (MTP); 0.2.15 is report 0109's `out/handoff-0109/configs/2xr9700.json`.
- `bench_set.py --tool pi --serve-from-checkout` (Chat AI; unit-tested only) starts each run's server from its own
  checkout, as the quick checks of report 0125 did, and drives pi and `phase_probe.py` as in report 0123.
- `phase_probe.py` reads `/metrics` "live" (state, phase, generated) and keeps the whole block. If v0.2.34's server
  names these fields differently, adapt `phase_probe.py` so both runs are measured the same way.

## Tasks
1. Run both sessions, detached:

   ```sh
   H=out/handoff-0109; N=out/handoff-0126
   mkdir -p $N
   setsid nohup python3 mixed_split/tools/bench_set.py --out $N --tool pi --serve-from-checkout \
     --pi-prompt .ai/runs/pi-sysgpu/prompt.md --pi-template .ai/runs/pi-sysgpu/project --pi-minutes 15 \
     --pi-args "--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session" \
     2x-0215=.:$H/configs/2xr9700.json 2x-0234=out/handoff-0125/v0234-hip:out/handoff-0125/2xr9700.json \
     > $N/set.out 2>&1 < /dev/null &
   ```

2. After the first session, check that `phases.jsonl` has polls in the writing phases; after the second, the same for
   v0.2.34.
3. `phase_probe.py report 2x-0215=... 2x-0234=... --markdown $N/phases.md`.

## Hardware Test Budget
45 minutes.

## Completion Criteria
- `summary.md`, `finished`, two results folders and `phases.md`, or the reason one is missing.

## Reporting
- `phases.md`'s tables, and per phase v0.2.34 against 0.2.15 in percent, with report 0123's run-to-run spread on one
  R9700 (0.8% thinking, 2.6% tool calls) as the yardstick.
- Drafts accepted / offered, requests, the largest prompt, and the effective options each engine reported.
