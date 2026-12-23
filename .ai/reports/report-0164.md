# Report 0164

**Status: Completed.** All thirteen replays and both traces ran back to back in the planned order.

**Results** (`session-0156a` late, one run per config; within about 3% is undecided):
- **No tested setting closes the 1+1 decode gap.** `g4` as it is remains the best 1+1 setup: 99.5 tok/s (mean of two
  runs) against 108.8 for the 4070 alone (-8.6%), with 2.3 times its prompt speed.
- **Report 0163's draft settings are worse on 1+1 and on single cards.** `g4-m2` -4.4%, `nv-m2` -13.4%. One R9700 alone
  is best at the longest setting tested: `r1-m4` +12.0% decode against `r1`.
- **`r1` was understated in report 0162.** At its best setting (100.9 tok/s) one R9700 with 32 GB decodes on par with `g4`
  (-1.4% for `g4`, undecided) and reads prompts faster (`g4` -25%).
- **Drafting for B does delay the 4070's windows, but only slightly:** +0.6 ms (11%) on a two-token window. That is
  about 1% of decode time. Running guessed windows is worth far more: without them decode falls 8.7%.
- **The gap to the 4070 is in accepted tokens, not in window time.** `g4` and `nv` both take about 27 ms per window, but
  `g4` gets 2.68 tokens from each and `nv` 2.92.
- **The drafter on the R9700 (`c3r-m2`) is slower overall** (-4.8% against `g4-m2`), though faster while thinking.

## Two corrections to the handoff's reading of the settings

1. **`--mtp-max-t M` counts the window's tokens, not its drafts.** The first token of a window is already known, so
   `--mtp-max-t 2` allows **one** MTP draft per window and `4` allows three. The start log says "MTP windows up to 2
   tokens". Report 0163's "at most 2 MTP drafts" should read the same way. Windows from prompt lookup may be longer
   (up to 6 tokens on `nv` and 1+1, 5 on `r1`).
2. **Theta 1.1 turns the guessed window off altogether.** Theta gates the launch of B as well as the drafting for it.
   `g4-m2-noB` launched no guessed window, so it is 1+1 without overlap. The effect of drafting alone therefore comes from
   comparing windows in the traces, not from the decode difference.

## How the runs went

- `HSA_ENABLE_SDMA=0` in every config and environment; `"drafting": "mtp"` in all 15 starts.
- Engines: report 0155's builds (`aea8877ab`). No engine change, no build.
- GPU time: 113.5 of the 135 minutes.
- All after-run checks were normal, the kernel excerpts are empty, and no GPU process is left running.
- Every replay: 42 requests (traces 15), 0 errors, 0 prompt mismatches, 53,937 tokens read (traces 16,076), after a
  warm-up of 175,708.

## Starts (task 1)

**The references' own settings:**

| | `--spec` | `--mtp-max-t` | `--lookup-max-t` | `--spec-min-p` | Theta | Front priority |
|---|---:|---:|---:|---:|---|---|
| `g4` | 4 | 4 | 6 | 0.5 | 0.4 | on (window stream -2, drafter at the default) |
| `c3r` | 4 | 4 | 6 | 0.5 | 0.2 (default), no gate | off |
| `nv` | 4 | 4 | 6 | 0.5 | - | - |
| `r1` | 5 | 2 | not set | 0.5 | - | - |

- No variant equals its reference. For `g4-m2` the only effective change is `--mtp-max-t`: `--spec-min-p` was already 0.5,
  and `--lookup-max-t 6` raises `--spec` to 6 in both.
- `g4-m2-noprio`: both streams at the default priority; the start log has no priority line.
- `c3r-m2` keeps `c3r`'s missing gate and default theta, so it differs from `g4-m2` in more than the drafter's place.

| Config | Drafter | 4070 slots | R9700 slots | VRAM free, MiB (4070 / R9700) |
|---|---|---|---|---|
| `g4` and all `g4-m2*` | 4070 | 7,658 of 7,680 | 6,427 of 16,896 | 557 / 16,782 |
| `c3r-m2` | R9700 | 7,680 of 7,680 | 5,856 of 16,896 | 1,557 / 16,778 |
| `nv`, `nv-m2`, `nv-m3` | 4070 | 5,499 of 24,576 | - | 295 / - |
| `r1`, `r1-m3`, `r1-m4` | R9700 | - | 13,068 of 24,576 | - / 644 |

- `c3r-m2` is limited to 16 GB as `g4` is: its R9700 peaked at 16,066 MiB, `g4`'s at 16,061. The drafter there costs the
  R9700 571 expert slots.
