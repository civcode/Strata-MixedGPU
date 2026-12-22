# Handoff 0162

## Tier
1

## Objective
The settled configurations, one slice each (the Human User, 2026-12-22): every mixed configuration we settled on
beside the single-card and same-card setups it must beat, on the development slice report 0157 picks, with prefill
and decode and
next to them RAM, CPU, power and fans. A snapshot for a review, before the CPU-count evaluation. No engine change,
no build. **Runs after handoff 0157.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `.ai/PROJECT.md`: mixed split must beat a single card in every case; an all-over improvement is faster prompt
  reading with decode on par; balance, fan noise, RAM and CPU count beside tok/s (trade-offs are expected: a few
  percent of decode for less RAM, CPU, power or noise can be a valid option).
- The R9700 alone has never been measured (the Human User, 2026-12-22: include it as a single-card baseline).
- **The slice: chosen by report 0157** (the Human User, 2026-12-22: 0162 is the first benchmark of the new method, so
  it runs on the slice the replay test picks). Fixed rule, applied from 0157's results before task 1:
  - Two pairs from 0157: 1+1 (`g4` against `nv`) and 1+2 (`c3df14-32` against `2x`), each a difference in percent per
    slice for decode and prompt, and each with its median over the nine slices.
  - 0157 is **conclusive** when (1) no replay of the four configs had a prompt mismatch, (2) the two runs of each of
    the four on `0156c` middle differ by at most 3% in decode, and (3) at least one slice lies, for both pairs, within
    3 points of the pair's median on decode and within 10 points on prompt.
  - If conclusive: among the slices meeting (3), the one with the smallest sum over both pairs of
    |decode - median| / 3 + |prompt - median| / 10 (in percentage points); on a tie `0156c` middle. If not:
    `0156c` middle (`--start 45 --limit 34`), as in reports 0158-0163.
  - Say which rule applied, with the numbers. The slice's `--start` / `--limit` from `.ai/DATA.md`; warm-up first
    unless it starts at 0. Contexts reach 241,180: every config holds at least 245,760.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): one replay per config, `nv` first and last, back to
  back, no cool-downs; within about 3%: undecided.
- Engines: report 0155's builds (`aea8877ab`) for every config, so all run the same engine.

## Tasks
1. **Configs** in `out/handoff-0162/configs/`, every one on 0155's builds, each holding at least 245,760 of context:

   | Name | What | From |
   | --- | --- | --- |
   | `nv` | the 4070 alone | report 0150's `nv` |
   | `r1` | one R9700 alone (`03:00.0`), all layers, the drafter on it | report 0152's `2x` with that one card |
   | `2x` | the two R9700s, no front stage | report 0152's `2x` |
   | `g4` | 1+1 at 16 GB: the 4070 (drafter, guess gate theta 0.4, front priority) + one R9700 limited to 16 GB | report 0150's `g4` |
   | `g4-32` | 1+1 at 32 GB: as `g4` with the R9700's whole memory (the host reserve of report 0147's 32 GB configs) | report 0150's `g4` |
   | `c3-34` | 1+2, the drafter on R9700 #2, layer split 34 | report 0158's `c3-34` |
   | `c3df14-32` | 1+2, the drafter and all 7,168 experts on the 4070 (layers 0-13), layer split 32 | report 0160's `c3df14-32` |

   `nv` and `g4` were built for the 0149 engines: check from the start log that their settings still apply (the
   drafter's card, the gate, the pipeline mode) and say what had to change. From each start: the layer plan per card,
   the drafter's card, expert slots per card against all experts of its layers (and how many experts the CPU serves),
   VRAM free per card after load, the context, the CPU pool's threads, the LOW warning if any.
2. **Replays**, `bench_set.py --tool replay --sysprobe --no-thp`, one each, back to back, in this order: `nv`, `r1`,
   `g4`, `g4-32`, `2x`, `c3-34`, `c3df14-32`, `nv`.
3. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
110 minutes of GPU runs (eight replays; the single cards read the 150K warm-up slowly).

## Completion Criteria
- The eight replays, or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- **One table, a row per config:** decode tok/s, thinking and tool-call tok/s, drafts accepted, prompt tok/s and tokens
  read, wall time; **RAM:** MemAvailable minimum, used average and peak, the engine processes' PSS and RSS peak, swap
  peak; **CPU:** whole machine average and peak %, CPU package W average, the CPU pool's busy share if logged;
  **power:** each card's average W, all cards together, energy per generated token (cards plus CPU package over the
  timed part); **VRAM** used per card; **fans:** duty average and peak per card, and each card's
  fan histogram (5-point bands, share of the timed part, as in report 0161). The values at each start.
- **Comparisons**, decode and prompt in percent: `g4`, `g4-32` against `nv` and against `r1`; `r1` against `nv`;
  `c3-34`, `c3df14-32` against `2x` and against `r1`. The two `nv` runs and their difference (drift).
- Which mixed configs beat every single-card setup on prompt with decode on par (within 3%), which trade decode for
  something else (RAM, CPU, power, noise), and which do not beat their baseline.
- Non-finite events, window failures, pauses, penalty fallbacks.
