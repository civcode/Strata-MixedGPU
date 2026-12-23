# Handoff 0165

## Tier
1

## Objective
Why layer splits accept fewer MTP drafts (the Human User, 2026-12-23, after report 0164): a controlled acceptance
test in which every config drafts the same way - MTP only, no prompt-lookup drafts, no guessed windows - so that only
the drafter's acceptance can differ. On the development slice. No engine change, no build.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0164: `g4` and `nv` have the same window size (3.4 tokens) and time per window (27 ms); `g4` accepts 71% of
  its MTP drafts against `nv`'s 82%, which is its whole decode gap (-8.6%; thinking -15.8%, tool calls -1.3%). With
  one MTP draft per window: `nv-m2` 88.5%, `r1` 87.4%, `g4-m2-noB` (no guessed windows) 84.8%, `g4-m2` 81.4%,
  `c3r-m2` (drafter on the R9700) 83.5%; report 0162: `2x` 84.8%. Lookup drafts differ a lot between the runs
  (`nv-m2` 8,212, `g4-m2-noB` 14,205).
- **Chat AI's code reading** (`feat/pipelined-1plus1`, `aea8877ab`): no defect found in what the drafter gets. In the
  serial decode and in the pipelined one the drafter catches up over each verified window with that window's final
  residuals of the last stage (`set_source_R(V1(A).final_R(0))` in the pipelined loop; in 1+1 copied to the 4070 in
  fp32), and the window size follows the same rule (`--spec-min-p` on the chain's probabilities). Two explanations
  remain: (a) **selection**: prompt lookup and guessed windows take different stretches in each config, and lookup
  takes the easy ones, leaving the MTP drafter the hard ones; (b) **something in a split itself**. This test separates
  them: with MTP the only draft source and no guessed windows, (a) cannot act.
- **Settings:** `--mtp-max-t M` counts the window's tokens (`2` = one MTP draft, `4` = three). Guessed windows off:
  `STRATA_PIPELINE_DEBUG=1 STRATA_PIPELINE_THETA=1.1` (report 0164: theta gates the launch of B). Prompt lookup off:
  find the setting that stops lookup drafts entirely for each config (`--lookup-max-t 0` only restores the old window
  sizes, by the comment in `generate.cpp`; check the options and the docs, and confirm from the counters that no
  lookup draft is made). If a config uses vanilla's pipelined windows (`--pipeline-windows`), run it without them.
  `--spec-min-p` as each config has it (0.5 in all of report 0164's).
- The slice: **`session-0156a` late**, `--start 66 --limit 42` (warm-up first). Greedy: every draft is verified, the
  tokens are the target's.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs.
- Configs and engines: report 0164's `nv`, `r1`, `g4`, `c3r-m2` and report 0162's `2x` (`out/handoff-0164/configs/`,
  `out/handoff-0162/configs/`), report 0155's builds.

## Tasks
1. **Configs** in `out/handoff-0165/configs/`, each with MTP the only draft source, no guessed windows, no pipelined
   windows:

   | Name | From | MTP drafts per window |
   | --- | --- | --- |
   | `nv-a1` | `nv` | one (`--mtp-max-t 2`) |
   | `r1-a1` | `r1` | one |
   | `2x-a1` | `2x` | one |
   | `g4-a1` | `g4` | one |
   | `c3r-a1` | `c3r-m2` | one |
   | `nv-a3` | `nv` | three (`--mtp-max-t 4`) |
   | `g4-a3` | `g4` | three |

   From each start: the draft sources and window sizes the start log gives, the drafter's card, and that guessed
   windows and lookup are off.
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back: `nv-a1`, `r1-a1`, `2x-a1`,
   `g4-a1`, `c3r-a1`, `nv-a3`, `g4-a3`, `nv-a1`.
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
75 minutes of GPU runs.

## Completion Criteria
- The eight replays, or where the set stopped and why.

## Reporting
- Per start: the items of task 1. Per replay: the counters that show no lookup draft and no guessed window.
- **Per replay:** MTP drafts and the share accepted, overall and per draft position (first, second, third) if the
  counters give it, and per phase (thinking, tool calls) if they can be split; windows, tokens per window, ms per
  window; engine decode tok/s with thinking and tool calls; generated tokens.
- **The verdict:** with one MTP draft, do the splits (`2x-a1`, `g4-a1`, `c3r-a1`) still accept fewer than the single
  cards (`nv-a1`, `r1-a1`)? If they do, (b): by how much, and whether it differs between `2x` (two HIP cards), `g4`
  (drafter on the 4070) and `c3r` (drafter beside the head). If they do not, (a): the gap of report 0164 came from
  what lookup and guessed windows took. With three drafts (`nv-a3`, `g4-a3`): the same, per position.
- The two `nv-a1` runs and their difference.
- Non-finite events, window failures, penalty fallbacks.
