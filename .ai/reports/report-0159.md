# Report 0159

**Status: Completed.** All four replays of `session-0156c`'s middle slice ran back to back: `c3df-32`, `c3df-32-w8`,
`c3df14-32`, `c3df-32`.

**Result:** of the two changes, only **14 front layers with all their experts (`c3df14-32`)** helps:
- **VRAM on the 4070:** 477 MiB free and no LOW warning.
- **GPU pauses:** 2, 1.9 s in all, against 7 (6.3-8.2 s) in each `c3df-32` run.
- **Prompt reading:** +7.4% against the `c3df-32` mean. Decode is unchanged (-0.3%, undecided).

The smaller drafter window frees only 3-4 MiB: the LOW warning and the pauses remain.

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. All four starts used the MTP drafter (`"drafting":
  "mtp"`), on the 4070 in every start.
- Engines: report 0155's builds (`aea8877ab`).
- GPU time: about 30 minutes of the 35 (7.2-7.7 min per replay).
- Checks: all after-run checks were normal and the kernel log excerpts are empty. No GPU process is left running.
- Input: `session-0156c`, `--start 45 --limit 34`, with the recorded pauses, warm-up first.
- No engine change and no build.

**Deviations from the handoff:**
- **The smaller window is 8,192, not 16,384.** Report 0158's `c3df-32` already runs `--mtp-window 16384`, so per the
  handoff this run uses 8,192. It is named `c3df-32-w8`, not `c3df-32-w16`.
- **The first run has no start snapshot.** The driver called a snapshot script that did not exist yet. That row uses
  the system probe's first sample instead, taken while the engine had not yet loaded (marked * below). The other three
  starts have proper snapshots.

## Starts (task 1)

| Run | 4070 / R9700 #1 / #2 layers | Slots of all experts of their layers: 4070 / #1 / #2 | VRAM free after load MiB: 4070 / #1 / #2 | Context | LOW |
|---|---|---|---|---:|---|
| `c3df-32` (both) | 0-14 / 15-31 / 32-47 + head | 7680/7680, 8704/8704, 8192/8192 | **159** / 10,430 / 10,386 | 262,144 | yes ("add `--vram-reserve-mib 909`") |
| `c3df-32-w8` | 0-14 / 15-31 / 32-47 + head | 7680/7680, 8704/8704, 8192/8192 | **163** / 10,430 / 10,386 | 262,144 | yes ("add 905") |
| `c3df14-32` | 0-13 / 14-31 / 32-47 + head | **7168/7168**, 9216/9216, 8192/8192 | **477** / 9,648 / 10,386 | 262,144 | **no** |

- **Experts:** `c3df14-32` started with the fixed 7,168-slot cache on the 4070, so it holds all experts of its 14
  layers.
- **Context:** every config holds 262,144 tokens; the slice's largest prompt is 179,175 tokens.
- **PCI addresses** (as in report 0158):
  - R9700 #1: `0000:03:00.0`.
  - R9700 #2: `0000:07:00.0`.
  - 4070: `0000:04:00.0`.
- **The drafter** is on the 4070 in every start. Its K/V is a ring of the window over a pinned host copy in every
  start: no log has "keeping it in VRAM". The engine does not log the ring's own MiB; the difference between the two
  windows shows it is small:

  | Run | Window | Draft layer | Drafter total on the 4070 |
  |---|---:|---:|---:|
  | 16,384 runs | 16,384 | 1,093 MiB | 1,272 MiB |
  | `c3df-32-w8` | 8,192 | 1,090 MiB | 1,269 MiB |

  Halving the window saves about 3 MiB: the ring is only a few MiB.

## Replays (tasks 2 and 3)

For every run: 34 requests, 0 errors, 0 prompt mismatches, 65,137 tokens read. The warm-up is 114,203 prompt tokens.
Thinking and tool-call figures are tok/s from `/metrics`, with the seconds in brackets. No answering phase.

