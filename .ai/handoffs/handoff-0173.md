# Handoff 0173

## Tier
1

## Objective
Settle whether the read ahead past checkpoints is correct, and if it is, benchmark it (the Human User, 2026-12-23: "i want to investigate the readahead and
fix/benchmark it").

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

## Context
- **Report 0171's finding:** with the read ahead on 1+1, one of 58 codes was wrong (the code of the line above); without it none. One run each.
- **What speaks for a chance slip:** chunks of that prompt end at about 14.9K, 29.7K and 44.6K tokens and the first checkpoint is at 29.7K, so the change acts only
  after it. The wrong entry stands at about 26.6K and was read the same way in both runs. In 1+1 the CPU computes some of the R9700's experts, so
  results differ slightly between runs. None of this is proof.
- **The sharper test:** the 4070 holds all of its 7,680 experts, so the same prompt in the same chunks should leave it with the same bits every time. The change touches
  only what the 4070 does and when. If its rows and its checkpoint parts are bit for bit the same with and without the read ahead, and the rows do not change while
  the R9700 reads them, the R9700 gets exactly the same input, and a wrong code cannot come from the change.
- **`feat/pipelined-1plus1` at `8477530fd`,** new since report 0171's build (`.ai/DIVERGENCE.md`, the last entries):
  - the read ahead past checkpoints is **off by default**, `STRATA_MIXED_CKPT_AHEAD=1` turns it on;
  - a reset forgets a part saved ahead (a stopped prompt could leave a stale mark; it did not play a role in the finding);
  - `STRATA_MIXED_ROWS_CHECK=1` logs the checksums. It costs about 60 ms per chunk: never on in a speed run.
  - Syntax checked and the link tests pass (new: `test_row_check`); **not compiled**.
- **Fixed plan:** every run below is set, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Build** both engines at `8477530fd` into `out/handoff-0173/{hip,cuda}/`, with report 0171's script and flags; the CPU tests on each backend and `check_off_is_vanilla.py`.
   Fixes on `feat/pipelined-1plus1`, each with its reason.
2. **Configs:** `.ai/runs/0173-configs.py` (report 0171's `11-1` and `12`); the order is `plan.txt`. Runner: `.ai/runs/0173-runner.py MODE NAME`.
3. **Part 1, ten checks** (`check` mode, checksums on): 1+1 with the read ahead on and off, alternating, `c11-on-a` to `c11-off-d` (a and b read the same lists, c and d
   others); then `c12-on-a` and `c12-off-a`.
4. **Compare** with `.ai/runs/0173-compare.py`: `c11-off-a` against `c11-off-b`, `c11-on-a`, `c11-on-b`; `c11-off-c` against `c11-on-c`; `c11-off-d` against `c11-on-d`;
   `c12-off-a` against `c12-on-a`. **The rule for part 2:**
   - **Clean:** the two `off` runs are equal, and every `on` run equals its `off` run. Go on. A wrong code is then the model's; report it.
   - **A fault:** an `on` run differs from its `off` run although the two `off` runs are equal, or any "ROWS CHANGED" line, a failed request or an engine error in an `on` run. Leave
     part 2 out.
   - **The two `off` runs differ:** the 4070 is not repeatable, and the checksums decide nothing. Then the codes decide: go on unless a code is wrong with the read
     ahead and right without it for the same lists.
5. **Part 2, the benchmark** (checksums off): quick benches `q12-off`, `q12-on`, `q11-off`, `q11-on` with `QUICK_ARGS="--long 64k,128k --think"` (default runs 3); then replays `r12-on`, `r11-on`
   of the agent-session slice, `REPLAY_ARGS="--start 110 --limit 73"`.
6. `replay_session.py summary`; `system_probe.py report`; report 0171's summary scripts.

## Hardware Test Budget
80 minutes of GPU runs (the build not counted): about 20 for the checks, 22 for the quick benches, 16 for the replays.

## Completion Criteria
- The build with its tests, ten checks with their comparison, and part 2 as the rule says; or where it stopped and why.

## Reporting
- Build, tests, every fix with its reason.
- **The verdict on the read ahead first,** in one sentence: correct, faulty, or not decided. Then the comparisons (equal / different chunks and parts), how many chunks were
  read ahead, and "ROWS CHANGED" lines.
- **If something differs:** the first chunk or part, its position against the checkpoints, which fields, and what the front stage was doing (the log around it).
- **Codes:** right / asked per step and run; each wrong one with the entry whose code it was and its token position.
- **Prompt speed, on against off,** 4K to 128K, 1+2 and 1+1: median, range, whether the ranges overlap; time to first token; the first R9700's wait for the 4070's rows. Beside
  report 0170's calculation (+16% at 32K, +28% at 64K, +35% at 128K on 1+2) and two R9700s (`tr-2x`, report 0170).
- **The replays** beside report 0171's `12`, `11-1` and `11-2` (same slice, read ahead off): prompt tok/s, first token, warm-up, wall time, decode (expected unchanged).
- Power, fans, RAM; non-finite events, window failures, link errors, pauses, stalls (two so far while a long prompt was read: reports 0168, 0169).
