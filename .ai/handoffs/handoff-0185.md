# Handoff 0185

## Tier
1

## Objective
Does a replay with pi's own answer limit and pi's own sampling behave like the live session it was recorded from? The Human User, 2026-12-25, on this proposal: "please do".

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Our replays think too little:** 15 to 18% of the stream against 27.7% in the recording (report 0184's runs, counted the same way). Two causes are likely:
  - `replay_session.py` limited each answer to the recorded length. The server then keeps a quarter to a half of that for the answer and closes the thinking early (`serve/server.py`, #984): the limit was lowered in 72 of 73 answers and took
    effect in 5 to 12, never so in the live sessions.
  - Greedy replays, while pi samples.
- **This test takes both away:** `--length own --sampling recorded` (`b9f2cc06b`), with `--as-live`. Not run on an engine before.
- **The work:** the three live sessions of report 0183 (`out/handoff-0183/recordings/live-1` to `-3`), whole, on the same configuration and engines (1+2, report 0180's `12-live`). Their live figures and their old replays (`own-1` to `-3`)
  are there.
- With sampling every run writes something else, so the median of the three sessions counts.

## Tasks
1. `python3 -m pytest mixed_split/tests` (165). `slm read` gives a level; if the meter's service is not running, start it as in report 0181. In report 0184 the meter gave nothing in the first run: check after `real-1` that
   `system-real-1.jsonl` has about one reading a second, and tell the Human User if not.
2. **Three runs,** detached, in this order: `.ai/runs/0185-runner.py real-1`, `real-2`, `real-3`. No build.
3. **After the first ten requests of `real-1`:** its server log has no "thinking capped at N of max_tokens M" with M above 1, and its requests have no errors. Otherwise stop cooperatively and report.
4. `.ai/runs/0185-compare.py`; `system_probe.py report --idle out/handoff-0181/system-idle.jsonl` for the three runs and the three live sessions (`out/handoff-0183/pi-live-N/system-live-N.jsonl`).
5. No run is repeated or added.

## Hardware Test Budget
50 minutes of GPU runs; about 35 expected.

## Completion Criteria
- The three runs and their comparison; or where it stopped and why.

## Reporting
- **The verdict first:** the replay behaves like the live session if the median difference over the three sessions is within 5 percentage points for the share of thinking, and within 5% for thinking tok/s, tool calls tok/s and decode tok/s.
  Say which of the four hold.
- The tables of `0185-compare.py`: live, old replay and new replay per session. How many answers ran into pi's own limits?
- New tokens and reading time against live; prompt mismatches; requests with an answer more than twice as long as the recorded one.
- J/tok by the rule in `.ai/PROJECT.md`, with its footnote, for the live sessions and the new replays.
- Timed part: sound level (median, L90, loudest), per card average W, fan % (average and peak), hottest temperature; the meter's distance if the Human User gives it.
- Pauses, non-finite events, window failures, link errors, MemAvailable, after-run checks.
- Numbers only, no text of the recordings; no home paths, host or user names.