| Run | Wall s | Warm-up s | Decode tok/s | Thinking | Tool calls | Overall | Drafts accepted | Prompt tok/s | Generated | GPU pauses: n, longest, total |
|---|---:|---:|---:|---|---|---:|---:|---:|---:|---|
| `c3df-32` (1) | 403.5 | 29.0 | 142.52 | 116.3 (142) | 161.1 (203) | 142.7 | 82.1% | 1,822.0 | 51,499 | 7, 3.9 s, 8.2 s |
| `c3df-32-w8` | 420.4 | 27.2 | 141.81 | 112.9 (144) | 160.6 (219) | 141.7 | 81.4% | 1,879.9 | 53,913 | 10, 1.5 s, 5.2 s |
| `c3df14-32` | 404.3 | 24.5 | 141.02 | 113.9 (149) | 160.7 (200) | 140.7 | 81.5% | 1,929.8 | 51,443 | **2, 1.2 s, 1.9 s** |
| `c3df-32` (2) | 387.7 | 28.9 | 140.38 | 113.9 (155) | 163.4 (174) | 140.1 | 81.6% | 1,770.7 | 48,499 | 7, 3.7 s, 6.3 s |

**The two `c3df-32` runs:** decode 142.52 and 140.38 (-1.5%), prompt 1,822.0 and 1,770.7 (-2.8%). Their mean is
141.45 decode and 1,796.3 prompt.

| Run | Decode vs `c3df-32` mean | Prompt vs `c3df-32` mean | Decode vs 0158 `c3` (147.11) | Prompt vs 0158 `c3` (1,864.6) |
|---|---:|---:|---:|---:|
| `c3df-32-w8` | +0.3% (undecided) | +4.7% | -3.6% | +0.8% |
| `c3df14-32` | -0.3% (undecided) | **+7.4%** | -4.1% | +3.5% |

- **The 0158 `c3` columns** are from another session, for orientation only. Against them, `c3df-32` itself averaged
  -3.9% decode and -3.7% prompt here (-1.9% and -4.4% in report 0158).
- **`c3df-32-w8`'s +4.7% prompt** comes with the same LOW state, 10 pauses and nearly the same VRAM as `c3df-32`. With
  one run it is not attributable to the window.
- **Generated tokens differ by run (48,499-53,913)** under greedy sampling, as in report 0158: some requests stop
  earlier. Wall time is therefore not comparable; tok/s is.

## Per physical card, timed part

The 4070 has no junction sensor (its core temperature is shown) and no fan RPM. "Clock while busy" is the median
graphics clock at 50% busy or more.

| Run | Card | Busy % | W avg / peak | Junction avg / peak °C | Fan % avg / peak | Clock while busy MHz |
|---|---|---:|---|---|---|---:|
| `c3df-32` (1) | #1 03:00.0 | 76.7 | 181 / 332 | 77.1 / 95 | 42.1 / 43.9 | 3,111 |
| | #2 07:00.0 | 53.4 | 128 / 330 | 67.3 / 99 | 37.4 / 44.7 | 2,303 |
| | 4070 04:00.0 | 50.9 | 154 / 213 | 56.8 / 69 | 40.5 / 56 | 2,805 |
| `c3df-32-w8` | #1 | 77.5 | 189 / 328 | 84.1 / 98 | 43.4 / 48.6 | 3,101 |
| | #2 | 54.0 | 135 / 274 | 79.0 / 101 | 34.6 / 45.9 | 2,301 |
| | 4070 | 51.9 | 155 / 220 | 57.3 / 68 | 40.0 / 47 | 2,790 |
| `c3df14-32` | #1 | 78.6 | 197 / 339 | 85.0 / 97 | 44.8 / 51.0 | 3,114 |
| | #2 | 53.8 | 134 / 263 | 79.9 / 98 | 34.4 / 46.7 | 2,291 |
| | 4070 | 49.5 | 149 / 190 | 57.0 / 69 | 38.2 / 46 | 2,805 |
| `c3df-32` (2) | #1 | 76.5 | 187 / 316 | 84.2 / 98 | 43.5 / 48.6 | 3,103 |
| | #2 | 53.1 | 134 / 269 | 80.2 / 99 | 34.6 / 49.8 | 2,291 |
| | 4070 | 52.2 | 154 / 212 | 57.1 / 68 | 39.9 / 47 | 2,790 |

