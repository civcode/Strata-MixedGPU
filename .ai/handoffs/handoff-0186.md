# Handoff 0186

## Tier
1

## Objective
Does the new agent task `pi-documents` work, and how fast is 1+2 on it? The Human User, 2026-12-25: "lets give the document benchmark a quick test run".

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **All recordings so far are one C++ task.** How many drafted tokens are accepted depends on the text, so the speed may differ with other work. `.ai/runs/pi-documents` is the first task without programming: 18 invented documents that
  contradict each other, and 11 texts to write. It has not run yet.
- **One live session of 10 minutes** on report 0180's `12-live`, exactly as report 0183's three live sessions of the C++ task (same engines, pi options, extensions), so those are what it is compared with. No build.
- One run is a first look, not a benchmark figure. The three C++ sessions show how far runs of one task are apart.

## Tasks
1. **Before:** `python3 -m pytest mixed_split/tests` (165); nothing at `~/tmp/strata-pi-work/work` and `~/tmp/strata-pi-work/pi-agent`. The sound level meter's service was stopped after report 0185: start it as in report 0181 and check that
   `slm read` gives a level; without the meter, go on without the sound level.
2. **One run,** detached in a transient user service with the user's `PATH` (as in report 0183): `.ai/runs/0186-runner.py documents`.
3. `.ai/runs/0186-compare.py`; `system_probe.py report --idle out/handoff-0181/system-idle.jsonl` for this run and for the three live sessions (`out/handoff-0183/pi-live-N/system-live-N.jsonl`).
4. If `results/contradictions.md` is there and finished, count how many of the 28 contradictions in `.ai/runs/pi-documents/key.md` it names, and how many of its own are wrong. The key never goes into pi's folder.
5. No run is repeated or added. The `pi-agent` copy is deleted.

## Hardware Test Budget
20 minutes of GPU runs; about 13 expected.

## Completion Criteria
- The run and its comparison; or where it stopped and why.

## Reporting
- **The verdict first, two answers.** Does the task work: did pi read all 18 documents, write the files in the order asked for, and keep working for the whole 10 minutes (if it ended by itself: after how many minutes)? Is the speed of thinking and
  of tool calls inside the range of the three C++ sessions, or by how much outside?
- The tables of `0186-compare.py`. Answering is not compared below 1,000 tokens.
- How far pi came, and from that whether the task fills 20 minutes.
- Anything pi did that the prompt forbids (scripts, internet, changes in `documents/`, files elsewhere), and long waits on a tool.
- J/tok by the rule in `.ai/PROJECT.md`, with its footnote; sound level (median, L90, loudest), per card average W and fan %, hottest temperature, for this run and the three C++ sessions.
- Pauses, non-finite events, window failures, link errors, MemAvailable, after-run checks.
- Numbers only; the recording stays in `out/handoff-0186/recordings/`. No home paths, host or user names.
