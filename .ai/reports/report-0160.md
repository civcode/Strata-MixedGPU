# Report 0160

**Status: Completed.** All four replays of `session-0156c`'s middle slice ran back to back, in the planned order:
`c3df14-32`, `c3df14-31`, `c3df14-30`, `c3df14-32`.

**Result:**
- **Moving layers to R9700 #2 narrows the power gap but does not close it.** #2 minus #1 power:

  | `c3df14-32` | `c3df14-31` | `c3df14-30` |
  |---|---|---|
  | -60.5 / -63.8 W | -36.8 W | -25.3 W |

- **`c3df14-30` is the most even** of the three, but #2 still draws 25 W less than #1.
- **No measurable cost or gain in tok/s:** every run is within 1.3% of the `c3df14-32` mean in decode and prompt.
  The two `c3df14-32` runs themselves differ by 2.5% in decode.
- **Energy per token is the same** for every split (4.07-4.10 J).
- **The fans stay quiet:** every card's fan peaks at 55.7% or below. Each layer moved raises #2's peak fan, from 45-49%
  to 55.7%, and lowers #1's.

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. All four starts used the MTP drafter (`"drafting":
  "mtp"`), on the 4070. The drafter window is 16,384, with its K/V as a ring over a pinned host copy; the drafter uses
  1,272 MiB in all.
- Engines: report 0155's builds (`aea8877ab`).
- GPU time: about 30 minutes of the 35 (7.1-7.7 min per replay).
- Checks: all after-run checks were normal and the kernel log excerpts are empty. No GPU process is left running.
- Input: `session-0156c`, `--start 45 --limit 34`, with the recorded pauses, warm-up first.
- No engine change and no build.

## Starts (task 1)

| Run | 4070 / R9700 #1 / #2 layers | Slots of all experts of their layers: 4070 / #1 / #2 | VRAM free after load MiB: 4070 / #1 / #2 | Context | LOW |
|---|---|---|---|---:|---|
| `c3df14-32` (both) | 0-13 / 14-31 / 32-47 + head | 7168/7168, 9216/9216, 8192/8192 | 477 / 9,648 / 10,386 | 262,144 | no |
| `c3df14-31` | 0-13 / 14-30 / 31-47 + head | 7168/7168, 8704/8704, 8704/8704 | 477 / 10,898 / 9,136 | 262,144 | no |
| `c3df14-30` | 0-13 / 14-29 / 30-47 + head | 7168/7168, 8192/8192, 9216/9216 | 477 / 12,140 / 7,902 | 262,144 | no |

- **PCI addresses** (as in reports 0158 and 0159):
  - R9700 #1: `0000:03:00.0`.
  - R9700 #2: `0000:07:00.0`.
  - 4070: `0000:04:00.0`.
- **Context:** the slice's largest prompt is 179,175 tokens.

## Replays (tasks 2 and 3)

For every run: 34 requests, 0 errors, 0 prompt mismatches, 65,137 tokens read. The warm-up is 114,203 prompt tokens.
Thinking and tool-call figures are tok/s from `/metrics`, with the seconds in brackets. No answering phase.

| Run | Wall s | Warm-up s | Decode tok/s | Thinking | Tool calls | Overall | Drafts accepted | Prompt tok/s | Generated | GPU pauses: n, longest, total |
|---|---:|---:|---:|---|---|---:|---:|---:|---:|---|
| `c3df14-32` (1) | 387.4 | 24.4 | 140.68 | 115.4 (153) | 162.0 (178) | 140.5 | 81.2% | 1,916.4 | 48,947 | 7, 1.5 s, 5.6 s |
| `c3df14-31` | 396.0 | 24.7 | 141.63 | 112.7 (140) | 161.6 (199) | 141.4 | 82.0% | 1,900.6 | 50,409 | 3, 2.5 s, 4.8 s |
| `c3df14-30` | 421.8 | 25.1 | 141.31 | 114.2 (150) | 159.6 (217) | 141.0 | 82.4% | 1,946.7 | 54,090 | 2, 3.7 s, 4.1 s |
| `c3df14-32` (2) | 410.6 | 24.5 | 144.17 | 114.6 (130) | 161.1 (225) | 144.1 | 82.5% | 1,934.0 | 53,540 | 2, 4.6 s, 4.7 s |

**The two `c3df14-32` runs:** decode 140.68 and 144.17 (+2.5%), prompt 1,916.4 and 1,934.0 (+0.9%). Their mean is
142.43 decode and 1,925.2 prompt.

| Against the `c3df14-32` mean | Decode | Prompt |
|---|---:|---:|
| `c3df14-31` | -0.6% (undecided) | -1.3% (undecided) |
| `c3df14-30` | -0.8% (undecided) | +1.1% (undecided) |

- **Generated tokens differ by run (48,947-54,090)** under greedy sampling, as in reports 0158 and 0159. Wall time
  is therefore not comparable; tok/s and J per token are.
- **Pauses vary from run to run.** `c3df14-32` had 7 and then 2 here (2 in report 0159). Every run had 4-6 s of
  pauses in all.

## Per physical card, timed part

The 4070 has no junction sensor (its core temperature is shown). "Clock while busy" is the median graphics clock at
50% busy or more.

