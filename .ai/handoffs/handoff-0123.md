# Handoff 0123

## Tier
2

## Objective
How close are three runs of the same real agent session, phase by phase (the Human User, 2026-12-18)? The pi coding
agent runs the Human User's benchmark task (`sysgpu`, an FTXUI system and GPU monitor) three times for 15 minutes each, on one configuration, while the server's
own telemetry gives decode speed per phase: thinking, tool calls (the code a write or edit carries), answers. If the
three runs agree closely per phase, a live session per configuration is the benchmark for agent work; if not, the
report shows how far apart they are.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0121: the synthetic session measures reading, not writing (thinking off, tool calls of 128 tokens); the
  Human User's real sessions write long thinking (up to about 120 tok/s) and long code in tool calls (up to about
  180 tok/s, MTP accepts code well).
- New (Chat AI; unit-tested with a stub server and a stub `pi`, never with the real ones):
  - `mixed_split/tools/phase_probe.py`: polls the server's `/metrics` every 0.25 s ("live": state, phase, tokens
    generated; the newest finished request's id) and at the end saves the request history (prompt and decode times,
    drafts offered and accepted). `report` gives per run and phase the tok/s while writing (intervals with new tokens,
    as the Human User's own telemetry script counts), the tok/s including stalls, the stalled seconds, and the
    median and spread of the segments' rates; "runs apart" (max / min - 1) per phase; and prompt tok/s from
    /metrics in two ways: sampled live while the server reads (position reached and the engine's running mean), and
    per request from the request history /metrics keeps (new tokens read over the engine's prompt time), by size of
    the read.
  - `bench_set.py --tool pi`: starts the server from the config, copies the template folder as a fresh project folder, copies pi's agent folder (`~/.pi/agent`: models.json, settings.json, auth.json; no sessions) with the local
    baseUrl pointed at the benchmark server's port 8099 (`PI_CODING_AGENT_DIR`), runs
    `pi --mode json -p PROMPT` in the project folder with `phase_probe` sampling beside it, stops pi and everything it
    started after `--pi-minutes` (pi is a client, not a GPU process: SIGINT, SIGTERM, then the group is killed), then
    stops the server cooperatively and runs the after-run check. Output per run in `OUT/results/NAME/`: `phases.jsonl`,
    `pi.jsonl` (pi's events), `pi.err`, `pi-run.json`, `engine.json`, `work/` (what pi built).
- The task (the Human User's, 2026-12-18): `.ai/runs/pi-sysgpu/prompt.md` (verbatim, converted from cp1252 to UTF-8)
  and `.ai/runs/pi-sysgpu/project/`, the project folder each run starts from: only `architecture.md`, which the
  prompt names. `bench_set.py` copies it fresh for every run (`--pi-template`). The model reads the machine's
  `nvidia-smi` and `amd-smi` output as the task asks; it changes nothing outside its project folder (the prompt says
  so, and the copy lives under `out/handoff-0123/`).
- The configuration: the R9700 alone (report 0109's config), so the spread is the workload's, without the shared
  arena's pauses. pi's own settings (model, thinking level) are the Human User's, from the copied `settings.json`.

## Tasks
1. Check: `pi --version` works; `~/.pi/agent/models.json` has a provider with a local baseUrl. If one is missing, stop and
   report it.
2. Dry run, then start the set detached and watch `summary.md` until `finished` exists:

   ```sh
   H=out/handoff-0109; AMD1=$H/hip:$H/configs/r9700-gpu0.json
   mkdir -p out/handoff-0123
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0123 --tool pi \
     --pi-prompt .ai/runs/pi-sysgpu/prompt.md \
     --pi-template .ai/runs/pi-sysgpu/project --pi-minutes 15 \
     run-1=$AMD1 run-2=$AMD1 run-3=$AMD1 \
     > out/handoff-0123/set.out 2>&1 < /dev/null &
   ```

3. After the first run, before the others go far: check that `phases.jsonl` has polls in all three phases and that
   `pi.jsonl` shows pi working (tool calls, files written in `work/`). If pi did not reach the server or did nothing,
   stop the set cooperatively (SIGINT to `bench_set.py`) and report why.
4. `python3 mixed_split/tools/phase_probe.py report run-1=out/handoff-0123/results/run-1/phases.jsonl
   run-2=... run-3=... --markdown out/handoff-0123/phases.md`.

## Constraints
- The Human User's `~/.pi/agent` is read-only (the tool copies it). Nothing pi builds leaves
  `out/handoff-0123/`. No system settings changed. Ordinary fixes to `bench_set.py` and `phase_probe.py` only, with
  their tests (`mixed_split/tests/test_phase_probe.py`). One GPU job at a time.

## Hardware Test Budget
60 minutes (three runs of 15 minutes plus loading and checks).

## Completion Criteria
- `summary.md`, `finished`, three results folders with `phases.jsonl` and `pi-run.json`, and `phases.md`, or the reason
  one is missing.

## Reporting
- `phases.md`'s tables, and in plain words per phase: how far apart the three runs are, and how wide the spread within
  each run is.
- Prompt reading (the Human User: throughput matters for very long prompts): both tables of prompt tok/s by size of
  the read (live from /metrics, and per request from its history), per run. Say how many requests read 16K or more
  new tokens (a 15-minute session may have few), and whether the live and the per-request numbers agree.
- Per run: how far pi got in 15 minutes (requests, files written, whether it built), the largest prompt, drafts
  accepted / offered, stalled seconds and the longest stall.
- pi's version and its model and thinking settings as used (from the copied `settings.json`).
