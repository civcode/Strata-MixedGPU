# Handoff 0115

## Tier
2

## Objective
What does `HSA_ENABLE_SDMA=0` cost? A short A/B on 2x R9700 (HIP-only), SDMA off against SDMA on, three each in
alternating order (the Human User, 2026-12-18: "First, measure what SDMA=0 actually costs ... => lets do that"). If the
cost is small, the first rule stays and the SDMA question is closed.

**First rule: `HSA_ENABLE_SDMA=0` in every run, with one exception the Human User made (`.ai/PROJECT.md`):** the three
`on-N` benchmarks below. Every other process keeps it.

## Context
- Vanilla's engine says (`src/program/generate.cpp`, near the prompt pipeline) that `HSA_ENABLE_SDMA=0` costs 10-24%
  of prompt speed. Report 0114 ran about 7,100 park/restore cycles with SDMA on without a symptom, but under far less
  swap than the 19 November crash, so SDMA on is not shown safe.
- `mixed_split/tools/bench_set.py` (Chat AI, stub-tested): `--sdma-on NAMES --override "<words>"` runs the named
  benchmarks with `HSA_ENABLE_SDMA=1` in the config copy and the environment; every other run keeps it off.
- Config and build: report 0109's `2xr9700` (HIP-only, MTP, 262K, `--kv-resident 32768`), checkout
  `out/handoff-0109/hip` (fast-forward it to this commit first, as in handoff 0110).

## Tasks
1. Dry run, then (each a fresh start, in this order):

   ```sh
   H=out/handoff-0109; C=$H/hip:$H/configs/2xr9700.json
   python3 mixed_split/tools/bench_set.py --out out/handoff-0115 --bench "--runs 3 --long 64k,128k" \
     --sdma-on on-1,on-2,on-3 \
     --override "First, measure what SDMA=0 actually costs ... => lets do that" \
     off-1=$C on-1=$C off-2=$C on-2=$C off-3=$C on-3=$C
   ```

2. Check in each `configs/<name>.json` and in each run's engine log that the value took effect (the config's `env`;
   if the engine or HIP prints its SDMA setting, quote it).
3. Exit 1 of `bench_set.py` (a symptom) is a safety stop. Run each round's after-run check as the tool does.

## Constraints
- No source changes except ordinary fixes to `bench_set.py`. Outputs in `out/handoff-0115/`. One GPU job at a time.

## Hardware Test Budget
45 minutes (six quick benchmarks of about 6 minutes each).

## Completion Criteria
- `out/handoff-0115/summary.md` and six results folders.

## Reporting
- One table, off against on: 4K / 16K / 32K / 64K / 128K prompt tok/s and chat / agent decode, each the median of
  the three runs' medians with the range of the three; the difference in percent. Ranges decide; overlapping ranges
  are "no measurable difference".
- Any kernel line, `hogged CPU` warning or failed request, per run.
