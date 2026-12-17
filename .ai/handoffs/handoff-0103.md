# Handoff 0103

## Tier
2

## Objective
Build and check Chat AI's fix for the checkpoint failure of report 0102 (NVIDIA + one AMD card with more than one
prompt chunk), then measure the prompt chunk for one AMD card with lent chunks (`auto:8192`, `auto:16384`), at the
context setup writes.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (the sweep tool sets it in every variant and refuses another value).

## Context
- **The failure (report 0102):** with one AMD card, the front stage reads the next prompt chunk ahead while the AMD
  card reads the current one. A checkpoint at the chunk's end (`checkpoint_at` in the single-stage `on_chunk`) then
  asks the front stage for its part at `done`, but the front stage already holds the next chunk: "saving a
  conversation checkpoint failed", the request ends. With `--prefill auto` a 32K suite prompt is one chunk, so the
  suite never showed it; any prompt longer than one chunk does (a 64K prompt at the default `auto`, or fixed 8K/16K).
  With two AMD cards the read-ahead already stops at a checkpoint (`pf_snapshot_due`, set in the layer-split branch).
- **The fix (Chat AI, `src/program/generate.cpp`, inside `STRATA_MIXED_SPLIT`; not built, not run):**
  `MixedSplitHost::pf_snapshot_due` now takes the chunk's length too, and the single-stage branch sets it with
  `on_chunk`'s periodic and tail rules, so the front stage reads no chunk ahead past a checkpoint. The layer-split
  branch's rule is unchanged. `check_off_is_vanilla.py`: 6 of 6.
- **Lent vs fixed chunks:** `--prefill N` takes the chunk buffers from the expert cache for good (report 0102's fixed
  variants lost decode: chat 65 and 53 against 97 tok/s); `auto:N` lends them per prompt, up to N. `chunk_sweep.py`
  gained `1-auto8k` and `1-auto16k`, `--max-context`, `--host-exe`/`--front-exe`, and a failed-request count per
  variant in the summary (report 0102: the sweep counted failed 32K requests as runs).

## Tasks
1. Build both engines from this commit into `build-0103-hip/` and `build-0103-cuda/` with the commands of
   `docs/MIXED_SPLIT.md`, "Build by hand" (the HIP build as setup makes it: `-DSTRATA_MMQ=ON -DSTRATA_PREFILL_MMQ=ON`).
   Do not replace `engine/` or `engine-front/`.
2. Reuse `out/handoff-0102/source-2.json` as the source config.
3. Check the fix: `chunk_sweep.py --two out/handoff-0102/source-2.json --out out/handoff-0103/check --host-exe
   build-0103-hip/strata --front-exe build-0103-cuda/strata --max-context 262144 --only 1-8k,2-auto --rounds 1`.
   `1-8k` must read the 32K prompt without a failed request; `2-auto` shows the two-AMD path still works.
4. The sweep, 3 rounds, same exes and context: `--only 2-auto,1-auto,1-auto8k,1-auto16k,1-8k,hip-1 --out
   out/handoff-0103/sweep`.
5. Fix ordinary problems in the tool; a build or engine error caused by the fix is a finding: report it with the
   log, and do not redesign the fix.

## Constraints
- Change only `mixed_split/tools/chunk_sweep.py`, and `src/program/generate.cpp` where the fix does not build (a
  compile error: the smallest correction, inside `STRATA_MIXED_SPLIT`).
- Copies of the Human User's configs only; outputs in `out/handoff-0103/`. One GPU job at a time.

## Hardware Test Budget
60 minutes (the check: 2 runs; the sweep: 18 runs).

## Completion Criteria
- Both engines built from this commit; the check run of `1-8k` reads 16K and 32K prompts with no failed request.
- `out/handoff-0103/sweep/summary.md` with every variant that started, its failed-request count and effective prompt
  rows.

## Reporting
- The check's result (failed requests before and after: report 0102's `1-8k` vs now).
- The sweep table, copied into the report.
- For one AMD card: does `auto:8192` or `auto:16384` read 16K and 32K prompts faster than `auto` without losing decode
  (ranges overlap = no measurable difference)? How does the best compare with `hip-1`? Which value should setup write
  for one AMD card?
- `2-auto` at 262K context against report 0102's 64K numbers, as a check that nothing else moved.
