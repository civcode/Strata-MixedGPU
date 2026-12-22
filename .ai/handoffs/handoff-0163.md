# Handoff 0163

## Tier
1

## Objective
MTP draft settings for `c3df14-32`, stage 1 (the Human User, 2026-12-22: now, before handoff 0157 overnight; the
roadmap's "MTP draft settings for `c3df`"): the draft length, the adaptive length and the drafter window, one replay
each of `session-0156c` middle. No engine change, no build. **Runs before handoff 0157.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `c3df14-32` (reports 0159-0161): 4070 layers 0-13 with all 7,168 experts and the drafter, R9700 #1 14-31,
  #2 32-47 + head; the Human User's favourite setup. Its config carries `--mtp-window 16384` (the engine's default is
  32,768).
- **The knobs:**
  - `--spec N`: the window size (up to N tokens per verify round); `--mtp-max-t M` caps the MTP's own drafts at M
    (0 = up to `--spec`). In every length variant below both are set: `--spec N --mtp-max-t N`.
  - `--spec-min-p P`: the adaptive length: a draft stops as soon as the drafter's probability for the next token is
    below P (default 0.0 = never; the AMD docs use 0.5).
  - `--mtp-window W`: the cells the drafter attends to.
  Longer drafts pay in tool calls (most accepted) and cost in thinking; every draft step is 4070 work. Draft settings
  cannot change the tokens (every draft is verified): no token check.
- The guess gate (theta 0.2, `c3df14-32`'s setting) stays as it is; it is stage 2.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs.
  Within about 3% of the reference: undecided.
- The slice: `session-0156c` middle, `--start 45 --limit 34` (warm-up first). Engines: report 0155's builds.

## Tasks
1. **Configs** in `out/handoff-0163/configs/`, from report 0160's `c3df14-32`. First give the reference's own
   `--spec`, `--mtp-max-t`, `--spec-min-p` and `--mtp-window` (from its args and the start log).

   | Name | Change against the reference |
   | --- | --- |
   | `ref` | - |
   | `s3`, `s4`, `s5`, `s6` | `--spec N --mtp-max-t N`, N = 3, 4, 5, 6 |
   | `p05` | `--spec-min-p 0.5` (the reference's length) |
   | `w32` | `--mtp-window 32768` |

   If a length variant equals the reference's own setting, run it anyway and say so (a third reference run).
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back: `ref`, `s3`, `s4`, `s5`,
   `s6`, `p05`, `w32`, `ref`.
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
65 minutes of GPU runs.

## Completion Criteria
- The eight replays, or where the set stopped and why.

## Reporting
- The reference's settings (task 1); per start the drafter's card and VRAM free on the 4070.
- Per replay: engine decode tok/s, **thinking and tool-call tok/s apart**, drafts accepted (overall and per phase if
  logged), mean accepted draft length, prompt tok/s, generated tokens, wall time, GPU pauses. The two `ref` runs and
  their difference; the others against their mean.
- Per replay and card: busy %, power average, fan duty average and peak; the 4070's busy %; energy per generated token.
- The best length overall and per phase (a different best per phase points to a length per phase); whether `p05` or
  `w32` helps.
- Non-finite events, window failures, penalty fallbacks.
