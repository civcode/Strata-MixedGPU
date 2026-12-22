# Report 0158

**Status: Completed.** All six replays of `session-0156c`'s middle slice ran, back to back, in the planned order:
`c3`, `c3-33`, `c3-34`, `c3df`, `c3df-32`, `c3`.

**Result:**
- **`c3-34` evens the power between the R9700s:** #2 draws 2.8 W more than #1 on average, against +67 to +74 W with
  `c3`.
- **`c3-34` lowers the loud card's fan:** R9700 #2 peaks at 68.6% duty, against 77.6% and 80.0% with `c3`.
- **Cost of `c3-34`: no measurable difference.** Decode is 0.4% below `c3` and prompt reading 1.4% above it, both
  inside the 3% undecided band.
- **Drafter on the 4070 (`c3df`, `c3df-32`):** the quietest fans (all three cards at 51% or below), but prompt
  reading costs 4-5%, and `c3df` decode 4.9%.

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. All six starts used the MTP drafter (`"drafting":
  "mtp"`).
- Engines: report 0155's builds (`aea8877ab`).
- GPU time: about 45 minutes of the 75 (7.1-7.6 min per replay, start and warm-up included).
- Checks: all six after-run checks were normal and the kernel log excerpts are empty. No GPU process is left
  running.
- Input: `session-0156c` (`.ai/DATA.md`; the SHA-256 matches), `--start 45 --limit 34`, with the recorded pauses.
- **Handoff update:** the turn started on `c79fc15e0`, which had 5-minute cool-downs. The driver was stopped inside
  the first cool-down, before any GPU process had started. It was restarted under `49081cf9f`, with no cool-downs and
  a snapshot of every card just before each start.
- No engine change and no build.

## Starts (task 1)

| Run | 4070 / R9700 #1 / #2 layers | Drafter | Slots of all experts of their layers: 4070 / #1 / #2 | VRAM free after load MiB: 4070 / #1 / #2 | Context | LOW |
|---|---|---|---|---|---:|---|
| `c3` (both) | 0-14 / 15-30 / 31-47 + head | R9700 #2 | 7680/7680, 8192/8192, 8704/8704 | 1,005 / 11,682 / 7,848 | 262,144 | no |
| `c3-33` | 0-14 / 15-32 / 33-47 + head | R9700 #2 | 7680/7680, 9216/9216, 7680/7680 | 1,005 / 9,196 / 10,326 | 262,144 | no |
| `c3-34` | 0-14 / 15-33 / 34-47 + head | R9700 #2 | 7680/7680, 9728/9728, 7168/7168 | 1,005 / 8,190 / 11,324 | 262,144 | no |
| `c3df` | 0-14 / 15-30 / 31-47 + head | 4070 | 7680/7680, 8192/8192, 8704/8704 | 159 / 11,682 / 9,136 | 262,144 | **yes** |
| `c3df-32` | 0-14 / 15-31 / 32-47 + head | 4070 | 7680/7680, 8704/8704, 8192/8192 | 159 / 10,430 / 10,386 | 262,144 | **yes** |

- **Context:** every config holds 262,144 tokens, so none had to be raised. `c3df` started with the context and all
  7,680 experts, so the `c3d` fallback was not needed.
- **The LOW warning** on the 4070 in both `c3df` starts: "159 MiB of VRAM free … LOW: requests may stall; add
  `--vram-reserve-mib 909`". These are the only starts with many GPU pauses (`c3df`: 11), but `c3df-32` had the same
  warning and one pause.
- **Largest prompt in the slice:** 179,175 tokens.
- **PCI addresses:**
  - R9700 #1 (CUDA0, the first host stage): `0000:03:00.0`.
  - R9700 #2 (CUDA1, the last stage, head and `c3`'s drafter): `0000:07:00.0`.
  - 4070: `0000:04:00.0`.

## Replays (tasks 2 and 3)

For every run: 34 requests, 0 errors, 0 prompt mismatches, 65,137 tokens read. The warm-up was request 45 (114,203
prompt tokens, 24.7-30.1 s, no error); `replay_session` starts at seq 46. Thinking and tool-call figures are tok/s
from `/metrics`, with the seconds in brackets. No answering phase.

| Run | Wall s | Warm-up s | Decode tok/s | Thinking | Tool calls | Overall | Drafts accepted | Prompt tok/s | Generated |
|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| `c3` (1) | 411.6 | 24.9 | 147.20 | 119.2 (137) | 164.3 (219) | 147.0 | 85.4% | 1,884.8 | 54,696 |
| `c3-33` | 401.5 | 25.4 | 146.96 | 116.8 (128) | 164.3 (217) | 146.7 | 84.3% | 1,880.4 | 53,119 |
| `c3-34` | 381.2 | 26.0 | 146.48 | 117.8 (128) | 164.8 (196) | 146.2 | 85.1% | 1,890.4 | 50,018 |
| `c3df` | 408.6 | 30.1 | 139.86 | 112.5 (139) | 159.0 (210) | 140.5 | 81.8% | 1,779.3 | 51,250 |
| `c3df-32` | 410.6 | 28.9 | 144.37 | 113.7 (126) | 161.2 (226) | 144.2 | 81.6% | 1,782.7 | 53,198 |
| `c3` (2) | 407.5 | 24.7 | 147.02 | 120.3 (140) | 164.7 (209) | 146.9 | 85.4% | 1,844.4 | 53,870 |

