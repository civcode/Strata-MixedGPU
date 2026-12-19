# Handoff 0131

## Tier
2

## Objective
Test three upstream checkpoint fixes against the Human User's non-finite events (the Human User, 2026-12-19): they came
more often when two pi agents were served by Strata in turns, that is when the server kept parking and restoring
conversations on a layer split. Three pi agents at once against one server, 30 minutes, the engines before and after the
fixes, twice each.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Backported from vanilla (Chat AI, `git cherry-pick -x`, **not built**), all three in vanilla 0.2.16 and later:
  `e186c3ef8` (upstream `be8f4d1f3`, #5848: a layer split's per-stage checkpoint parts keep their device tag),
  `1ab8a8ba2` (`4df219b15`, #5847: copying a checkpoint keeps its prefill-pipeline plans), `ac7a03d5a` (`b683a5f03`,
  #6011: a layer split's stale checkpoint parts go when the prompt read ends). Vanilla code, so not inside the
  `STRATA_MIXED_SPLIT` guard.
- The Human User's one logged event (report 0130): `non-finite logits (#879)` right after `conversation cache: restored
  106783 tokens (checkpoint)`, under his maxperf config (1+2, `--mmap-experts`).
- `bench_set.py --pi-count N` (new, Chat AI; unit-tested with stub pi agents): N pi agents at once, each in its own copy
  of the project (`work-1`, ...), output `pi-N.jsonl` / `pi-N.err`; `pi-run.json` records when an agent ended on its
  own and its exit code.
- Old engines: report 0130's build (`out/handoff-0130/mixed`); new: this commit.

## Tasks
1. Build this commit in a fresh clone `out/handoff-0131/mixed` as report 0130 did; run the checkpoint unit tests the
   backports touch (`conversation_cache_test`, `conversation_copy_streams_test`) if the build has them.
2. Configs: report 0128's `maxperf.json` with `"STRATA_WINDOW_WAIT_MS": "120000"` added to `env`, once with report
   0130's engines (`old.json`) and once with this build's (`new.json`; only `exe` and `--front-exe` differ).
3. Four runs, alternating `old-1 new-1 old-2 new-2`, as report 0130 ran its sessions (separate user service, `--no-thp`,
   the memory watchdog), with `bench_set.py --tool pi --pi-count 3 --pi-minutes 30` and report 0128's pi options. An
   agent that ends early is a result, not a reason to retry.

## Hardware Test Budget
140 minutes.

## Completion Criteria
- The build; four results folders with three pi outputs each, or the reason one is missing.

## Reporting
- Per run, from the engine log: `non-finite` events, `conversation cache: restored` and `parked` counts, any `[strata]`
  or engine error, and the longest pause line.
- Per agent: minutes until it ended or the limit, and each reply pi recorded as `error` or `aborted` with its
  `errorMessage`.
- old against new: non-finite events per restore, and whether any agent stopped because of a Strata error. If neither
  engine shows a non-finite event, say so: then this test cannot tell the fixes apart.
