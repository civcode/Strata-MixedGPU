# Handoff 0139

## Tier
2

## Objective
Step 0 of `.ai/PIPELINE_1PLUS1.md` again, so that the pipeline actually decodes: report 0138's four runs with the
quick bench's `--think` (the Human User, 2026-12-20: `--think` is the default for development). Measurement only.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0138: the quick suite runs thinking off by default; the server then adds the model card's instruct sampling
  (`presence_penalty 1.5`), and vanilla decodes a request with penalties serially, so the pipelined runs never
  speculated. With `--think` the suite keeps `temperature 0` and the thinking sampling has no penalty.
- This commit also moves the pipelined front stage's main thread to the first core's SMT sibling (`f97076ead`; report
  0138 found it on CPU 15, beside the host's last pool core). Not built yet.

## Tasks
1. Build this commit in a fresh clone `out/handoff-0139/mixed` as report 0137 did; run `mixed_split_tests` and
   `check_off_is_vanilla.py`.
2. Report 0138's four configs (`ser`, `pl`, `ser-w4`, `pl-w4`, with its instrumentation in `env`) with this build's
   engines; nothing else changed.
3. One detached `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe` run each, fresh server, in the
   order `ser`, `pl`, `ser-w4`, `pl-w4`. Confirm from the pipelined runs' logs that decode was pipelined (no serial
   fallback line for the suite's requests) and that the trace files were written. Thread placement of both processes
   from the start-up lines.

## Hardware Test Budget
40 minutes (the build not counted).

## Completion Criteria
- The build, the two checks, four quick runs with their timing and (pipelined) trace files, or the reason one is
  missing.

## Reporting
As report 0138, now with the decode trace:
- Per run and per part (chat / agent): ms per decode window (front GPU, link, each HIP stage, ready wait, drafter,
  commit / emit, rest), tokens per window.
- Pipelined runs, per part: speculative windows launched, wrong guesses and undos (share of windows), snapshot time per
  window, how long the front stage's speculative window overlapped the R9700's window.
- Quick bench (4K / 16K / 32K prompt, chat and agent decode); pipelined against serial in percent for each CPU case.
- Thread placement; VRAM per card, expert slots per stage, the drafter's card, prompt chunk cap; CPU and per-card
  power; non-finite events, window failures and pauses.
