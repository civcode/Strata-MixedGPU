# Handoff 0188

## Tier
1

## Objective
The figures for the publication: a fresh installation, the quick benchmark with prompts up to 256K, and three rounds of the four agent tasks, on five setups. 1+2 is `c3df14-32`, as setup writes it. Agreed with the Human User on 2026-12-25.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **The installation comes first:** if it has a fault, the benchmarks would measure a version that is not published. Engine and server are unchanged since report 0176's build. New is setup's `"layer_split": "32"` for the tested 1+2, tested without GPUs only.
- **The five setups** (`0188-configs.py` makes them from what setup writes in the clone, prints every option and exits with 3 if one is not as agreed):

  | Name | Setup | From |
  |---|---|---|
  | `nv` | the 4070 alone | report 0180's `nv-live`, on the clone's CUDA engine |
  | `r9700` | one whole R9700 (32 GB) | setup's 1+1 without the 4070; `--prefill auto` and `--kv-resident 32768`, setup's defaults for one card; and the two expert-swap improvements that setup writes for 1+1 only |
  | `11-16` | 1+1, 16 GB simulated | setup's 1+1 with a reserve of 700 + 16,250 MiB |
  | `11-32` | 1+1, 32 GB | setup's 1+1 |
  | `12` | 1+2 | setup's 1+2 |

- **The agent tasks** are replays of live sessions of 10 minutes, as the agent asked for them (`--as-live --length own --sampling recorded`, report 0185). C++ has three recorded sessions, and round n replays session n; documents, Python and web have one.
  **The documents task is new since 2026-12-26** (31,000 instead of 6,800 words; the Human User: the old one was "a toy dataset"). It is recorded here first; report 0186's recording is no longer used.
  The order of the setups changes from round to round.
- **Fixed plan:** no cool-downs, no run added or repeated because of a result.

## Tasks
1. **Before:** `python3 -m pytest mixed_split/tests` (167); `python3 .ai/runs/0188-runner.py plan` lists 5 quick benchmarks and 60 replays. No other Strata server is running, and no other program has memory on the three cards beyond the desktop. Start the sound level
   meter's service as in report 0181; `slm read` gives a level.
2. **A fresh clone** at this handoff's commit in `out/handoff-0188/clone/`; there `python3 -m pytest mixed_split/tests` and `check_off_is_vanilla.py`.
3. **Setup in the clone,** as in handoff 0175 (task 2: the same options, environment and limits on `Strata-data`): first with every AMD card, move the config to `out/handoff-0188/setup/s12.json`; then with `--gpu 0`, copy it to `out/handoff-0188/setup/s11.json`.
4. **The clone as a user starts it,** in the clone, detached: `./bench.sh --runs 1 --config <s12.json>`, then the same with `s11.json`. Both start, answer without failed requests and stop cooperatively; the after-run check (`after_run.py`) is normal.
5. `.ai/runs/0188-configs.py out/handoff-0188/clone`; put what it prints into the report. **Exit 3, or a fault in tasks 2 to 4: stop and report. Repair nothing.**
6. **The quick benchmark,** detached in a transient user service with the user's `PATH`: `.ai/runs/0188-runner.py quick`. All five setups have to read the longest prompt; one that does not is reported at once.
7. **The new documents task,** one live session of 10 minutes on 1+2, in the same way: first `python3 .ai/runs/pi-documents/check_key.py` (no fault), then `.ai/runs/0188-runner.py record`. It is not repeated because of its result. Delete the `pi-agent` copy afterwards.
8. **Round 1,** in the same way: `.ai/runs/0188-runner.py round 1`. The service must not be stopped with `systemctl stop`; `touch out/handoff-0188/stop` ends the series after the current run. After the first replay: `system-round1-cpp-nv.jsonl` has about one sound reading a
   second, and the server log has no "thinking capped at N of max_tokens M" with M above 1.
9. **After round 1:** `.ai/runs/0188-compare.py > out/handoff-0188/tables.md`; write the report with what is there, status "Round 1 of 3", commit and push it. **Then wait for the Human User's word.**
10. **Rounds 2 and 3** each on his word: `round 2`, `round 3`; the tables and the report again after each.
- **A run that fails:** the series stops. If its after-run check is normal, note it and go on with `--skip-failed`. If it is not normal: no further GPU runs, report.

## Hardware Test Budget
Installation 15 minutes (the build not counted), quick benchmarks 90, the recording 15, each round 6.5 hours. Expected: 10 minutes, 75 minutes, 13 minutes, 5.5 hours.

## Completion Criteria
- The installation, the quick benchmarks and three rounds; or as many rounds as the Human User wanted; or where it stopped and why.

## Reporting
- **First: does the fresh installation work,** on 1+2 and on 1+1? Setup's messages about MixedGPU, how long it took, and every option of the five setups.
- **The new documents task:** did pi read all 18 files to their end, was it still working when it was stopped, how far did it come? Its context (median, largest), new tokens and drafts accepted beside report 0186's. How many of the 72 contradictions in `key.md` it names, if `contradictions.md` is finished.
- **The tables of `0188-compare.py`.** Thinking, tool calls and answering are never put together into one speed. The quick benchmark's decode figures carry the note that they come from very short answers.
- In a few sentences per task: each setup against the 4070 alone, and whether the rounds agree.
- **1+2 against its live sessions:** are thinking, tool calls and reading within 5%? This is the first check of the replay method on documents, Python and web.
- Expert slots held of slots needed and VRAM free per card, per setup, from one start; the K/V window the log names for `nv` and `r9700`.
- J/tok with its footnote; sound (median, L90, loudest), power, fans, temperatures. The distance of the sound level meter, if the Human User gives it.
- Prompt mismatches, failed requests, pauses, non-finite events, window failures, link errors, MemAvailable, after-run checks, skipped runs.
- Numbers only; recordings stay in `out/`. No home paths, host or user names.
