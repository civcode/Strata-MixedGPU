# Handoff 0151

## Tier
2

## Objective
A recording of the defined pi benchmark session, then the 1+1 target check on it (the Human User, 2026-12-21): one
10-minute pi session on the 4070 alone with the benchmark prompt, recorded; then replays of it, two each, alternating,
on the 4070 alone, `c3r` and `g4`. No engine change.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0150: on a replay of the Human User's own session (`session-20261123`), 1+1 at 16 GB beats the 4070 alone by
  +14-15% in decode and +70-74% in prompts, with two-run spreads of 0.1-1.1%. The live pi sessions (reports 0133,
  0146-0148) had 1+1 2-4% behind in decode, on other nights and builds. Which work the 2026-11-23 session did is not
  recorded; the pi benchmark's is (`.ai/runs/pi-sysgpu/prompt.md`, project `.ai/runs/pi-sysgpu/project`).
- `bench_set.py --tool pi --pi-record DIR` (new, merged in `e38bb35d3`): pi talks to the server through
  `record_proxy.py`, which writes `DIR/session-<UTC time>.jsonl`. The recording holds prompts and tool output: keep it
  outside the repository (`~/workspace/strata-local-archive/recordings/`), and only numbers in the report.
- Engines and configs: report 0150's (`out/handoff-0150/configs/{nv,c3r,g4}.json`, the 0149 builds).

## Tasks
1. **Record:** one `bench_set.py --tool pi --pi-record ~/workspace/strata-local-archive/recordings/ --pi-prompt
   .ai/runs/pi-sysgpu/prompt.md --pi-template .ai/runs/pi-sysgpu/project --pi-minutes 10 --pi-args "<report 0128's pi
   options>" --sysprobe --no-thp` session with `nv`. Check from the recording that pi worked on the task (tool calls
   that read and edit the project's files). If it spent the session on something else (report 0147's `32-fl15-ser`
   probed the machine), record once more and say so. Delete the `pi-agent` folder afterwards. Add the recording to
   `.ai/DATA.md` (path, date, requests, size, SHA-256).
2. **The slice:** if the recording's summed server time per request (`t_end - t_start`) exceeds 7 minutes, replay
   only the first N requests that fit in 7 minutes; the same N for every replay. Otherwise the whole recording.
3. **Replays** with `bench_set.py --tool replay --bench "<recording> [--limit N]" --sysprobe --no-thp`, in this order:
   `nv`, `c3r`, `g4`, `nv`, `c3r`, `g4`. Confirm from each start the cards, the drafter's card, the expert slots per
   card and resident KV.
4. `replay_session.py summary` over the six; `system_probe.py report`.

## Hardware Test Budget
70 minutes of GPU runs, the recording included. If it runs short, drop the second `g4` first.

## Completion Criteria
- The recording, and six replays of the same slice; or the point where the set stopped and why.

## Reporting
- The recording: requests, prompt and generated tokens, its own phase mix (thinking, answering, tool calls), what pi
  did (in numbers: tool calls by kind), context per request (median, largest), and how this compares with
  `session-20261123`'s slice of report 0150.
- Per replay: wall time, engine decode tok/s, prompt tok/s, the phase table, drafts accepted, generated tokens; for the
  1+1 runs the pipeline and gate counts.
- Per config: mean, both values, spread. In percent: `c3r` and `g4` against `nv` (decode and prompt), `g4` against
  `c3r`; whether each is outside both spreads.
- Average power and utilisation per card while decoding; VRAM per card; non-finite events, window failures, pauses.