- Low-VRAM warnings: `nv` and `nv-m3` 171 MiB, `nv-m2` 191 MiB; none elsewhere.

**Memory per process after load**, MiB, from `/proc/<pid>/smaps_rollup`. Configs with the same setup agree within about
250 MiB in every field, so one row stands for each group; `Swap` is 0 in all.

| Config | Process | Rss | Pss | Pss_Anon | Pss_File | Pss_Shmem | Shared_Clean | Shared_Dirty | Private_Clean | Private_Dirty | Locked |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `g4` (2) | CUDA front | 45,360 | 29,733 | 1,499 | 245 | 27,988 | 6 | 31,243 | 232 | 13,877 | 0 |
| | HIP host | 35,921 | 20,213 | 1,277 | 144 | 18,792 | 168 | 31,243 | 208 | 4,301 | 0 |
| | vision (CPU) | 1,070 | 991 | 911 | 80 | 0 | 153 | 0 | 5 | 911 | 0 |
| `c3r-m2` | CUDA front | 45,081 | 29,453 | 1,483 | 245 | 27,724 | 6 | 31,243 | 233 | 13,596 | 0 |
| | HIP host | 36,192 | 20,484 | 1,276 | 144 | 19,064 | 168 | 31,243 | 208 | 4,571 | 0 |
| | vision (CPU) | 1,071 | 992 | 911 | 80 | 0 | 153 | 0 | 5 | 911 | 0 |
| `nv` | engine | 47,731 | 47,697 | 43,419 | 215 | 4,062 | 63 | 0 | 175 | 47,492 | 0 |
| | vision (CPU) | 1,056 | 1,023 | 992 | 31 | 0 | 62 | 0 | 2 | 992 | 0 |
| `r1` | engine | 44,378 | 44,273 | 43,040 | 125 | 1,107 | 198 | 0 | 178 | 44,000 | 0 |
| | vision (GPU) | 907 | 802 | 586 | 101 | 114 | 198 | 0 | 66 | 642 | 0 |

| | `g4` (all 1+1) | `nv` | `r1` |
|---|---:|---:|---:|
| Pss, all processes, MiB | 50,937 | 48,720 | 45,075 |
| MemAvailable after load, MiB | 6,938-7,189 | 8,519-8,604 | 13,023-13,077 |

- **The experts are in RAM once.** Both `g4` processes map one shared arena of 40,925 MiB. It holds all 24,576 experts,
  including those that are also in VRAM.
- **Who uses which part:** the front pins layers 0-14 (10,962 MiB), the host layers 15-47 (29,962 MiB). The front read
  the whole file, so all of the arena counts in its Rss; the host has only its own part resident. That is why the front looks
  larger.
- **The front's 10,962 MiB is almost all a second copy of its VRAM:** the 4070 holds 7,658 of those 7,680 experts. Whether
  that RAM could be given back was not tested.
- **`Locked` is 0 everywhere.** `mlock` failed in the 1+1 starts (the log suggests raising `ulimit -l`), and memory pinned
  through the GPU drivers does not show there.

## Replays (task 2)

Tok/s; phase seconds in brackets.

| Run | Decode | Thinking | Tool calls | Prompt | Wall s | Generated | J per token | MemAvailable min, MiB |
|---|---:|---|---|---:|---:|---:|---:|---:|
| `g4` (1) | 98.65 | 83.7 (164) | 115.1 (129) | 966 | 397.8 | 30,855 | 5.40 | 4,810 |
| `g4-m2` | 95.08 | 82.2 (136) | 105.4 (136) | 962 | 377.8 | 27,831 | 5.81 | 4,764 |
| `g4-m2-t02` | 95.05 | 82.9 (137) | 104.4 (147) | 958 | 389.3 | 28,863 | 5.82 | 4,737 |
| `g4-m2-noB` | 86.82 | 76.9 (145) | 92.4 (193) | 965 | 441.7 | 30,977 | 5.45 | 4,685 |
| `g4-m2-noprio` | 93.78 | 80.7 (127) | 102.7 (153) | 959 | 387.2 | 28,323 | 5.84 | 4,728 |
| `c3r-m2` | 90.47 | 90.8 (164) | 89.1 (129) | 944 | 398.7 | 28,267 | 6.08 | 4,651 |
| `g4` (2) | 100.30 | 82.1 (151) | 117.2 (143) | 962 | 399.9 | 31,553 | 5.35 | 4,742 |
| `nv` | 108.80 | 98.5 (115) | 117.7 (136) | 422 | 428.2 | 29,509 | 4.11 | 7,290 |
| `nv-m2` | 94.20 | 86.9 (122) | 99.1 (148) | 423 | 446.5 | 27,299 | 4.56 | 7,300 |
| `nv-m3` | 103.03 | 93.4 (110) | 110.8 (146) | 421 | 432.9 | 28,391 | 4.28 | 7,264 |
| `r1` | 90.09 | 78.2 (116) | 96.1 (188) | 1,267 | 394.2 | 29,068 | 4.81 | 11,849 |
| `r1-m3` | 96.32 | 85.5 (125) | 103.8 (157) | 1,268 | 374.0 | 29,124 | 4.62 | 11,965 |
| `r1-m4` | 100.92 | 88.6 (118) | 110.0 (145) | 1,292 | 354.6 | 28,657 | 4.39 | 12,022 |

