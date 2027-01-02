# Handoff m0041: two agents at the same time on one slot

**Created by Claude Opus 5.6** (as Chat AI), 2027-01-02.

**Start only when the Human User gives you this handoff's text.** Handoff 0204 of the Qwen project uses the same cards; he says when they are free. m0040 is cancelled.

## Tier
2

## Objective
Two agents use one server at the same time, so the conversations change after every answer: about 360 requests and more than 300 restores per run. Are there values that are not finite, damaged bytes, mixed-up conversations or failed requests?

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- Branch `mistral/m9-strata-0.2.47`: `git fetch origin`, a clean `git status` (the Human User's untracked folder in `docs/bench-results/` does not count), `git pull --ff-only`. No new worktree.
- **Why:** the Qwen split had output that is not finite 3 times in 362 requests in such a test, and none with one agent (its report 0203). Report 0204 found the cause: the direct copy from ordinary RAM to an R9700 damaged stored conversations, and **22 of the 30 damaged parts had only finite wrong values, which only a comparison byte by byte sees.** That direct copy does not exist in `ncx`: both directions go through a pinned buffer. One run of the Qwen engine with such a buffer had no difference in 358 restores. But only about 50 stored and 30 restored conversations are on record here (m0015).
- **`ncx` does not notice such values by itself:** the answer would be garbage without an error. So the engine has a new check, off by default: `NCX_CHECK_VALUES=1` (`ncx_value_check.hpp`).
  - **Copies:** after every copy of saved state, in both directions, the card is read back and compared with RAM byte by byte. A conversation must also not change in RAM while it waits.
  - **Rows:** what every stage hands on, and the last stage's final rows, must be finite.
  - It writes `[ncx] check: ...` to the engine's log, repairs nothing, and makes changes of the conversation slower. With the check off the engine is as before. On the stand-in it found every value damaged on purpose, on every stage and in the drafter.
- **The script** is `.ai/runs/m0041/two_agents.py`; its head says what the turns do. IQ3_XXS, `triple-256k`, 8 GiB for conversations.

| Run | Setting | About |
|---|---|---:|
| `quiet` | the default, check on | 15 to 25 min |
| `fast` | `--fast`, check on: early starts that are undone, the drafter in a process of its own | 15 to 25 min |
| `again` | at most 12 wrong answers of each run once more, alone: a fresh server, no conversation cache, check off. Without a wrong answer nothing is started | 0 to 5 min |

## Before the start
- Report 0204 ended with page faults of an R9700, and the PC was to be restarted. Look at the kernel log since the last boot: if it has amdgpu page faults, start nothing on the cards and tell the Human User. Tasks 1 and 2 need no card.

## Tasks
1. **Two builds** in new folders, with the options of `daily`:

   ```sh
   export HIP_PLATFORM=amd                      # and ROCm's bin in PATH, as for the earlier builds
   cmake -G Ninja -S engine/src/nemochonk/hip -B build-ncx-hip-check -DCMAKE_BUILD_TYPE=Release -DSTRATA_MIXED_SPLIT=ON -DNC_HIP_ARCH=gfx1201 -DCMAKE_PREFIX_PATH=<as in build-ncx-hip-daily>
   cmake --build build-ncx-hip-check --target ncx
   cmake -G Ninja -S engine/src/nemochonk -B build-ncx-cuda-check -DCMAKE_BUILD_TYPE=Release -DSTRATA_MIXED_SPLIT=ON -DCMAKE_CUDA_ARCHITECTURES=89 -DCMAKE_CUDA_COMPILER=<as in build-ncx-cuda-daily>
   cmake --build build-ncx-cuda-check --target ncx
   ```

   Compare `CMakeCache.txt` of each with its `daily` counterpart (`grep -E '^(STRATA_|NC_|NCX_|CMAKE_BUILD_TYPE|CMAKE_CUDA_|CMAKE_HIP_|CMAKE_PREFIX_PATH)'`). Another difference than paths of the folder: configure again with the old value and say so. Both programs must contain the word `NCX_CHECK_VALUES` (`grep -c`) and report the same build in `split-info`.
2. **Without a card:** `python3 mixed_split/tests/test_nano.py`, `python3 mixed_split/tests/test_ncx_tools.py`, `python3 mixed_split/tools/check_off_is_upstream.py`; `./mistral5-nano triple-256k --build check --dry-run`, also with `--fast`.
3. **A short trial:** `TURNS=6 OUT_DIR=out/handoff-m0041-trial python3 .ai/runs/m0041/two_agents.py run quiet`. It must end with exit 0, and `engine.log` in `out/handoff-m0041-trial/quiet/` must have lines `[ncx] check: stage 0`, `stage 1` and `stage 2` with copies and rows above 0. If not: repair the script or stop and report.
4. **The runs,** detached in a transient user service with the user's `PATH`: `python3 .ai/runs/m0041/two_agents.py series`. `touch out/handoff-m0041/stop` ends it after the current run; never `systemctl stop`.
5. `python3 .ai/runs/m0041/two_agents.py tables > out/handoff-m0041/tables.md`, then the report.

- **A finding of the check or a wrong answer is a result:** nothing is stopped, repeated, tuned or added because of it, and nothing in the engine is repaired.
- **A fault of the script is yours to fix:** commit it, rename the failed run's folder to `...-try-1`, run the series again, say so.
- **If the server or an engine is still running after a run,** the series ends: report, and kill nothing.

## Constraints
- One GPU job at a time; never SIGKILL a GPU process. The handoff text from the Human User releases the GPUs: do not ask before a run (`.ai/PROJECT.md`, GPU use). If his server is running all the same, do not stop it, tell him.
- **No cooling breaks.** The script ends the server by itself with SIGINT when a card stays at 112 C for 3 seconds or its memory reaches its limit. Keep your own watchdog of earlier handoffs beside it.
- Stop at the first amdgpu or NVRM message. Exception, allowed by the Human User: `... hogged CPU for >10000us N times`. Report count and time, and go on.
- No sudo, no changed settings of cards or driver, no downloads. The builds `daily` and `win`, `out/handoff-m0001/nano-hip.json` and all model files are neither changed nor deleted. The start script's default stays `daily`.

## Hardware Test Budget
60 minutes, above the default of 30: 30 to 50 for the two runs (agreed with the Human User, 2027-01-02), the rest for the trial and `again`. If `quiet` takes longer than 30 minutes, run `fast` with `TURNS=120`, and say so.

## Completion Criteria
Both runs and `again` done and the tables made; or where it stopped and why.

## Reporting
1. **First, in two or three sentences:** did both runs pass (300 restores or more; no value that is not finite, no differing byte, no conversation changed in RAM, no code of the other agent, no failed or empty answer, kernel log normal), and how many checked answers were wrong.
2. **Every finding:** run, stage, the line of the check, the last stored or restored conversation before it, and the 40 log lines before it in `out/handoff-m0041/`.
3. The tables of the script. Wrong answers: how many were right when asked alone. Those need an explanation: name them, do not guess.
4. Lowest free RAM, swap, driver pauses, highest hotspots, parts lost, conversations not kept, minutes per run.
5. The speed is not a result here: the check changes it.

Numbers only: no home paths, host or user names.
