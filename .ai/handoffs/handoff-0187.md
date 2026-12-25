# Handoff 0187

## Tier
1

## Objective
Record the two new agent tasks `pi-python` and `pi-web`, 10 minutes each, on 1+2 with `c3df14-32`. The Human User, 2026-12-25: "c3df14-32 stays the default. i dont see a benefit in 12-live".

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **`c3df14-32`:** the 4070 is a pipeline stage of its own (C3) with the drafter on it (DF) and layers 0-13; 14-31 and 32-47 on the two R9700s. The runner takes report 0174's `b-late-12` with report 0176's engines and refuses anything else.
  `12-live` (split 31, in reports 0180 to 0186) and `strata-iq3_xxs-mixed-maxperf.json` are no longer used. Reports 0160 and 0176 found the splits equally fast, so the C++ sessions of report 0183 and report 0186 stay the comparison; name the
  split in the tables.
- **Report 0186:** the documents task was slower in tool calls (129.0 tok/s against 154.5 to 161.7) and faster in thinking than C++. Now code in two other languages. The recordings are for the night run.
- One run per task: a first look, not a benchmark figure.

## Tasks
1. **Before:** `python3 -m pytest mixed_split/tests` (167); `.ai/runs/0187-runner.py check` prints "c3df14-32: ..."; otherwise stop and report. No other Strata server is running and no other program has memory on the three cards beyond the desktop.
   Nothing at `~/tmp/strata-pi-work/work` and `~/tmp/strata-pi-work/pi-agent`. Start the sound level meter's service as in report 0181 if it is not running; without the meter, go on without the sound level.
2. **Two runs,** each detached in a transient user service with the user's `PATH` (as in report 0186), in this order: `.ai/runs/0187-runner.py python`, `.ai/runs/0187-runner.py web`. No build.
3. `.ai/runs/0187-compare.py`; `system_probe.py report --idle out/handoff-0181/system-idle.jsonl` for both runs and report 0186's; the timed part as in report 0186 (`0186-timed.py`).
4. **A look at pi's work, on a copy** of its project folder in `out/handoff-0187/`: which steps of the prompt it reached, and whether its own tests pass. For Python also the figures its program gives, if it gets that far, beside `reference.py`;
   for web, how many of the ten wrong bookings its rules find, if it wrote them. Nothing is repaired. The keys never go into pi's folder.
5. No run is repeated or added. The `pi-agent` copies are deleted.

## Hardware Test Budget
35 minutes of GPU runs; about 26 expected.

## Completion Criteria
- The two runs and their comparison; or where it stopped and why.

## Reporting
- **The verdict first:** does each task work, and was pi still working when it was stopped (if it ended by itself: after how many minutes)? Thinking and tool calls in tok/s beside the C++ sessions and the documents task.
- The tables of `0187-compare.py`. Answering is not compared below 1,000 tokens.
- **VRAM per card,** peak and average, in both runs and in report 0186's, beside the engine's expert slots per card.
- Anything pi did that the prompt forbids, and long waits on a tool (a server it started and waited for, for example).
- J/tok by the rule in `.ai/PROJECT.md`, with its footnote; sound level (median, L90, loudest), per card average W and fan %, hottest temperature.
- Pauses, non-finite events, window failures, link errors, MemAvailable, after-run checks.
- Numbers only; the recordings stay in `out/handoff-0187/recordings/`. No home paths, host or user names.
