# Handoff 0180

## Tier
1

## Objective
Does the corrected replay reproduce the real session? The Human User, 2026-12-24, on the plan to correct the replay and test it on the 4070: "please do".

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **The error:** in a replay the model writes other words than in the recording, so from the last answer on the next request's history is not in the cache and is read again. The nine slices read 678K new
  tokens in replays, the three live sessions 286K (reports 0156, 0174). Session times and speedups from replays are therefore too large; decode is not affected.
- **The correction, `replay_session.py run --as-live`:** before each request an untimed one puts the recorded answer into the cache (one token generated, the state at its end pinned with Strata's
  `strata_prefix`). The timed request resumes there. It is left out where the recording shows that the live session read the answer again too. The untimed time counts nowhere.
- **`replay_session.py recorded`** prints the live session's own reading, writing and total time from the recording. That is the yardstick: the recordings ran on the 4070 alone.
- Tested with made-up data only (155 tests).
- **1+2 as the second run:** pinning has not run beside a front stage yet, and the full replays would need it on every setup.

## Tasks
1. **Without the GPUs:** `python3 -m pytest mixed_split/tests` (155); `replay_session.py recorded` for the three whole recordings, their nine slices (`.ai/DATA.md`) and for `session-0156b` with `--start 110 --limit 73`.
2. **Configs:** `.ai/runs/0180-configs.py` (report 0176's engines, no build).
3. **Two replays** of the agent-session slice, in the order of `plan.txt` (`nv-live`, `12-live`), detached: `HANDOFF=handoff-0180 REPLAY_EXTRA=--as-live .ai/runs/0175-runner.py replay NAME`.
   **Look at the first five requests of `nv-live`:** if none reads fewer tokens than report 0174's `b-late-nv` did for the same request, stop it cooperatively and report; the correction does not work then.
4. **Compare:** `.ai/runs/0180-compare.py nv-live=DIR,ENGINE_LOG 12-live=DIR,ENGINE_LOG`, and the same for report 0174's `b-late-nv` as the uncorrected replay.
5. No fixes to the engine or the server; fixes to the scripts with their reason.

## Hardware Test Budget
35 minutes of GPU runs; about 23 expected.

## Completion Criteria
- The recordings' figures, the two replays and their comparison; or where it stopped and why.

## Reporting
- **The verdict first.** `nv-live` reproduces the live session if its new tokens and its reading time are within 10% of the recording's, and its total time for the recorded tokens within 5%.
  Say which of the three hold, and what explains a miss. (A replay is greedy, the recording was not: decode may be a few percent faster.)
- **The live sessions** in a table: new tokens, written tokens, reading, writing, rest and total seconds, for the three recordings and the nine slices; and the share of the reading in the total.
- `nv-live` and report 0174's `b-late-nv` beside the recording; requests with a different number of new tokens and why.
- **Pinning:** did it work in both (`pin` lines in the logs)? Conversations parked: at most one per untimed request is expected; more means that the timed requests park too, and that costs them time.
- `12-live`: the speedup against `nv-live`, beside the 1.66x of the uncorrected replays (Chat AI's calculation) and Chat AI's estimate of about 1.4x for the whole sessions.
- How long the untimed requests took; MemAvailable; failed requests, non-finite events, window failures, link errors, driver pauses.
- **Numbers only:** no text of the recordings in the repository.
