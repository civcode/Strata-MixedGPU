# Handoff 0157

## Tier
1

## Objective
The replay test of the new recordings (the Human User, 2026-12-22, overnight): before any longer campaign, check
that `session-0156a/b/c` and their nine slices replay cleanly on 1+1 and 1+2, how far two runs of a slice differ,
and whether the three recordings and the three segments give the same answer, with the 1+1 target pair: the 4070
alone (`nv`) against 1+1 `g4`. No engine change, no build.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- The recordings and their slices: `.ai/DATA.md` (`session-0156a/b/c`, report 0156). Contexts reach 241,180
  tokens: every config must hold at least 245,760.
- `replay_session.py run --start M` (`chat/replay-warm`, merged): a middle or late slice first sends request M-1,
  untimed and cut to one token (`warmup.json`), so the slice starts with its context cached; `--cold` without it.
  The warm-up reads up to about 240K tokens and warms the cards: give its wall time, and keep the probe's averages to
  the timed part (from the warm-up's end).
- `replay_session.py summary` now gives prompt tok/s (every token read over all prompt time, the engine's clock), the
  tokens read and the median of the requests' own rates: use these, not a script's own formula.
- **Fixed plan** (`.ai/PROJECT.md`, "Replays of a recording"): every run below is set; none is added or dropped for a
  result, and there is no wait that depends on a measurement. A difference within about 3% is reported as undecided.
- The slices' thinking / tool-call mix (from the recordings' stream chunks; the Human User's numbers, 2026-12-22):

  | Slice | early | middle | late |
  | --- | --- | --- | --- |
  | 0156a | 75.7% / 24.2% | 34.8% / 65.0% | 49.3% / 50.6% |
  | 0156b | 44.9% / 55.0% | 24.2% / 75.7% | 27.6% / 72.2% |
  | 0156c | 51.4% / 48.5% | 35.0% / 65.0% | 35.4% / 64.6% |

  A slice's mix sets its tok/s more than the config does: compare configs within a slice only.
- Configs and engines, unchanged: `nv` and `g4` from report 0150 (`out/handoff-0150/configs/`, the engines they
  name); `c3` from report 0155 (`out/handoff-0155/configs/c3.json`, 0155's builds).

## Tasks
1. **Context:** from one start of each config (`nv`, `g4`, `c3`) the context it holds (`max_context`), the layer plan,
   the drafter's card, expert slots per card and VRAM free after load. A config under 245,760: raise its context in a
   copy (`out/handoff-0157/configs/`) with the setting its config already uses, and give what that changed (slots,
   VRAM free); the runs below use the copy. If a config cannot hold 245,760 at all, leave it out of task 2 and say so;
   the rest of the plan stays as it is.
2. **The nine slices**, `bench_set.py --tool replay --sysprobe --no-thp`, one run each, with `--start`/`--limit` from
   `.ai/DATA.md`, in this order: for each recording a, b, c, and in it early, middle, late: `nv`, then `g4`
   (18 replays).
3. **Spread:** `nv`, then `g4`, once more on `0156c` middle (2 replays, after task 2).
4. **1+2:** `c3` on `0156c` middle (1 replay, last).
5. `replay_session.py summary` over every run; `system_probe.py report`.

## Hardware Test Budget
270 minutes of GPU runs, overnight (21 replays with their starts and warm-ups). The runs are detached
(`bench_set.py`, memory watchdog); stop cooperatively.

## Completion Criteria
- The 21 replays, or where the set stopped and why.

## Reporting
- Task 1 per config.
- Per replay: wall time, the warm-up's prompt tokens and wall time (middle and late), requests, prompt mismatches,
  errors, engine decode tok/s, drafts accepted, prompt tok/s (and median), tokens read, phase table.
- **Per slice:** `g4` against `nv` in percent, decode and prompt; beside it the slice's thinking / tool-call mix.
  Whether the three recordings and the three segments agree (same sign; the size of the spread between them); which
  single slice comes closest to the median over the nine, decode and prompt.
- **Spread:** the two runs of `nv` and of `g4` on `0156c` middle, the difference of each in percent; the first and
  second `nv` run also show the drift over the night.
- `c3` on `0156c` middle: mismatches, decode, prompt, against `nv` and `g4` of the same slice.
- Per replay and card: power and utilisation, and the fan: duty and RPM over the timed part, the time until it
  settles (within 5 percentage points of its value in the last two minutes), and its peak.
- Non-finite events, window failures, pauses, penalty fallbacks.
