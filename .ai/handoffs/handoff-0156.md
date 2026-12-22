# Handoff 0156

## Tier
2

## Objective
The three benchmark recordings (the Human User, 2026-12-22: now instead of overnight; `.ai/ROADMAP_1PLUS1.md`,
"Three benchmark recordings"): three pi sessions of 30 minutes each with the identical benchmark prompt, on the 4070
alone, with the Human User's full pi setup; then the fixed 10-minute slices of each. No engine change.
**Runs before handoff 0155**, which waits (the GPUs are needed by both).

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `session-0151` (report 0151) was recorded with `--no-extensions` and pi's project folder under `out/` in this
  repository, so Strata's `AGENTS.md` reached pi's system prompt. Since then: Strata's `AGENTS.md` is removed,
  `bench_set.py --pi-work-base` (default `~/tmp/strata-pi-work`) puts pi's project folders outside the repository and
  refuses a base with an `AGENTS.md` or `CLAUDE.md` in it or above it, and `--pi-agent-copy full` copies the whole
  `~/.pi/agent` (extensions, skills, global `AGENTS.md`, settings) except `sessions`.
- The recordings hold prompts and tool output: they stay in `~/workspace/strata-local-archive/recordings/`; only numbers
  in the report. `~/.pi/agent` itself is read-only: pi runs on the copy.
- The Human User's extensions use the web (web tools, FetchContent): the recording needs internet; the replays do not.
- Engine and config: report 0150's `nv` (`out/handoff-0150/configs/nv.json`, the 0149 build; the 4070 alone).
- `replay_session.py slice REC --minutes 10 [--start M]` prints the `--limit` (and `--start`) of the requests that
  took about 10 minutes while recording; `compare_recordings.py settings REC...` compares the recordings' settings.

## Tasks
0. **Setup and pre-check** (the Human User, 2026-12-22, after report 0156's first retry put this repository's path into
   pi's system prompt):
   - Merge `chat/pi-stable-paths` into `release/mixed-split-preview` (fast-forward; the Human User's word in the
     prompt). It puts pi's project folder and agent copy at fixed paths outside the repository
     (`~/tmp/strata-pi-work/work`, `~/tmp/strata-pi-work/pi-agent`) and makes the copy's local package paths
     (`../../workspace/...`, relative to `~/.pi/agent`) absolute. Move the first retry's leftovers away from those
     paths if any.
   - **Packages:** make an agent copy the way the recording does (`bench_set.pi_agent_dir(..., full=True)` with the
     0156 runner's filter) at `~/tmp/strata-pi-work/pi-agent`, run `PI_CODING_AGENT_DIR=<copy> pi list`, delete the
     copy. Expected, all loaded from real folders (the Human User's `pi list`): `npm:pi-token-speed`,
     `npm:pi-web-access`, `npm:pi-copilot-auto`, `npm:pi-advisor`, `npm:pi-codex-search`, `npm:pi-quiver`,
     `npm:pi-sandbox`, `npm:@xyzensun/pi-notify`, `npm:pi-claude-bridge`, `pi-context-prune`
     (`~/workspace/pi-context-prune`), `npm:pi-md2pdf`; **not** `pi-ssh-remote-autocomplete-fix` (it cannot be loaded
     together with `pi-sandbox`). Any other difference: stop and report.
   - **A 2-minute session** as in task 1 (`--pi-minutes 2`), recorded to `~/tmp/strata-precheck/` (not the archive;
     delete it after the check): the tools offered by name, every path in the system prompt (none under this
     repository; the project folder must be `~/tmp/strata-pi-work/work`), package or extension errors in `pi.err`.
     Only then task 1.
1. **Three recordings**, one after the other, each:
   `bench_set.py --tool pi --pi-record ~/workspace/strata-local-archive/recordings/ --pi-prompt
   .ai/runs/pi-sysgpu/prompt.md --pi-template .ai/runs/pi-sysgpu/project --pi-minutes 30 --pi-agent-copy full
   --pi-args "--provider strata --model qwen3.8-flash-next-iq3_xxs --no-session" --sysprobe --no-thp` with `nv`
   (report 0151's pi options without `--no-extensions`; the thinking level is the Human User's own setting from the
   copy). A fresh project folder each time. Delete each run's `pi-agent` copy after the run.
2. **Check each recording** before the next one: pi worked on the task (tool calls that read and edit the project's
   files, by kind); its system prompt has no Strata `AGENTS.md` and no repository path; `compare_recordings.py
   settings` over the three (and `session-0151`): the three must have the same tools offered, the same system prompt
   SHA-256 and the same first user message SHA-256. If the system prompts differ only in a date or time pi writes
   into it, that passes: show the differing lines. (`bench_set.py` now runs pi in `~/tmp/strata-pi-work/work` with the
   agent copy at `~/tmp/strata-pi-work/pi-agent`, fixed paths outside the repository; afterwards the project folder
   moves into the result folder as `work` and the agent copy is deleted. A folder left at either path stops the next
   run: move it away.) If a session spent its time on something else, or the setup
   differs, record that one again and say so.
3. **Slices:** per recording an early (`--start 0`), a middle and a late slice of about 10 minutes, with
   `replay_session.py slice`. Each slice's `--start`, `--limit`, requests and recorded minutes.
4. **One check replay:** the early slice of the first recording on `nv`, `bench_set.py --tool replay --bench "<rec>
   --limit N" --sysprobe --no-thp`: every request replays, no prompt mismatches.
5. `.ai/DATA.md`: the three recordings (path, date, requests, size, SHA-256) as `session-0156a`, `-b`, `-c`, and the
   nine slices with their exact `--start` and `--limit`.

## Hardware Test Budget
115 minutes of GPU runs: about 100 for the three recordings with their starts, 10 for the check replay. A recording
done again (task 2) may use the rest; if it does not fit, stop and report.

## Completion Criteria
- Three recordings that pass task 2, their slices in `.ai/DATA.md`, the check replay; or where it stopped and why.

## Reporting
- Per recording: requests, prompt tokens (new and cached), generated tokens, its phase mix (thinking, answering, tool
  calls), tool calls by kind, context per request (median, largest), decode rate while recording, the thinking level
  and the other settings from `compare_recordings.py settings`, and how far pi got with the task (in numbers: files
  written, builds or tests run).
- How the three differ from each other and from `session-0151`.
- The slices table. The check replay: requests, mismatches, decode and prompt tok/s.
- Average power and utilisation of the 4070 while recording; non-finite events, pauses.