| Run | Card | Busy % | W avg / peak | Junction avg / peak °C | Fan % avg / peak | Clock while busy MHz |
|---|---|---:|---|---|---|---:|
| `c3df14-32` (1) | #1 03:00.0 | 77.9 | 191 / 338 | 81.5 / 97 | 42.8 / 46.7 | 3,120 |
| | #2 07:00.0 | 53.6 | 131 / 281 | 71.5 / 99 | 35.9 / 44.7 | 2,314 |
| | 4070 04:00.0 | 47.7 | 148 / 200 | 56.2 / 69 | 40.2 / 52 | 2,805 |
| `c3df14-31` | #1 | 74.8 | 181 / 328 | 83.8 / 97 | 42.6 / 46.7 | 3,039 |
| | #2 | 57.5 | 144 / 307 | 80.3 / 101 | 38.0 / 55.7 | 2,352 |
| | 4070 | 50.0 | 149 / 202 | 56.7 / 69 | 38.6 / 45 | 2,805 |
| `c3df14-30` | #1 | 74.9 | 176 / 320 | 83.0 / 98 | 41.7 / 43.9 | 3,008 |
| | #2 | 59.8 | 150 / 295 | 81.2 / 102 | 39.3 / 55.7 | 2,399 |
| | 4070 | 49.0 | 150 / 205 | 57.2 / 70 | 39.5 / 48 | 2,790 |
| `c3df14-32` (2) | #1 | 78.7 | 201 / 331 | 85.3 / 96 | 45.6 / 51.0 | 3,133 |
| | #2 | 55.1 | 137 / 280 | 79.7 / 99 | 35.2 / 48.6 | 2,318 |
| | 4070 | 48.7 | 150 / 204 | 57.2 / 69 | 39.4 / 46 | 2,790 |

| Run | #2 minus #1 W avg | #2 / #1 W | Peak fan #1 / #2 % | Whole CPU % | CPU package W avg / peak | MemAvailable min MiB | Swap peak MiB |
|---|---:|---:|---|---:|---|---:|---:|
| `c3df14-32` (1) | -60.5 | 0.68 | 46.7 / 44.7 | 6.0 | 46.7 / 75.0 | 46,483 | 456 |
| `c3df14-31` | -36.8 | 0.80 | 46.7 / 55.7 | 6.0 | 47.0 / 81.6 | 46,602 | 559 |
| `c3df14-30` | **-25.3** | **0.86** | 43.9 / 55.7 | 6.0 | 46.9 / 84.6 | 46,492 | 466 |
| `c3df14-32` (2) | -63.8 | 0.68 | 51.0 / 48.6 | 6.0 | 47.2 / 80.5 | 46,462 | 467 |

**Energy per generated token.** This is an estimate: the three cards' average W plus the CPU package's average W,
times the wall time, divided by the generated tokens.

| Run | Cards W | CPU package W | J per token |
|---|---:|---:|---:|
| `c3df14-32` (1) | 469.6 | 46.7 | 4.09 |
| `c3df14-31` | 474.1 | 47.0 | 4.09 |
| `c3df14-30` | 475.5 | 46.9 | 4.07 |
| `c3df14-32` (2) | 487.5 | 47.2 | 4.10 |

**Values at each start** (snapshots taken just before each `bench_set.py` call):

| Run | #1: edge / junction / mem °C, W, fan % (RPM) | #2: edge / junction / mem °C, W, fan % (RPM) | 4070: °C, W, fan % |
|---|---|---|---|
| `c3df14-32` (1) | 42 / 42 / 42, 11, 24.7 (1,195) | 36 / 38 / 38, 12, 24.7 (1,115) | 44, 10.9, 0 |
| `c3df14-31` | 68 / 69 / 75, 18, 42.0 (2,077) | 59 / 61 / 68, 18, 31.0 (1,436) | 46, 55.3, 40 |
| `c3df14-30` | 69 / 69 / 76, 15, 42.7 (2,118) | 59 / 61 / 68, 15, 28.6 (1,339) | 46, 55.2, 41 |
| `c3df14-32` (2) | 68 / 69 / 74, 16, 36.9 (1,818) | 59 / 61 / 68, 17, 27.8 (1,326) | 46, 55.0, 41 |

**Drift over the set:** only the first run started from cool cards. Its #2 junction averaged 71.5 °C, against
79.7 °C in the last run. The second `c3df14-32` ran 2.5% faster in decode with warm cards, the opposite direction to
report 0159's pair (-1.5%). The difference is run-to-run noise, not warming.

## Which split

- **Most even: `c3df14-30`** (R9700 #1 14-29, #2 30-47 + head).
  - Power: #2 at 150 W and #1 at 176 W, a gap of -25 W against about -62 W for `c3df14-32`. Busy 59.8% against
    74.9%.
  - Cost: none measurable. Decode -0.8% and prompt +1.1%, both undecided. Energy per token is the same.
  - #2's fan peaks at 55.7% instead of 45-49%, while #1's falls to 43.9%. The loudest fan in the system is 55.7%,
    still far below `c3`'s 78-80% (report 0158).
- **The gap may not close fully** with one more layer moved (`"29"`, not run): from 32 to 31 to 30, each layer narrowed
  it by about 11-25 W, and #2 also holds the head.
- **With the drafter on the 4070,** #2 runs at a lower clock while busy (about 2,300-2,400 MHz against #1's
  3,000-3,130). This is the same pattern as reports 0158 and 0159.

## Events

- **None:** no non-finite logits, window failures or front-link errors, no engine restarts, no LOW warnings, no
  `hogged` lines, and no warm-up errors.
- **No penalty fallbacks:** the replay's greedy requests carry no penalties.

## Files

- **Runs:** `out/handoff-0160/replay-<run>/`.
- **Summaries:** `summary-0160.md` (all tables), `replay-summary.md` (`replay_session.py summary`), `sys.md`
  (`system_probe.py report`).
- **Start snapshots:** `start-snapshots.jsonl`.
- **Driver:** `drive.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0160-configs.py`, `0160-runner.py`, `0160-snap.py`, `0160-summary.py`.
