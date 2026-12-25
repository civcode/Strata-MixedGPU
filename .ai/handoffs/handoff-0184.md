# Handoff 0184

## Tier
1

## Objective
Does our benchmark environment slow the engine down? The Human User, 2026-12-25, on the plan "once as in our benchmark, once as you do it, with nothing but your script, and each twice, alternating": "lets do this. and also
use my setup ... for the test as well."

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- His own live session on 1+2 decoded 146.2 tok/s. All eight comparable live sessions in our benchmark were slower, in thinking and in tool calls (reports 0128, 0133, 0183). The share of thinking explains the smaller part.
- **What our benchmark does and he does not:** `--no-thp` (transparent huge pages off for the server and the engines) and `system_probe.py` (CPU, memory per process, power, sound, four times a second).
- **`plain`** leaves both out. His phase script runs in every replay, as in his session. The memory-pressure watchdog stays on; it reads one line a second. The Human User's word for `plain`: the rule to run long jobs with
  `--no-thp` does not hold for these four runs.
- **Not covered:** the recording proxy and pi itself run only in live sessions.
- **Two setups:** `set`, setup's 1+2 (report 0180's `12-live`, report 0176's engines), and `usr`, a copy of the Human User's `strata-iq3_xxs-mixed-maxperf.json` (15 front layers, `build-0093-*`). His file is read only.
- **The work:** the agent-session slice (`session-0156b`, `--start 110 --limit 73`), greedy, `--as-live`: nearly the same text in every run, so small differences show. The two setups are compared on the same work.

## Tasks
1. `python3 -m pytest mixed_split/tests` (164). No server of the Human User running, no other jobs.
2. **Eight runs**, detached, in this order: `.ai/runs/0184-runner.py NAME` with `set-bench-1 set-plain-1 usr-bench-1 usr-plain-1 set-plain-2 set-bench-2 usr-plain-2 usr-bench-2`. No build.
3. **After `set-plain-1`:** `/proc/PID/status` of an engine during the run shows `THP_enabled: 1`, in `set-bench-1` `0`, and no `system_probe.py` runs beside `plain`. **After `usr-bench-1`:** its log has no `pin=... ignored` and the requests
   read about as many new tokens as in `set-bench-1`; if the older engine does not take the pinned state, leave out the remaining `usr` runs and say so.
4. `.ai/runs/0184-compare.py`.
5. No run is repeated or added.

## Hardware Test Budget
80 minutes of GPU runs; about 65 expected.

## Completion Criteria
- The eight runs and their comparison; or where it stopped and why.

## Reporting
- **The verdict first, per setup:** "our benchmark slows it down" if the mean decode speed of the two `plain` runs is at least 3% above that of the two `bench` runs and the runs lie apart; otherwise "no difference shown".
  Decode speed = all tokens / all seconds (`.ai/PROJECT.md`).
- The tables of `0184-compare.py`. If there is a difference: in the time per step or in the tokens per step?
- **`usr` against `set`** in the same environment: decode, thinking, tool calls, reading.
- MemAvailable at the lowest in the `bench` runs; pauses, non-finite events, window failures, link errors in all; the after-run checks.
- Numbers only, no text of the recordings; no home paths, host or user names.