- **Load moves to R9700 #1 with `c3df14-32`.** #1 takes layer 14 as well and draws about 10 W more on average than
  in `c3df-32`. Its fan peaks at 51.0% against 48.6%.
  - #2 minus #1 power: -62.5 W in `c3df14-32`, against -52 to -54 W in the others.
  - The loudest fan is still at most 51%.
- **Whole machine:** CPU 6.0-6.1% and package 46.7-47.6 W on average in every run. MemAvailable stayed at 46.4 GB or
  more; swap peaked at 694 MiB.

**Values at each start:**

| Run | #1: edge / junction / mem °C, W, fan % (RPM) | #2: edge / junction / mem °C, W, fan % (RPM) | 4070: °C, W, fan % |
|---|---|---|---|
| `c3df-32` (1)* | 33 / 35 / 34, 38, 24.7 (1,168) | 29 / 31 / 32, 13, 24.7 (1,101) | 46, 11.3, 0 |
| `c3df-32-w8` | 66 / 67 / 72, 16, 38.8 (1,914) | 57 / 60 / 66, 15, 28.6 (1,354) | 46, 54.9, 40 |
| `c3df14-32` | 69 / 70 / 76, 22, 40.8 (2,028) | 60 / 63 / 70, 17, 27.8 (1,304) | 47, 55.6, 40 |
| `c3df-32` (2) | 68 / 69 / 76, 19, 42.7 (2,115) | 61 / 63 / 70, 19, 24.7 (1,185) | 47, 55.5, 38 |

\* The system probe's first sample, not a snapshot (see "How the runs went").

**Drift over the set:** only the first run started from cold cards. Its junction averages are 7-13 °C lower than in
the warm runs.

## Does either change remove the LOW warning and the pauses?

- **Drafter window 8,192:** no. It frees 4 MiB (163 MiB instead of 159); the LOW warning stays, and the run had 10
  pauses (5.2 s in all).
  - Decode is unchanged (+0.3%). Prompt +4.7%, which is not attributable to the window with one run.
  - The ring is only a few MiB, so the window is not where the 4070's VRAM goes.
- **14 front layers with all 7,168 experts:** yes. 477 MiB free, no LOW warning, and 2 pauses (1.9 s in all) against
  7 (6.3-8.2 s).
  - Prompt reading +7.4% against the `c3df-32` mean, the only difference outside the 3% band. Decode unchanged
    (-0.3%).
  - It moves layer 14 to R9700 #1: about +10 W there and a fan peak of 51% instead of 48.6%. The fans stay quiet
    (every card at 51% or below).
- **Pauses are not only a 4070 VRAM effect.** Report 0158's `c3` runs also had 2 pauses each. The pause lines do not
  say which card paused.

## Events

- **None:** no non-finite logits, window failures or front-link errors, no engine restarts, no `hogged` lines, and no
  warm-up errors.
- **No penalty fallbacks:** the replay's greedy requests carry no penalties.

## Files

- **Runs:** `out/handoff-0159/replay-<run>/`.
- **Summaries:** `summary-0159.md` (all tables), `replay-summary.md` (`replay_session.py summary`), `sys.md`
  (`system_probe.py report`).
- **Start snapshots:** `start-snapshots.jsonl` (the last three runs).
- **Driver:** `drive.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0159-configs.py`, `0159-runner.py`, `0159-snap.py`, `0159-summary.py`.
