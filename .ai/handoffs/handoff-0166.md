# Handoff 0166

## Tier
1

## Objective
The missing like-for-like baseline (the Human User, 2026-12-23): one R9700 alone limited to 16 GB, against 1+1 at
16 GB (`g4`), in the replay of the development slice and in the long-prompt quick bench. No engine change, no build.
**Runs after handoff 0165.**

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0162 (`session-0156a` late): prompt tok/s `r1` (32 GB) 1,280, `g4-32` 1,257, `g4` (R9700 limited to 16 GB)
  974. `g4` and `g4-32` differ only in the R9700's reserve, so the 16 GB limit makes `g4`'s gap to `r1`. That
  comparison is not like for like: `r1` used the whole card.
- Reports 0118 and 0119 have the 16 GB pair as a quick bench on older engines (0109): 1+1 with 15 front layers against
  the limited R9700 alone +10% (4K), -6% (16K), +13% (32K), +13% (64K), +11% (128K). No replay exists.
- Report 0164: `r1` is best at windows of 4 tokens (`r1-m4`, 100.9 tok/s decode, 1,292 prompt, 32 GB).
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; back to back, no cool-downs;
  within about 3%: undecided.
- Engines: report 0155's builds (`aea8877ab`).

## Tasks
1. **Configs** in `out/handoff-0166/configs/`:

   | Name | From | Change |
   | --- | --- | --- |
   | `g4` | 0164 `g4` | - |
   | `r1-16` | 0164 `r1-m4` | the R9700's `--vram-reserve-mib` set to `g4`'s host reserve (16550), nothing else |

   From each start: expert slots of all experts there, VRAM free after load and the R9700's VRAM in use (both configs
   must leave about the same amount unused), the drafter's card, the resident K/V cells, the prompt chunk, the context
   (at least 245,760), any LOW warning. If `r1-16` cannot start with that context, say what it needs and stop.
2. **Replays** of `session-0156a` late (`--start 66 --limit 42`, warm-up first), `bench_set.py --tool replay
   --sysprobe --no-thp`, one each, back to back: `g4`, `r1-16`, `g4`.
3. **Quick benches:** `g4`, then `r1-16`, one call each, `--bench "--long 64k,128k --think"` (default runs 3).
4. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
50 minutes of GPU runs: about 27 for the replays, the rest for the quick benches.

## Completion Criteria
- The three replays and the two quick benches, or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- Per replay: engine decode tok/s, thinking and tool-call tok/s, drafts accepted, prompt tok/s (and median), seconds
  spent reading, tokens read, wall time; RAM (MemAvailable minimum, used), CPU % and package W, power and fan average
  per card, energy per token. The two `g4` runs and their difference; `r1-16` against their mean, decode and prompt.
- Quick benches: prompt tok/s per length (median and range) and decode for both; `g4` against `r1-16` in percent, and
  whether the ranges overlap. Beside them report 0119's pair.
- Whether 1+1 at 16 GB beats the R9700 alone at 16 GB on prompts and on decode, in the replay (reads of about 1,300
  tokens a request, one chunk) and at long prompts.
- Non-finite events, window failures, pauses, penalty fallbacks.
