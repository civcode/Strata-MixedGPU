# Handoff 0104

## Tier
2

## Objective
Find what made NVIDIA + 2x R9700 decode chat answers more slowly in report 0103 (`2-auto` chat decode 82.5 tok/s,
81.8-84.5) than in report 0102 (97.2, 96.1-98.4) and the Human User's own benchmark (98). Separate the three
candidates: the engine build, the context, and Chat AI's checkpoint fix.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (the sweep tool sets it in every variant and refuses another value).

## Context
- 0102 ran `2-auto` on the installed engines (`engine/`, `engine-front/`, built by setup) at 64K context; 0103 on
  `build-0103-*` (hand-built from `69c8e6b0e`, which adds the checkpoint fix) at 262K. Agent decode and prompt reading
  matched; chat decode fell 15%. The Human User's 262K benchmark on the installed engines had chat decode 98, so the
  context alone is not the likely cause, but it is measured anyway.
- The fix changes the one-AMD-card branch only; the two-AMD branch keeps its rule (only the callback's signature
  changed). The engine sources of `5356926ec` are the release's (no engine change since `d9a00194`).
- `chunk_sweep.py` (Chat AI, checked in a dry run only) now runs a matrix: `--engine NAME=HOST,FRONT` (repeatable)
  and `--context N` (repeatable) expand every chosen variant to `name@ENGINE@Nk`, all in every round, alternating.
  Its summary has a second table with the chat drafts accepted, each card's expert cache slots, the host's free VRAM
  after loading and the decode cache hit rate from each variant's server log.

## Tasks
1. Record the installed engines' build stamp and options (`mixed_split/tools/mixed_info.py --no-kernel`, or
   `engine/BUILD.json` and the CMake caches) and the commit they were built from.
2. Build the engine sources before the fix with the same hand-build commands as 0103, from a tree exported into
   `out/handoff-0104/src-pre/` (`git archive 5356926ec | tar -x -C ...`; no worktree, no clone), into
   `out/handoff-0104/build-pre-hip/` and `out/handoff-0104/build-pre-cuda/`. `build-0103-*` stay as they are.
3. The sweep, 3 rounds, on `out/handoff-0102/source-2.json`:
   `chunk_sweep.py --two out/handoff-0102/source-2.json --out out/handoff-0104/sweep --only 2-auto
   --engine release=engine/strata,engine-front/strata
   --engine pre=out/handoff-0104/build-pre-hip/strata,out/handoff-0104/build-pre-cuda/strata
   --engine fix=build-0103-hip/strata,build-0103-cuda/strata --context 65536 --context 262144` (18 runs).
4. If the slow variants share a build (both hand-built ones slow, the installed one fast): compare the build options
   and the build stamps of the installed and the hand-built engines and name the differences. If only `fix` is slow,
   say at which context. Do not change engine code.

## Constraints
- Change only `mixed_split/tools/chunk_sweep.py` (ordinary fixes).
- Copies of the Human User's configs only; outputs in `out/handoff-0104/`. One GPU job at a time.

## Hardware Test Budget
60 minutes (18 runs).

## Completion Criteria
- The build stamps and options of the three engine pairs in the report.
- `out/handoff-0104/sweep/summary.md` with both tables for the six variants.

## Reporting
- Both summary tables, copied into the report.
- Which factor moves chat decode (build, context, fix), judged by the ranges; differences inside the spread are "no
  measurable difference".
- With the drafts-accepted, cache-slot, free-VRAM and hit-rate columns: what changes along with chat decode.
- The differences between the build options, if the build is the factor.