**The two `c3` runs:** decode 147.20 and 147.02 (-0.1%), prompt 1,884.8 and 1,844.4 (-2.1%). Their mean is 147.11
decode and 1,864.6 prompt.

| Against the `c3` mean | Decode | Prompt |
|---|---:|---:|
| `c3-33` | -0.1% (undecided) | +0.8% (undecided) |
| `c3-34` | -0.4% (undecided) | +1.4% (undecided) |
| `c3df` | **-4.9%** | **-4.6%** |
| `c3df-32` | -1.9% (undecided) | **-4.4%** |

- **Generated tokens differ by run (50,018-54,696)** under greedy sampling with each request's recorded
  `max_tokens`, so some requests stopped earlier. The likely cause is numerical differences between the layouts;
  this was not checked further. Decode tok/s is per generated token, so it stays comparable; wall time is not.

## Per physical card, timed part (from the warm-up's end to the summary)

The 4070 has no junction or memory sensor (its core temperature is shown as junction) and no fan RPM.

| Run | Card | Busy % | W avg / peak | Junction avg / peak °C | Mem peak °C | Fan % avg / peak | RPM avg / peak | Fan settles after s | Clock while busy MHz |
|---|---|---:|---|---|---:|---|---|---:|---:|
| `c3` (1) | #1 03:00.0 | 76.2 | 170 / 308 | 76.1 / 96 | 79 | 41.7 / 43.9 | 2,027 / 2,128 | 264 | 3,018 |
| | #2 07:00.0 | 80.2 | 243 / 351 | 89.8 / 102 | 78 | 63.0 / 77.6 | 3,077 / 3,867 | 386 | 3,108 |
| | 4070 04:00.0 | 38.3 | 128 / 199 | 53.5 / 68 | - | 35.6 / 55 | - | 304 | 2,790 |
| `c3-33` | #1 | 79.8 | 199 / 330 | 85.3 / 98 | 84 | 46.2 / 54.9 | 2,286 / 2,752 | 303 | 3,105 |
| | #2 | 74.2 | 220 / 326 | 88.0 / 103 | 78 | 59.6 / 74.9 | 2,892 / 3,732 | 376 | 3,003 |
| | 4070 | 39.0 | 128 / 197 | 53.7 / 68 | - | 35.1 / 46 | - | 300 | 2,805 |
| `c3-34` | #1 | 81.0 | 209 / 320 | 86.2 / 97 | 84 | 48.0 / 53.7 | 2,387 / 2,704 | 247 | 3,153 |
| | #2 | 72.2 | 211 / 334 | 87.3 / 101 | 78 | 56.5 / 68.6 | 2,727 / 3,376 | 355 | 2,941 |
| | 4070 | 37.8 | 127 / 198 | 53.9 / 68 | - | 34.2 / 44 | - | 276 | 2,805 |
| `c3df` | #1 | 73.6 | 174 / 317 | 82.7 / 97 | 82 | 41.5 / 44.7 | 2,021 / 2,206 | 268 | 3,040 |
| | #2 | 56.9 | 144 / 298 | 77.5 / 98 | 76 | 38.2 / 51.0 | 1,773 / 2,433 | 408 | 2,379 |
| | 4070 | 52.1 | 154 / 209 | 57.4 / 70 | - | 39.2 / 46 | - | 302 | 2,790 |
| `c3df-32` | #1 | 77.4 | 190 / 329 | 84.7 / 97 | 83 | 44.1 / 48.6 | 2,172 / 2,418 | 0 | 3,106 |
| | #2 | 53.2 | 142 / 277 | 80.4 / 99 | 78 | 37.4 / 47.8 | 1,735 / 2,254 | 385 | 2,384 |
| | 4070 | 51.5 | 155 / 212 | 57.5 / 69 | - | 40.2 / 47 | - | 301 | 2,790 |
| `c3` (2) | #1 | 75.9 | 177 / 319 | 83.7 / 97 | 82 | 42.6 / 46.7 | 2,088 / 2,318 | 262 | 3,011 |
| | #2 | 79.8 | 244 / 343 | 92.6 / 105 | 80 | 69.4 / 80.0 | 3,445 / 4,017 | 348 | 3,088 |
| | 4070 | 38.7 | 128 / 194 | 54.1 / 69 | - | 35.8 / 48 | - | 302 | 2,805 |

How the columns are defined:
- **Fan settles after:** seconds from the start of the timed part until the duty stays within 5 points of its mean
  over the last two minutes. 0 means it was within that band from the start.
- **Clock while busy:** the median graphics clock over the samples at 50% busy or more.

