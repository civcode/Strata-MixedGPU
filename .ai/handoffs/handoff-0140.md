# Handoff 0140

## Tier
2

## Objective
Does a shorter draft raise the pipeline's guess rate enough to make it pay off? Report 0139's four runs with
`--mtp-max-t 2` instead of 4 (the Human User, 2026-12-20; his own tuning: MTP 2 best for thinking, 3 for code).
Measurement only, no code change.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0139 (`--mtp-max-t 4`, 0100's pipelined layout): 68-73% of the speculative windows were wrong; vanilla's
  guess is the whole window accepted, which with 2.2 tokens per window rarely holds. With 2 drafts the chance that all
  are accepted should be much higher, at fewer tokens per window.
- Engines: report 0139's build (`out/handoff-0139/mixed`, `339cc63bc`); the engine sources are unchanged since.

## Tasks
1. Report 0139's four configs (`ser`, `pl`, `ser-w4`, `pl-w4`, with its instrumentation in `env`, its trace paths
   renamed for this turn), with `--mtp-max-t 2` in place of `--mtp-max-t 4`. Nothing else changed. Names `ser-m2`,
   `pl-m2`, `ser-w4-m2`, `pl-w4-m2`.
2. One detached `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe` run each, fresh server, in
   that order. Confirm from the start-up lines `mtp_max=2` and, for the pipelined runs, that the suite's chat and
   agent requests decoded pipelined and wrote trace blocks.

## Hardware Test Budget
40 minutes.

## Completion Criteria
- Four quick runs with their timing and (pipelined) trace files, or the reason one is missing.

## Reporting
As report 0139, and next to its `--mtp-max-t 4` numbers:
- Per run and part (chat / agent): ms per decode window, tokens per window, and for the serial runs the split into
  front GPU, R9700, drafter, commit, rest.
- Pipelined runs, per part: speculative launches, wrong guesses / undos (share of speculative windows and of all
  windows), the stage-0 / stage-1 trace overlap.
- Quick bench (4K / 16K / 32K prompt, chat and agent decode); pipelined against serial in percent for each CPU case,
  and each `-m2` run against its 0139 counterpart.
- CPU and per-card power; non-finite events, window failures and pauses.