**Drafts.** Acceptance counts verified windows only. Drafts for a B that was thrown away are never in it.

| Run | Accepted, all | MTP drafts | Lookup drafts | Window size, tokens | Tokens per window | ms per window |
|---|---:|---|---|---:|---:|---:|
| `g4` (1) | 69.9% | 23,451: 70.6% | 3,965: 66.0% | 3.39 | 2.67 | 27.30 |
| `g4-m2` | 77.1% | 12,835: 81.4% | 4,368: 64.4% | 2.20 | 1.93 | 20.46 |
| `g4-m2-t02` | 78.1% | 13,400: 81.8% | 3,781: 65.1% | 2.14 | 1.89 | 20.09 |
| `g4-m2-noB` | 70.9% | 9,157: 84.8% | 14,205: 61.9% | 2.65 | 2.17 | 25.21 |
| `g4-m2-noprio` | 77.5% | 13,237: 81.7% | 3,711: 62.3% | 2.13 | 1.88 | 20.21 |
| `c3r-m2` | 82.3% | 10,869: 83.5% | 6,605: 80.2% | 2.28 | 2.06 | 22.97 |
| `g4` (2) | 70.4% | 24,322: 71.3% | 3,629: 64.1% | 3.40 | 2.69 | 27.04 |
| `nv` | 81.6% | 23,324: 81.8% | 248: 57.3% | 3.35 | 2.92 | 27.05 |
| `nv-m2` | 81.3% | 9,062: 88.5% | 8,212: 73.3% | 2.32 | 2.08 | 22.22 |
| `nv-m3` | 86.2% | 18,808: 86.7% | 379: 62.0% | 2.65 | 2.42 | 23.72 |
| `r1` | 78.0% | 8,273: 87.4% | 11,977: 71.5% | 2.56 | 2.21 | 24.82 |
| `r1-m3` | 80.0% | 14,529: 82.6% | 7,556: 74.9% | 2.97 | 2.58 | 27.01 |
| `r1-m4` | 80.0% | 21,932: 80.4% | 1,387: 74.9% | 3.38 | 2.90 | 28.99 |

Mean accepted drafts per window is "Tokens per window" minus one.

**Gate and guessed windows** (timed part):

| Run | Windows | B launched | B held (on the path) | B thrown away | B below theta | Fresh chains: drafted on for B / stopped at A's drafts |
|---|---:|---:|---:|---:|---:|---|
| `g4` (1) | 11,456 | 6,487 | 3,654 | 2,833 (44%) | 4,541 | 6,424 / 1,323 |
| `g4-m2` | 14,303 | 10,892 | 8,067 | 2,825 (26%) | 3,349 | 5,252 / 927 |
| `g4-m2-t02` | 15,118 | 13,387 | 9,130 | 4,257 (32%) | 1,670 | 5,108 / 820 |
| `g4-m2-noB` | 14,155 | 0 | 0 | 0 | 4,929 | 0 / 14,098 |
| `g4-m2-noprio` | 14,941 | 11,605 | 8,597 | 3,008 (26%) | 3,278 | 5,490 / 798 |
| `c3r-m2` | 13,602 | 11,115 | 7,620 | 3,495 (31%) | 1,267 | no gate |
| `g4` (2) | 11,633 | 6,760 | 3,995 | 2,765 (41%) | 4,481 | 6,370 / 1,212 |

The counters give thrown-away windows, not their drafts. The `g4-m2` trace has both: 1,317 drafts in 720 windows. Counting
those, 57.3% of all launched drafts were accepted instead of 74.4%.

**Cards**, timed part: busy %, average W, average fan %.

