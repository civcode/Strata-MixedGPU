# Handoff 0183

## Tier
1

## Objective
Does a corrected replay give the same results as normal agent work? The Human User, 2026-12-25: "i want to test the new replay method against three runs of normal agent runs with the same prompt on 1+2. i want to
see if the replay gets the same results as normal agent run. lets say 10 minutes per run. we have to compare this to the first slice of a recording".

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Report 0180** compared a replay with the live session it was recorded from, on the 4070 alone. This is the test on 1+2, against new live sessions.
- **Live:** pi with the prompt, project folder, extensions and options of the recordings (report 0156), 10 minutes, on report 0180's `12-live` (setup's 1+2, report 0176's engines). No build.
- **Replays:** the first slice of `session-0156a`, `-b` and `-c` with `--as-live`, same config. Three and not one, because one slice has no spread to hold against the three live runs.
- **The two sides are different work:** pi writes something else each time, and 1+2 gets further in 10 minutes than the 4070 did while recording. So speeds are compared, not totals: decode, reading time by size of the
  read, and seconds of reading and writing per 1,000 written tokens. The live sessions are also cut at 50,000 written tokens, about what a slice wrote (42,090 to 56,410), so that the contexts are alike.
- The runner leaves `pi-ssh-remote-autocomplete-fix` out, as in report 0156, and the sound level meter's MCP tools if the Human User has added them to pi since: the recordings did not have them.

## Tasks
1. **Before:** `python3 -m pytest mixed_split/tests` (158); nothing at `~/tmp/strata-pi-work/work` and `~/tmp/strata-pi-work/pi-agent`; `slm read` gives a level. If the meter's service is not running, start it as in report 0181;
   without the meter, go on without the sound level.
2. **Part 1, six runs** in this order, each detached in a transient user service with the user's `PATH` (as in report 0156): `.ai/runs/0183-runner.py NAME` with `live-1`, `early-a`, `live-2`, `early-b`, `live-3`, `early-c`.
   After `live-1`: `compare_recordings.py settings` on its recording and `session-0156a`. The first user message must have the same hash and the system prompt no path into this repository; otherwise stop and report.
   Other tools or another length of the system prompt: note it and go on.
3. **Part 2, only if the Human User's prompt says "with part 2":** `own-1`, `own-2`, `own-3`: each live session of part 1 replayed on the same config. Then `.ai/runs/0180-compare.py own-N=REPLAY_DIR,ENGINE_LOG` for each.
4. **Compare:** `.ai/runs/0183-compare.py`; `system_probe.py report`.
5. No run is repeated or added, also not after a session in which pi waited on a tool for a long time: report it. The `pi-agent` copies are deleted.

## Hardware Test Budget
Part 1: 70 minutes of GPU runs, about 55 expected. Part 2: 40 more, about 30 expected.

## Completion Criteria
- The runs and their comparison; or where it stopped and why.

## Reporting
- **The verdict first.** Part 1: the last table of `0183-compare.py` (until 50,000 written tokens), its first line above all: seconds of reading and writing per 1,000 written tokens. "The same": the medians are within 5%, or the
  replays' median lies inside the range of the live sessions. Then decode, thinking and tool calls, and the reading time of small reads.
  Part 2, per session: new tokens and reading time within 10% and total time within 5% of the live session, as in report 0180.
- The three tables of `0183-compare.py`. How far apart are the live runs among themselves? That is the limit of what a live benchmark can show.
- What explains a difference: share of thinking, drafts accepted (a replay is greedy, pi is not), context, the server's time between requests.
- The live sessions: requests, tool calls by kind, longest pause, tools offered, whether pi worked on the task.
- Sound level (average, median, L90) of the timed parts, live and replay, with fans and power; the meter's distance if the Human User gives it.
- Non-finite events, window failures, link errors, driver pauses, MemAvailable.
- **Numbers only:** no text of the recordings in the repository. The new recordings stay in `out/handoff-0183/recordings/`.
