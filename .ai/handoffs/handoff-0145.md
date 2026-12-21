# Handoff 0145

## Tier
1

## Objective
Three questions on `feat/pipelined-1plus1` after report 0144, the drafter on the RTX 4070 Ti SUPER (the Human User,
2026-12-21):
1. A same-layout token check for the drafter move: pin the R9700's expert slots, so that the gaps up to 4.47 nat can be
   told apart from layout effects.
2. Why the chain takes about 5.8 ms on the 4070 (2.5 ms on the R9700), and how to keep it off the critical path after
   a wrong guess.
3. MTP 2 with the drafter on the 4070.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0144 (`2cdc19d04`, link protocol 5): `STRATA_MTP_STAGE0=1` puts the drafter on the front stage; its state is
  cleared on park, restore and checkpoints. The R9700 gains about 570 expert slots, its c3 verify graph drops to the
  serial level (15.0 ms); prompts +3.5 to +9.9% (apart); decode within the noise. The chain runs at default priority on
  the front (vanilla's highest priority there was slower: 11.54 against 9.81 ms per token). The front window grows from
  4.3 to 6.7 ms with the chain beside it; the R9700 waits 5.1 ms instead of 3.1.
- About 7 of 10 guesses are wrong (reports 0139, 0142). After a wrong guess the real next window needs its chain and
  then the 4070's window, one after the other, before the R9700 can go on.
- Tokens: every pair compared in 0144 had different R9700 slot counts; an explicit `--expert-cache` count was taken by
  the front but not by the host, which sized its cache itself. The token gate is the same-layout comparison (the Human
  User, 2026-12-20; roadmap M2).
- Changes to vanilla's code are allowed for performance (the Human User, 2026-12-20); inside
  `#if defined(STRATA_MIXED_SPLIT)`, recorded in `.ai/DIVERGENCE.md`; `check_off_is_vanilla.py` all files.

## Tasks
1. **Pinned slots:** find why the host ignores an explicit expert-cache count in this layout and make it honour one
   (the smallest change; a guarded test switch is fine). Then compare tokens with the R9700 at the same slot count:
   4070 drafter against R9700 drafter, in serial and in c3, the quick suite's chat and agent prompts with `--think`,
   near-tie tolerance of `.ai/RC.md`. If a gap stays over the tolerance on the same layout, find where the runs first
   differ before going on.
2. **The chain's 5.8 ms:** with the split timing and the pipeline trace, split it into the rows' way to the 4070, the
   chain's GPU time, and the time it shares the 4070 with a window (which one: a guessed window, the real one). Then
   keep the chain and the real window off each other's way after a wrong guess. Candidates: vanilla's
   `STRATA_PIPELINE_DOOM_SKIP` (skips the rest of a doomed guessed window), a higher priority only for a chain on the
   critical path, or ordering the chain before a guessed launch on the 4070. Measure each tried change with one traced
   start; keep what helps.
3. **MTP 2:** with the best result of task 2, `--mtp-max-t 2` against 4, drafter on the 4070, in c3.
4. **Measure**, 1+1 at 16 GB as in report 0144: three untraced fresh starts each, alternating, of serial with the
   R9700 drafter (the reference), c3 with the 4070 drafter at MTP 4 and at MTP 2; one traced start each.
5. CPU tests; both engines built; `check_off_is_vanilla.py`; push the branch.

## Hardware Test Budget
75 minutes of GPU runs (builds not counted).

## Completion Criteria
- The same-layout token comparison, the chain's time explained and any kept change measured, and task 4's starts; or
  the point where a task stopped and why.

## Reporting
- How the slots were pinned; the same-layout tokens (exact, within tolerance, over), and for any gap over the
  tolerance where the runs first differ.
- The chain's time split; each change tried, its traced result, which were kept.
- Quick bench per mode: median and range of the three untraced starts (4K / 16K / 32K prompt, chat and agent decode),
  each c3 mode against serial in percent, with whether the ranges are apart.
- Traced split timing per window: front window kept / undone, chain, HIP graph, HIP wait, link calls, decode wall,
  tokens per window, ms per token; guess rate.
- VRAM per card, expert slots; non-finite events, window failures and pauses.
