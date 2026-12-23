# Handoff 0171

## Tier
1

## Objective
Build the feature branch as it stands and measure it (the Human User, 2026-12-23): prompts read ahead past checkpoints on 1+2 and 1+1,
conversations parked on 1+2, and 1+1 at 16 GB against the 4070 alone on the agent-session slice.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **`feat/pipelined-1plus1` at `9e16af05e`,** new since report 0169's build (`.ai/DIVERGENCE.md`, the last entries):
  - **Read ahead past checkpoints** (on by default, `STRATA_MIXED_CKPT_AHEAD=0` = as before): the front stage saves its part of a checkpoint when its
    own chunk is done and starts the next one at once. Report 0170 calculated +16% at 32K, +28% at 64K, +35% at 128K for 1+2. In 1+1 the chunks
    are 16K, so every chunk ends at a checkpoint and until now none was read ahead; no estimate there.
  - **Parking on 1+2 with the drafter on the 4070** (report 0170: 12 of 12 skipped). The drafter's own K/V is still not parked.
  - The prompt kernel copy is removed.
  - Written without a GPU: syntax checked against the CUDA headers, `check_off_is_vanilla.py` 13 of 13, the link tests pass; **not compiled**.
- **1+1 at 16 GB** = serial, drafter on the 4070, `STRATA_HIP_ADAPT_KERNEL_COPY=1`, `STRATA_MIXED_RES_PATCH=1` (report 0169: 108.0 and 110.0 tok/s, `nv` 105.3 on
  the development slice). **1+2** = `c3df14-32` with the pipeline.
- **The agent-session slice** (`.ai/PROJECT.md`): `session-0156b` late, `--start 110 --limit 73`, warm-up first. Its figures are the ones the project states. They
  are not compared with the development slice's.
- **Fixed plan:** every run below is set; back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Build** both engines at `9e16af05e` into `out/handoff-0171/{hip,cuda}/`, with report 0169's script and flags; the CPU tests on each backend (now with
   `test_checkpoint_ahead`) and `check_off_is_vanilla.py`. Fixes on `feat/pipelined-1plus1`, each with its reason.
2. **Configs:** `.ai/runs/0171-configs.py`; the order is `plan.txt`. Runner: `.ai/runs/0171-runner.py MODE NAME`.
3. **Four correctness checks** (`check` mode, about 2 minutes each): `check-12`, `check-12-off`, `check-11`, `check-11-off`. `0171-check.py` reads 60K-token lists of made-up codes and
   asks for some of them: cold, from a checkpoint, after a return to an earlier conversation, and after a prompt stopped while it was read.
   - **A finding:** a code that is wrong with the read ahead and right without it, a failed request, or an engine error. Then leave `q12` and `q11` out, set
     `STRATA_MIXED_CKPT_AHEAD=0` in the replay configs, and go on. Codes wrong in both are the model's, not the change's.
   - **Parking:** the engine logs of `check-12` and `check-12-off`: conversations parked, skipped (with the reason) and restored. Step A2 must reuse nearly all
     of A's tokens (`cached_tokens`).
4. **Four quick benches** (`quick` mode), `QUICK_ARGS="--long 64k,128k --think"` (default runs 3): `q12-off`, `q12`, `q11-off`, `q11`. `STRATA_SPLIT_TIMING=1` is on in all four.
5. **Six replays** of the agent-session slice (`replay` mode, `REPLAY_ARGS="--start 110 --limit 73"`): `nv-1`, `11-1`, `r1` (one R9700 at 16 GB, both swap settings), `12`, `nv-2`, `11-2`.
6. `replay_session.py summary`; `system_probe.py report`; the summary scripts of reports 0166, 0169 and 0170.

## Hardware Test Budget
120 minutes of GPU runs (the build not counted): about 8 for the checks, 25 for the quick benches, 60 for the replays.

## Completion Criteria
- The build with its tests, the four checks, four quick benches and six replays; or where it stopped and why.

## Reporting
- Build, tests, every fix with its reason.
- **Checks:** right answers, prompt and cached tokens and seconds per step, the four runs side by side. Parked / skipped / restored on 1+2, and what a return to a
  conversation costs now.
- **Prompt speed, on against off,** 4K to 128K, for 1+2 and 1+1: median, range, whether the ranges overlap; time to first token; the first R9700's wait for the
  4070's rows ("prompt chunk (wait)"). Beside report 0170's calculation, and beside two R9700s (`tr-2x`, report 0170) for 1+2.
- **The agent-session slice, one table:** decode tok/s (thinking, tool calls), prompt tok/s and median, wall time, drafts accepted, tokens and ms per window, J per token, RAM
  (MemAvailable minimum), CPU %, power, busy % and fan per card.
  - **1+1 against the 4070 alone:** means of two, each run's value, by phase, and at an equal mix of thinking and tool calls. Is it a lead, or on par?
  - 1+1 against `r1` (16 GB like for like), and `12` against all.
- The two `nv` and the two `11` runs and their differences.
- Non-finite events, window failures, link errors, pauses, stalls (two stalls so far came while a long prompt was read: reports 0168 and 0169).
