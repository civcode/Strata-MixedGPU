# Handoff 0142

## Tier
1

## Objective
Milestone M2 of `.ai/ROADMAP_1PLUS1.md`, first part: make the RTX 4070 Ti SUPER pipeline stage 0 of a 1+1 split, so
that the guessed window K+1 runs on the 4070 while the R9700 verifies window K, and the R9700 computes confirmed windows
only. Try the design that leaves vanilla's loop unchanged (c2a) on the card; if it turns out larger than changing the loop
(c3), build c3. Prove the result with tokens and a forced-miss run (the Human User, 2026-12-20). The drafter stays where vanilla puts it; moving it to the 4070 is a later
milestone.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Read first: `.ai/FASTER_1PLUS1.md` (the architecture), `.ai/PLAN_1PLUS1.md` (the plan from the source, with its
  update: an empty stage 0 is more than guarded exceptions), `.ai/design/overlap-1plus1.md` (options c2a / c2b / c3),
  report 0100 (c2b, built: stage 0 = HIP layers 15-16, stage 1 = 17-47 on the same R9700) and report 0101
  (`STRATA_MIXED_SHARED_PREFILL=1`).
- Vanilla's pipelined loop (`generate.cpp`, `pipe` at about line 13318) runs guessed windows only on its front stages
  (all but the last) and makes the last stage wait for the verdict. The front process already serves `PlRun`,
  `PlCommit`, `PlUndo` with a snapshot per launch (report 0077).
- Today's 0100 layout runs guessed work on the R9700 too (its two-layer stage 0) and costs by itself: decode -11 to -13%
  without guessing, 768-token prompt chunks (reports 0138, 0139).
- The two candidate designs:
  - **c2a, an empty stage 0:** the host's stage 0 owns no layers and only passes the front's hand-off on. Obstacles
    found by reading: `Verifier::init` requires a VRAM expert tier; stage 0 is the loop's own first-stage objects
    (`wt`, `ss`, the cache), and `ss` holds the PLE history, the QSA state the verifier sizes from, and with mtp_first
    the drafter's binding.
  - **c3, the loop's stage 0 is the front stage:** the pipelined loop takes the front calls as stage 0 directly, the
    host's one local stage as stage 1. A change inside vanilla's scheduling code. **The Human User agrees (2026-12-20):
    "if we need to change the vanilla strata code to achieve more performance that's ok".** Changes stay inside
    `#if defined(STRATA_MIXED_SPLIT)` so that a build without the option is vanilla's (`check_off_is_vanilla.py`), and
    each is recorded in `.ai/DIVERGENCE.md`.
- Development measures with the quick bench and `--think` (`.ai/PROJECT.md`); no agent runs.

## Tasks
1. Work on a branch `feat/pipelined-1plus1` from this commit, in a clone under `out/handoff-0142/`.
2. **Try c2a.** stage 1 at `front_lb`, an empty stage 0 accepted where it is refused
   today, with whatever stage 0 then needs (a placeholder expert tier, a session with no layers). Build after each
   change and start the 1+1 pipelined config to see the next failure. Stop c2a when a needed change would alter vanilla
   behaviour outside `STRATA_MIXED_SPLIT`, or touch more of the loop than c3 would; then build c3 instead. Write down,
   for both, what each needed or would need.
3. **Build it** (every change inside `#if defined(STRATA_MIXED_SPLIT)`), with CPU tests where the change is host-only,
   both engines built, `check_off_is_vanilla.py` 11 of 11.
4. **Prove it** on 1+1 at 16 GB (`.ai/runs/fair-4070-vs-1plus1-16gb.md`, host reserve 16550, 15 front layers, vision on
   the CPU), with `STRATA_MIXED_SHARED_PREFILL=1` if the prompt chunks are small again:
   - greedy tokens of the pipelined mode against serial (`--pipeline-windows 0`) on the quick suite's chat and agent
     prompts with `--think`: equal, up to the CPU-rounding near-ties vanilla allows (`.ai/RC.md`);
   - `STRATA_PIPELINE_FORCE_MISS=1` (every guess wrong): decode not slower than serial;
   - the pipeline trace (`STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_TRACE`) and the split timing: guessed windows run
     on the 4070 only; the R9700 runs no guessed layer work;
   - quick bench with `--think`, serial against pipelined, one traced and one untraced start each.
5. Push the branch; Chat AI reviews and merges.

## Hardware Test Budget
60 minutes of GPU runs (builds not counted).

## Completion Criteria
- c2a or c3 built and proved as in task 4, or the point where neither could be finished and why.

## Reporting
- c2a and c3: what each needed or would need (files, functions, guarded or not), and why the built one is smaller.
- The changes, with their places; the test results; `check_off_is_vanilla.py`.
- Token comparison, the forced-miss result, the trace's evidence of where guessed windows ran.
- Quick bench (4K / 16K / 32K prompt, chat and agent decode), serial against pipelined; expert slots per stage, prompt
  chunk cap, VRAM per card; the split timing per window.
- Non-finite events, window failures and pauses.
