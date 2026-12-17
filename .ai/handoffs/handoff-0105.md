# Handoff 0105

## Tier
2

## Objective
Find which setting makes NVIDIA + 2x R9700 decode chat answers about 15% more slowly at 262K context than at 64K
(report 0104: 97.8 against 82.9 tok/s on the same engines; agent decode and prompt reading unchanged).

**First rule: `HSA_ENABLE_SDMA=0` in every run** (the sweep tool sets it in every variant and refuses another value).

## Context
- Report 0104 ruled out the build and the checkpoint fix. Along with the context, the front stage's expert cache
  dropped from 7,680 to 7,513 slots (it no longer holds all of its layers' profiled experts), and the host's free VRAM
  from 12,912 to 11,748 MiB.
- The source config (`out/handoff-0102/source-2.json`, setup's options) has `--kv-resident 32768`: KV streaming, the
  whole K/V in pinned RAM and 32,768 cells per attention layer in VRAM, so its cost grows with the context. The
  Human User's own configs use `--kv-resident 0` (all of the K/V in VRAM) and decode chat at about 98 at 262K, with
  the front stage at 7,680 slots.
- `chunk_sweep.py` (Chat AI, dry run only) gained `--variant NAME=BASE:FLAG VALUE[,...]`: a base variant's config with
  engine options set; `front:FLAG VALUE` sets the front stage's `--front-arg FLAG --front-arg VALUE`.

## Tasks
1. The sweep, 3 rounds, the installed engines (the source config's), on `out/handoff-0102/source-2.json`:

   ```sh
   python3 mixed_split/tools/chunk_sweep.py --two out/handoff-0102/source-2.json --out out/handoff-0105/sweep \
     --only ctx64,ctx256,ctx256-kvr0,ctx256-fres300 \
     --variant "ctx64=2-auto:--max-context 65536" \
     --variant "ctx256=2-auto:--max-context 262144" \
     --variant "ctx256-kvr0=2-auto:--max-context 262144,--kv-resident 0" \
     --variant "ctx256-fres300=2-auto:--max-context 262144,front:--vram-reserve-mib 300"
   ```

   (Do not pass `--max-context` or `--context`: they would override the variants' contexts.)
2. For each variant, quote from one run's engine log what the K/V setup and both processes' expert caches report at
   start (the KV streaming line or its absence, the expert-cache lines of the front stage and of each AMD card).
3. If `ctx256-kvr0` does not start (the K/V does not fit), that is a result: keep the log and name the reason.

## Constraints
- Change only `mixed_split/tools/chunk_sweep.py` (ordinary fixes). Copies of configs only; outputs in
  `out/handoff-0105/`. One GPU job at a time.

## Hardware Test Budget
40 minutes (12 runs).

## Completion Criteria
- `out/handoff-0105/sweep/summary.md` with both tables for the four variants, and the start-up lines of task 2.

## Reporting
- Both tables, copied into the report, and the start-up lines.
- Which variant brings chat decode at 262K back to the 64K level (ranges), and what it costs in prompt speed, agent
  decode or expert slots. Differences inside the spread are "no measurable difference".