| Run | 4070 | R9700 `03:00.0` |
|---|---|---|
| `g4` (1) / (2) | 38.9, 117, 31.7 / 40.0, 117, 31.8 | 80.6, 190, 41.4 / 80.3, 192, 43.0 |
| `g4-m2` | 39.7, 110, 30.7 | 82.5, 207, 45.9 |
| `g4-m2-t02` | 42.2, 113, 31.2 | 81.6, 207, 46.2 |
| `g4-m2-noB` | 26.7, 75, 30.0 | 83.5, 196, 43.1 |
| `g4-m2-noprio` | 39.2, 110, 30.8 | 81.9, 207, 46.4 |
| `c3r-m2` | 26.0, 79, 30.0 | 86.3, 245, 53.4 |
| `nv` / `nv-m2` / `nv-m3` | 93.4, 158, 41.3 / 92.6, 155, 40.6 / 92.6, 157, 41.2 | idle |
| `r1` / `r1-m3` / `r1-m4` | idle | 86.0, 240, 53.4 / 87.0, 246, 54.2 / 85.5, 240, 52.2 |

The second R9700 was idle throughout (13 W).

## Comparisons

| Pair | Decode | Prompt | Thinking | Tool calls |
|---|---:|---:|---:|---:|
| `g4` (2) vs `g4` (1) | +1.7% | -0.5% | -2.0% | +1.8% |
| `g4-m2` vs `g4` mean | -4.4% | -0.2% | -0.9% | -9.3% |
| `g4-m2-t02` vs `g4` mean | -4.4% | -0.6% | 0.0% | -10.1% |
| `g4-m2-noB` vs `g4` mean | -12.7% | +0.1% | -7.2% | -20.4% |
| `g4-m2-noprio` vs `g4` mean | -5.7% | -0.5% | -2.7% | -11.5% |
| `c3r-m2` vs `g4` mean | -9.1% | -2.0% | +9.5% | -23.3% |
| `c3r-m2` vs `g4-m2` | -4.8% | -1.9% | +10.5% | -15.5% |
| `g4-m2-t02` vs `g4-m2` | 0.0% (undecided) | -0.5% | +0.9% | -1.0% |
| `g4-m2-noB` vs `g4-m2` | -8.7% | +0.2% | -6.4% | -12.3% |
| `g4-m2-noprio` vs `g4-m2` | -1.4% (undecided) | -0.3% | -1.8% | -2.5% |
| `nv-m2` vs `nv` | -13.4% | +0.2% | -11.7% | -15.8% |
| `nv-m3` vs `nv` | -5.3% | -0.3% | -5.1% | -5.9% |
| `r1-m3` vs `r1` | +6.9% | +0.1% | +9.4% | +8.0% |
| `r1-m4` vs `r1` | +12.0% | +2.0% | +13.4% | +14.5% |

**Every setup at its best tested setting** (`g4`, `nv` and `r1-m4`, all with `--mtp-max-t 4`):

| Pair | Decode | Prompt | Thinking | Tool calls |
|---|---:|---:|---:|---:|
| `g4` mean vs `nv` | **-8.6%** | +128.6% | -15.8% | -1.3% |
| `g4` mean vs `r1-m4` | -1.4% (undecided) | -25.4% | -6.5% | +5.5% |
| `r1-m4` vs `nv` | -7.2% | +206.5% | -10.0% | -6.5% |

- **The gap is mostly in thinking.** Tool calls are on par.
- **Decode still rises from 3 to 4 on both single cards** (`nv` +5.6%, `r1` +4.8%). 4 is the longest tested, so their
  best may be higher and the gap larger.
- **`c3r-m2`'s thinking speed** (90.8 tok/s, the best of all 1+1 runs) is one run. `c3r` with `--mtp-max-t 4` has not been
  run on this recording.

## Where the 1+1 gap comes from

`g4` and `nv` have the same draft settings, the same window size (3.4 tokens) and the same time per window (27 ms).
The difference is MTP acceptance: 71% against 82%, so 8% fewer tokens per window.

| `g4` (mean of both runs) | Share of windows | ms per window | Tokens per window | tok/s |
|---|---:|---:|---:|---:|
| Guess held | 33% | 22.2 | 3.00 | 135 |
| Fresh | 67% | 29.6 | 2.53 | 85 |

- Overlap pays only when a guess holds, and that is one window in three. The rest are slower than the 4070 alone (27.0 ms)
  and yield fewer tokens.
- With one MTP draft (`g4-m2`) more guesses hold (56% of windows) and windows are shorter (20.5 ms), but each yields only
  1.93 tokens, which costs more than it saves.
- **Part of the lower acceptance is not explained.** With one MTP draft it is 88.5% on `nv-m2`, 84.8% on `g4-m2-noB`
  (no guessed windows) and 81.4% on `g4-m2`. So about half of the difference remains without any guessed window. The
  lookup takes different windows in each run, which may account for some of it. Comparing the drafter's outputs on the
  same tokens, 4070 alone against 1+1, would settle whether the front-stage drafter drafts worse.

