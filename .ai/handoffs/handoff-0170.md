# Handoff 0170

## Tier
1

## Objective
1+2 (`c3df14-32`; the Human User, 2026-12-23): which card holds up the others while a prompt is read, and whether the serial
loop with up to three drafts decodes as fast as the pipeline for less power. No engine change, no build.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

Runs after handoff 0169 has its report. It needs nothing from it: the engines are report 0166's builds.

## Context
- **Prompts are where 1+2 is behind two R9700s:** 6 to 11% at 4K to 32K in quick benches (`.ai/PROJECT.md`; older engines on the
  2x side). In the replays (short new prompts) 1+2 is ahead.
- Report 0106 traced a 32K prompt, but its markers were chunk starts only: "the slowest actual stage ... remain[s] unverified".
  It also found +2 to 4% prompt speed with 12 or 10 layers on the 4070 instead of 15, for 1 to 5% less decode. A hint, not proof, that the
  4070 holds up long prompts.
- **Timers in the engine now** (environment, all processes inherit them):
  - `STRATA_PREFILL_TIMING=1`: per prompt and stage, the GPU's time by phase, wall time, the host's waits. A gap where the GPU
    waits is charged to the phase before it (`src/prefill/prefill.cpp`, `PfTimer`), so a phase that is suspiciously long on one stage is a
    wait.
  - `STRATA_SPLIT_TIMING=1`: the link calls; **"prompt chunk (wait)" is how long the first R9700 waited for the 4070's rows.**
- **The serial loop on 1+2** has only an early measurement (report 0077: the pipeline -2%, -2%, +11% on three tests). In 1+1 (report
  0166) serial with three drafts equals the pipeline and uses 48 W less on the 4070. With `--pipeline-windows 0`
  `STRATA_MIXED_C3` has no effect (`mixed_c3_multi` needs 2). **Serial with the drafter on the 4070 and two host cards has never run.**
- `--mtp-max-t` counts the window's tokens: 4 = up to three MTP drafts, 2 = one.
- The slice for the replays: `session-0156a` late, `--start 66 --limit 42` (warm-up first).
- **Fixed plan:** every run below is set; back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Configs:** `.ai/runs/0170-configs.py`.
2. **Two traced quick benches** with `.ai/runs/0164-runner.py quick NAME`, `QUICK_ARGS="--runs 1 --long 64k,128k --think"`: `tr-c3df`, then
   `tr-2x` (two R9700s, the comparison). A traced run is never compared with an untraced one.
3. **Three replays** with `.ai/runs/0164-runner.py replay NAME`: `ref-1`, `serial`, `ref-2`.
   `serial`: if it does not start, or its drafter does not end up on the 4070, or a request fails: keep the log, leave it out,
   go on with `ref-2`. No fix in this handoff.
4. `replay_session.py summary`; `system_probe.py report`; the summary scripts of report 0166. Without the GPUs: the prompt breakdown
   below, from both processes' logs.

## Hardware Test Budget
40 minutes of GPU runs: about 7 for the traces, 24 for the replays.

## Completion Criteria
- The two traces with the breakdown, and the three replays; or where it stopped and why.

## Reporting
- **Prompt reading, one table per length** (4K, 16K, 32K, 64K, 128K), `tr-c3df` beside `tr-2x`:
  - per stage: layers, chunk size, GPU work, waiting (say how the two were told apart), the share of the prompt's wall time;
    GPU ms per layer and 1,000 tokens;
  - the first R9700's wait for the 4070's rows; the second R9700's wait for the first; the 4070's idle time;
  - the drafter's share (its prompt rows and its reading), and what is left outside the stages.
- **The answer in one sentence per length:** which stage sets the pace, and by how much.
- **What an even split would give:** from the ms per layer, the number of 4070 layers (10 to 14) at which the stages take equal time, and the
  prompt speed that follows. A calculation, marked as one. Whether larger front chunks are possible, and what they
  need in VRAM.
- **`serial` against the mean of the two `ref` runs:** decode tok/s (thinking, tool calls), prompt tok/s, tokens and ms per window, drafts accepted;
  per card power, busy %, fan average and peak; CPU % and W, J per token.
- The two `ref` runs and their difference.
- Non-finite events, window failures, link errors, pauses, stalls.
- What to change next, for prompts and for decode. No such change in this handoff.
