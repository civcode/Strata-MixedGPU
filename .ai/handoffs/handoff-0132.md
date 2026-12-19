# Handoff 0132

## Tier
1

## Objective
Find what sets the restores that are followed by a non-finite event apart from the clean ones (the Human User,
2026-12-19). This is analysis of existing logs only: no build, no GPU run.

## Context
- Report 0131: three `non-finite logits (#879)` events with the new engines (`new-1`), none with the old ones. All
  three came right after a **live** restore (`conversation cache: restored N tokens (live)`), two of them within two
  tokens of the restore point (79,093 → 79,093; 99,497 → 99,499; the third at 86,836 → 87,003). Each was recovered by the
  full-prompt retry (#3465). The Human User's own event (report 0130) followed a **checkpoint** restore with the old
  engine.
- 0 against 3 is not a difference between the builds (p = 0.25). The question is the mechanism, not the build.
- What a restore does in a mixed split (`src/program/generate.cpp`): the host restores its stages' parked image, then
  asks the front stage to `Unpark` its part of the same conversation (key and token count; the front logs
  `front Drop key=... tokens=... removed=... parked=...` when the host's cache lets one go). Host stages and front
  stage must hold the same conversation at the same length; a mismatch, or a stale part on either side, would give
  bad logits right at the restore point. The host also reuses retained K/V of the conversation it ran last
  (`retained K/V reused for X of its Y tokens` when only part of it is this conversation's).
- Logs: `out/handoff-0131/runs/run-state/<run>/engine.log` (engine lines; the front stage's lines are in the same log
  or next to it), the server log, `results/<run>/` (pi output, `phases.jsonl`, pause probe). Report 0130's four
  sessions and reports 0128 / 0129's `maxperf` and `1+2*` runs ran the same park/restore path with the old engines.

## Tasks
1. Collect every `non-finite logits (#879)` event in all engine logs under `out/handoff-0128` to `out/handoff-0131`
   (initial lines only, not the recovery lines). For each, the restore before it (live or checkpoint, tokens) and the
   distance in tokens from the restore point.
2. Build one table of every restore in those logs (event-free and with event): run, build, live/checkpoint, restored
   tokens, `parked=` count, time since that conversation was parked, how many other conversations ran (and were parked
   or restored) in between, whether `retained K/V reused` was logged for it, whether a `front Drop` or eviction for its
   key or length came in between, the largest driver pause and any prompt read in between, and the front stage's lines
   for it (an `Unpark` error, a missing part).
3. Compare the restores with an event against the others on every column. Say which columns separate them, and which
   do not.
4. If a script does this, keep it in `out/handoff-0132/` and put its output table next to it.

## Hardware Test Budget
0 minutes (no GPU process).

## Completion Criteria
- The table of restores and the event list, or the reason a column could not be filled from the logs.

## Reporting
- Number of restores (live / checkpoint) and of non-finite events per run and build.
- For each event: the restore before it and every column of task 2.
- What sets the event restores apart, if anything, and what the logs cannot show (for example a missing front-stage
  line). Observed ordering is not proof of cause; say how strong each finding is.
