# Handoff 0143

## Tier
1

## Objective
Remove the cost that makes c3's pipelined 1+1 slower than serial when every guess is wrong, then measure c3 against
serial with enough starts that the noise does not decide (the Human User, 2026-12-20). Milestone M2 of
`.ai/ROADMAP_1PLUS1.md`, second part; the drafter on the 4070 (M1) follows in its own handoff.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0142: c3 on `feat/pipelined-1plus1` (`9dfb39579`). Guessed windows run only on the 4070; prompt chunks stay
  16,384. Traced per token 9.8 ms against 11.0 serial. With `STRATA_PIPELINE_FORCE_MISS=1`, agent decode -8.5% against
  serial (three untraced starts each), which breaks the principle (parallel never slower than serial).
- Two costs in its split timing:
  - **the commit link call: 0.78-0.97 ms a window** in c3 (`PlCommit`), 0.09 ms in serial;
  - the R9700's graph 15.7-16.3 ms against 14.65 ms serial: the MTP chain now runs on the R9700 beside its verify
    windows. That is M1's subject, not this handoff's.
- Tokens: within tolerance against the same layout forced serial (`STRATA_PIPELINE_SWITCH` `pw=0`); larger gaps against
  a `--pipeline-windows 0` start, whose R9700 holds more expert slots (5,947 against 5,856). Report both again.
- Changes to vanilla's code are allowed for performance (the Human User, 2026-12-20); keep them inside
  `#if defined(STRATA_MIXED_SPLIT)` and record them in `.ai/DIVERGENCE.md`.

## Tasks
1. On `feat/pipelined-1plus1`: find what the pipelined commit call waits for (the front's window still running, its
   snapshot copy, a stream sync, the link round trip itself), with the split timing and, if needed, timing lines on
   the front side. Remove the wait where the commit does not need it (queue the commit behind the window on the front
   instead of waiting for it, as vanilla's `pl_commit_async` does locally), keeping the undo correct.
2. Rebuild both engines; CPU tests; `check_off_is_vanilla.py` 11 of 11; tokens against the same-layout serial control
   and against `--pipeline-windows 0`, as in report 0142.
3. **Measure**, 1+1 at 16 GB as in report 0142, quick bench with `--think`: three untraced fresh starts each of serial,
   c3 and c3 with `STRATA_PIPELINE_FORCE_MISS=1`, alternating; then one traced start each for the split timing.
4. Push the branch.

## Hardware Test Budget
60 minutes of GPU runs (builds not counted).

## Completion Criteria
- The commit's wait found and removed (or why it is needed), and the measurements of task 3.

## Reporting
- What the commit waited for, the change, and the commit call's time before and after.
- Tokens: both comparisons.
- Quick bench per mode: median and range of the three untraced starts' medians (4K / 16K / 32K prompt, chat and agent
  decode); c3 and forced-miss against serial in percent, with whether the ranges are apart.
- Traced split timing per window: CUDA graph kept / undone, HIP graph, HIP wait for CUDA, commit / undo link calls,
  decode wall time, tokens per window; ms per token.
- VRAM per card, expert slots; non-finite events, window failures and pauses.