| Run | #2 minus #1 W avg | #2 / #1 W | Loudest R9700 fan peak | Whole CPU % | CPU package W avg / peak | MemAvailable min MiB | Swap peak MiB |
|---|---:|---:|---|---:|---|---:|---:|
| `c3` (1) | +73.6 | 1.43 | #2 77.6% | 6.1 | 47.3 / 76.3 | 46,523 | 252 |
| `c3-33` | +21.3 | 1.11 | #2 74.9% | 6.2 | 47.1 / 80.4 | 46,641 | 252 |
| `c3-34` | **+2.8** | **1.01** | #2 68.6% | 6.1 | 47.0 / 72.2 | 46,494 | 252 |
| `c3df` | -30.4 | 0.83 | #2 51.0% | 6.1 | 47.0 / 76.1 | 46,276 | 317 |
| `c3df-32` | -47.7 | 0.75 | **#1 48.6%** | 6.0 | 46.8 / 73.4 | 46,365 | 392 |
| `c3` (2) | +67.1 | 1.38 | #2 80.0% | 6.2 | 47.4 / 74.6 | 46,662 | 401 |

### Values at each start

These are snapshots taken just before each `bench_set.py` call: idle cards, seconds after the previous run.

| Run | #1: edge / junction / mem °C, W, fan % (RPM) | #2: edge / junction / mem °C, W, fan % (RPM) | 4070: °C, W, fan % |
|---|---|---|---|
| `c3` (1) | 34 / 34 / 34, 11, 24.7 (1,174) | 30 / 31 / 32, 13, 24.7 (1,103) | 45, 10.8, 0 |
| `c3-33` | 67 / 68 / 74, 15, 35.7 (1,768) | 54 / 56 / 68, 19, 67.8 (3,375) | 45, 55.1, 35 |
| `c3-34` | 68 / 69 / 76, 16, 42.7 (2,119) | 55 / 57 / 68, 19, 62.0 (3,009) | 46, 54.8, 35 |
| `c3df` | 68 / 69 / 76, 18, 45.9 (2,302) | 55 / 58 / 68, 19, 57.6 (2,824) | 46, 55.0, 35 |
| `c3df-32` | 68 / 69 / 74, 17, 40.0 (1,944) | 59 / 61 / 68, 16, 27.8 (1,297) | 47, 54.7, 40 |
| `c3` (2) | 69 / 70 / 76, 17, 40.8 (2,037) | 59 / 62 / 69, 18, 29.8 (1,401) | 46, 55.7, 41 |

**Drift over the set:**
- Only the first `c3` started from cold cards. Its last run started warm and ran its loud card hotter, with the same
  tok/s (-0.1%):
  - R9700 #2 junction: 92.6 °C average against 89.8 °C in the first run.
  - #2 fan: 69.4% average against 63.0%, and 80.0% peak against 77.6%.
- Its 7.6-minute timed part is enough for the fan to settle, which takes 4-7 minutes.
- So against the warm `c3`, `c3-34`'s loud-card fan is 13 points lower on average and 11.4 points lower at peak.

## Which config

- **Most even power between the R9700s:** `c3-34`. #2 draws 211 W and #1 209 W on average, and the peak junctions
  are 101 °C and 97 °C.
  - The loud card's fan drops to 56.5% average and 68.6% peak, against 63.0-69.4% and 77.6-80.0% with `c3`.
  - Cost against the `c3` mean: decode -0.4% and prompt +1.4%, both undecided (inside 3%). One run per config.
  - `c3-33` is halfway: +21 W, 74.9% fan peak, -0.1% decode.
- **Lowest peak fan:** `c3df-32`. The loudest R9700 fan peaks at 48.6%, on #1, and #2 runs at 37.4% average.
  - It overshoots the balance: #2 draws 48 W less than #1.
  - Cost: decode -1.9% (undecided) and prompt **-4.4%**.
- **`c3df`:** -4.9% decode and -4.6% prompt, and its 4070 is LOW on VRAM with 11 GPU pauses (up to 6.6 s). It is
  the weakest option here.

## Events

- **None:** no non-finite logits, window failures or front-link errors, no engine restarts, and no `hogged` CPU
  lines.
- **No penalty fallbacks:** the replay's greedy requests carry no penalties.
- **GPU pauses** (`paused the GPU`), count and maximum:

  | `c3` (1) | `c3-33` | `c3-34` | `c3df` | `c3df-32` | `c3` (2) |
  |---|---|---|---|---|---|
  | 2, 1,949 ms | 4, 3,962 ms | 3, 3,929 ms | **11, 6,606 ms** | 1, 136 ms | 2, 956 ms |

## Files

- **Runs:** `out/handoff-0158/replay-<run>/` (results, engine and server logs, system probe, kernel excerpts).
- **Summaries:** `summary-0158.md` (all tables), `replay-summary.md` (`replay_session.py summary`), `sys.md`
  (`system_probe.py report`).
- **Start snapshots:** `start-snapshots.jsonl`.
- **Driver:** `drive.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0158-configs.py`, `0158-runner.py`, `0158-snap.py`, `0158-summary.py`.