## Traces (task 3)

One start each with `STRATA_PIPELINE_TRACE` and `STRATA_SPLIT_TIMING=1` (needed for the 4070's window times), first 15
requests, warm-up reply included. ms, median / p90.

| | `g4-m2` | `g4-m2-noB` |
|---|---:|---:|
| 4070 window, all | 5.21 / 8.21 (4,131) | 5.32 / 8.22 (3,289) |
| Confirmed window, 1 token | 4.52 / 6.55 (312) | 4.29 / 6.18 (469) |
| Confirmed window, 2 tokens | 5.70 / 7.10 (946) | 5.14 / 6.27 (1,870) |
| Confirmed window, 4 tokens (lookup) | 6.35 / 6.92 (28) | 6.55 / 7.11 (611) |
| Confirmed window, 6 tokens (lookup) | 8.01 / 8.57 (240) | 8.24 / 8.77 (339) |
| Guessed window, 2 tokens | 4.93 / 6.23 (2,057) | - |
| R9700, launch to launch | 18.46 / 31.55 | 21.28 / 34.02 |
| Verdict to next R9700 launch | 0.69 / 2.18 | 1.18 / 4.04 |
| Share of decode time: window on the 4070 | 36.1% | 24.5% |
| Share: drafting for A / for B | 2.2% / 11.7% | 3.6% / 0% |
| 4070 at work on any of these | 45.6% | 28.1% |

- **Yes, drafting for B lengthens the 4070's windows.** It runs beside 98% of the confirmed two-token windows, overlapping
  them by 2.6 ms, and they take 0.56 ms longer (+11%). One-token windows take 0.23 ms longer (+5%).
- **The control supports this:** lookup windows (4 and 6 tokens) have no drafting beside them, and are no longer in `g4-m2`
  than in `g4-m2-noB`.
- **The cost is about 1% of decode time:** the added ms over all affected windows is 0.6 s of 70 s. The window stream's
  higher priority was on, so this is what remains with it. Without it decode was -1.4%, undecided.
- **While drafting for B, a window runs on the 4070 37% of the time.** The other 63% of the drafting runs alone.
- **An R9700 "launch" is when the host queues the window.** The window then waits on the card for the 4070's rows, so
  verdict-to-launch does not include that wait.

## Recommendation

- **Keep `g4`'s settings** (`--mtp-max-t 4`, theta 0.4, front priority). Moving the drafting for B or changing priorities can
  win about 1%.
- **Look at acceptance next:** first why the drafter accepts less in 1+1 at the same settings, then how often guesses hold.
- **Use `--mtp-max-t 4` for one R9700** in published comparisons, and test 5 and 6 on `nv` and `r1`. The 1+2 leads over
  `r1` in report 0162 were measured against its weaker setting.

## Events

- **None:** no non-finite logits, window failures, link errors, engine restarts, penalty fallbacks, `hogged` lines or
  memory watchdog stops.
- **Driver pauses in the timed part:** `g4` (2) one, 1.4 s; `r1` one, 0.6 s; `tr-g4-m2` one, 0.1 s; `tr-g4-m2-noB` two,
  0.9 s. In the warm-ups at most 5.3 s.
- **K/V streaming "OVERFLOW" lines** in every 1+1 run (4,096 resident cells), as before. Swap peaked at 676 MiB.

## Limits

- **One run per config on one slice.** `nv` ran once here; it agrees with report 0162 (108.3, 107.9). `g4` was 101.6 there.
- **Phase speeds depend on the text,** which differs between runs. Treat phase differences as weaker evidence than
  the overall decode.

## Files

- **Runs:** `out/handoff-0164/replay-<run>/` (`g4-1`, `g4-2` for the two `g4` runs, `tr-*` for the traces), each with
  `memory.json`; configs in `configs/`, traces in `traces/`.
- **Summaries:** `summary-0164.md` (all tables, start temperatures), `figures.json`, `trace-analysis.txt`, `classes.txt`,
  `replay-summary.md` (`replay_session.py summary`), `sys.md` (`system_probe.py report`).
- **Scripts (committed):** `.ai/runs/0164-configs.py`, `0164-runner.py`, `0164-summary.py`, `0164-trace.py`,
  `0164-classes.py`. Driver: `out/handoff-0164/drive.sh`, log `drive.log`.
- I removed one scratch folder of my own, `out/handoff-0164/src/` (two source files extracted from Git at `aea8877ab`).
