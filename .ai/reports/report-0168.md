# Report 0168

**Status: Completed.** All twelve replays ran in the planned order with normal after-run checks. **But one SDMA run (`sdma-ov`) stood
still for 32 seconds**, which no check caught. See the next section before deciding anything about SDMA.

**Results** (`session-0156a` late, one run per config, reference twice; within about 3% is undecided):

- **The kernel copy is the setting to take.** With SDMA off, `kcopy` gives +4.4% decode on 1+1 (104.1 tok/s against 99.8). About 3% of
  that is shorter waiting; the rest is more tokens per window, which varies between runs.
- **With it, 1+1 decodes on par with the 4070 alone:** -2.2% (`kcopy`) and -0.7% (`kcopy-ov`), both undecided; the reference is at
  -6.3%. Prompts are read 2.3 times as fast.
- **SDMA adds nothing to decode over the kernel copy** (+0.2%). It does speed up prompts: +12% on 1+1 and +24% on one R9700.
- **Overlap alone does not help** (-1.9%); on top of the kernel copy it is undecided (+1.5%). **Half the swaps:** +2.2%, undecided.
- **One R9700 at 16 GB gains little in decode** (+1.6% and +2.3%, undecided). 1+1's decode lead therefore grows from 15% to 18%.
- **At least 1 ms of swap wait per window remains whatever the copy method.** Report 0167's "slow copies" explain only part of the wait.

GPU time: 96 of 105 minutes. No engine change, no build. No GPU process is left running.

## The 32-second stall with SDMA on

- **What happened:** in `sdma-ov`, while reading the warm-up prompt, the R9700 showed 100% busy at only 87 W (real work draws 170-390 W) from
  16:02:08 for 31.8 s. The 4070 and the CPU were idle. Then the run went on by itself.
- **What it cost:** the warm-up took 87.5 s, against 55-62 s in the other 1+1 runs. It is outside the timed part, so the figures below
  are not affected by it directly.
- **What the logs say:** nothing that explains it. No kernel error and no engine error. The engine reported one driver pause of 6.3 s in that
  request; `ref-1` and `kcopy-ov` had pauses just as long without such a stall. One kernel warning came 45 s earlier:
  `amdgpu_amdkfd_restore_userptr_worker hogged CPU for >10000us 4099 times`.
- **Not memory pressure as in November:** 5.7 GB of RAM were available and swap did not move.
- **How unusual it is:** I scanned the probe files of all runs of reports 0162 to 0168. The only other stretch of this kind lasted
  3.5 s (report 0166, `g4-new` quick bench, SDMA off, beside a long driver pause).
- **When I saw it:** only in the analysis. The after-run check looks at the kernel log, the devices and leftover processes, and all were normal,
  so the remaining two runs had already followed.
- **What it means:** I cannot say that SDMA caused it: it is one event, and overlap was on too. It does look like a wait that
  nearly hung, which is how #884 begins. **The other two SDMA runs were clean, but that is no proof that SDMA is safe.**

## Did each setting act?

| Setting | Evidence |
|---|---|
| Kernel copy | The engine's line is there once in `kcopy`, `kcopy-ov` and `r1-16-kcopy`, and in no other run |
| Overlap | "the adaptive tier's copies land while the next window runs" in `overlap`, `kcopy-ov`, `sdma-ov`; off elsewhere |
| 48 swaps | 10.7 swaps per window instead of 16.5 (the limit is per round of 4 windows) |
| SDMA | `sdma.json`: `1` in all processes of `sdma`, `sdma-ov`, `r1-16-sdma`; `0` in all processes of the other nine |

All starts match report 0166's: same slots, context 262,144, MTP drafter. R9700 left unused: 16,694-16,696 MiB in 1+1 and `r1-16`.

## Task 1: is the expert RAM registered with the R9700? Yes, all that can be swapped

- **1+1:** the host registers layers 15-47, its own, as 33 ranges with 29,962 MiB. That is the full size of those layers. The 10,964 MiB of
  "holes" in the log are the 4070's layers 0-14, which the R9700 never swaps.
- **`r1-16`:** the whole arena is registered at once (40,925 MiB). No pin limit was reached in either.
- **Alignment:** every expert's size is a multiple of 16 bytes and every layer starts and ends on a 4 KiB page. So no swapped expert has
  to fall back to the ordinary copy.

## All runs

Every replay: 42 requests, 0 errors, 0 prompt mismatches, 53,937 tokens read.

| Run | Decode tok/s | Thinking | Tool calls | Prompt tok/s (median) | Tokens per window |
|---|---:|---:|---:|---:|---:|
| `ref-1` | 99.93 | 87.4 | 111.5 | 949 (687) | 2.88 |
| `kcopy` | 104.14 | 91.9 | 113.8 | 964 (714) | 2.94 |
| `overlap` | 97.83 | 87.0 | 108.1 | 949 (688) | 2.86 |
| `kcopy-ov` | **105.70** | 91.6 | 113.9 | 963 (690) | 3.01 |
| `swaps48` | 101.97 | 88.5 | 112.5 | 955 (727) | 2.91 |
| `nv` | 106.43 | 96.0 | 116.5 | 420 (294) | 2.85 |
| `r1-16` | 86.84 | 77.4 | 95.8 | 847 (599) | 2.78 |
| `r1-16-kcopy` | 88.25 | 77.9 | 96.1 | 861 (622) | 2.88 |
| `sdma` | 104.34 | 90.4 | 114.1 | **1,079** (754) | 2.92 |
| `sdma-ov` | 102.46 | 87.9 | 112.8 | 1,064 (737) | 2.86 |
| `r1-16-sdma` | 88.82 | 78.4 | 96.2 | 1,047 (680) | 2.88 |
| `ref-2` | 99.62 | 87.2 | 108.4 | 956 (679) | 2.87 |

ms per window. "Held up by swaps" is the swap wait, the join and the part of the row copy that waits for swaps.

| Run | Total | Verify | Drafting | of it row copy | Swap wait | Join | **Held up by swaps** | Swaps per window | Expert hits | Copies, GB/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ref-1` | 29.10 | 23.77 | 3.82 | 1.07 | 1.35 | 0.05 | **2.41** | 16.2 | 93.8% | 9.7 |
| `kcopy` | 28.45 | 23.82 | 2.84 | 0.07 | 1.68 | 0.01 | **1.70** | 16.6 | 93.8% | 12.8 |
| `overlap` | 29.56 | 24.29 | 3.77 | 1.04 | 1.29 | 0.10 | **2.38** | 16.3 | 93.7% | - |
| `kcopy-ov` | 28.67 | 24.63 | 2.86 | 0.07 | 1.07 | 0.00 | **1.08** | 17.3 | 93.4% | - |
| `swaps48` | 28.74 | 23.88 | 3.43 | 0.68 | 1.32 | 0.02 | **1.97** | 10.7 | 93.2% | 7.4 |
| `nv` | 27.00 | 23.91 | 2.69 | - | 0.38 | 0.00 | **0.38** | 23.1 | 80.0% | - |
| `r1-16` | 32.31 | 26.18 | 3.05 | - | 2.62 | 0.43 | **3.05** | 23.7 | 82.4% | 10.9 |
| `r1-16-kcopy` | 32.92 | 26.77 | 3.80 | - | 2.31 | 0.00 | **2.31** | 23.9 | 82.7% | 12.8 |
| `sdma` | 28.28 | 23.69 | 2.78 | 0.03 | 1.70 | 0.00 | **1.70** | 16.9 | 93.6% | 13.1 |
| `sdma-ov` | 28.11 | 24.08 | 2.78 | 0.03 | 1.13 | 0.00 | **1.13** | 16.4 | 93.7% | - |
| `r1-16-sdma` | 32.69 | 26.64 | 3.32 | - | 2.69 | 0.00 | **2.69** | 23.8 | 82.5% | 11.8 |
| `ref-2` | 29.13 | 23.51 | 3.82 | 1.05 | 1.64 | 0.07 | **2.70** | 16.8 | 93.5% | 9.2 |

The GB/s are derived as in report 0167 (time from the commit to the next window) and are a lower limit: they count every wait as copying.
They are not given with overlap or for the asynchronous mode `nv` uses.

## Comparisons

| 1+1 against the reference mean | Decode | Thinking | Tool calls | Prompt | ms per window | Held up by swaps, ms |
|---|---:|---:|---:|---:|---:|---:|
| `kcopy` | **+4.4%** | +5.3% | +3.5% | +1.2% | -2.3% | -0.86 |
| `kcopy-ov` | **+5.9%** | +4.9% | +3.5% | +1.1% | -1.5% | -1.48 |
| `sdma` | **+4.6%** | +3.5% | +3.7% | **+13.3%** | -2.9% | -0.86 |
| `sdma-ov` | +2.7% | +0.7% | +2.5% | **+11.7%** | -3.4% | -1.43 |
| `swaps48` | +2.2% | +1.4% | +2.3% | +0.2% | -1.3% | -0.59 |
| `overlap` | -1.9% | -0.4% | -1.7% | -0.4% | +1.5% | -0.18 |

- **The two references differ by 0.3%** in decode and 0.7% in prompt speed: no drift.
- **How solid is the kernel copy's gain?** The time saved (0.86 ms, 3% of a window) is a direct effect. Its 2.2% more tokens per window
  may be chance, since the draft settings are the same. Expect about 3% from it, not 4 to 6%.
- **Overlap saves waiting but lengthens verify** by about as much (`kcopy-ov` 24.6 against 23.8 ms, partly larger windows).

| SDMA against the best without it | Decode | Prompt |
|---|---:|---:|
| `sdma` vs `kcopy` | +0.2% (undecided) | **+11.9%** |
| `sdma-ov` vs `kcopy-ov` | -3.1% | **+10.5%** |

| Against the 4070 alone (`nv`) | Decode | Prompt |
|---|---:|---:|
| Reference mean | -6.3% | +127% |
| `kcopy` | -2.2% (undecided) | +130% |
| `kcopy-ov` | -0.7% (undecided) | +129% |
| `sdma` | -2.0% (undecided) | +157% |

`nv` ran once here (106.4); report 0166 had 107.6 as a mean of two, which would put `kcopy` at -3.2% and `kcopy-ov` at -1.8%.

**One R9700 at 16 GB, and 1+1's lead:**

| Pair | Decode | Prompt |
|---|---:|---:|
| `r1-16-kcopy` vs `r1-16` | +1.6% (undecided) | +1.7% (undecided) |
| `r1-16-sdma` vs `r1-16` | +2.3% (undecided) | **+23.6%** |
| 1+1 vs one R9700, both as they were | +14.9% | +12.4% |
| both with the kernel copy | **+18.0%** | **+11.9%** |
| both with SDMA | **+17.5%** | +3.0% (undecided) |

- **Why the kernel copy does not help one card:** the drafter runs on the same R9700. The swap wait falls by 0.74 ms, but drafting takes
  0.75 ms longer beside the copies.
- **SDMA would cost 1+1 its prompt lead,** because one R9700 reads more experts over its link and gains more.

## What still holds the windows up

- **The row copy is solved** by either way: 1.06 to 0.07 ms.
- **The swap wait itself is not:** 1.32-1.70 ms per window in every 1+1 run without overlap, whichever way the copies go. `swaps48` cut the
  swaps by a third and the wait hardly moved (1.32 ms). In the two references it does not follow the number of swaps (r = 0.07 and 0.14).
- **This corrects report 0167:** I had put the whole wait down to slow copies. The row copy does scale with the swaps; most of the
  remaining wait looks like a fixed cost of 4 to 5 ms per swap round.
- **A lead, from reading the code:** with overlap the wait for the copies is skipped, yet 1.1-1.3 ms remain. The GPU work left
  there is the upload of the residency table, a blocking copy followed by a wait on the default stream. If that waits for the swap copies or
  the runtime, it would explain the fixed part. I have not timed it.
- **The engine's own overlap counter fits this:** over all 2,400 to 2,800 overlapped windows of a run, the layers waited under 2 ms in total
  for their copies. So the copies had already landed when the window began, and overlap had nothing left to hide.

## Machine

| Run | MemAvailable min, MiB | Swap peak, MiB | CPU % / W | 4070: busy %, W, fan % | R9700: busy %, W, fan % | J per token | Driver pauses, timed part |
|---|---:|---:|---|---|---|---:|---|
| `ref-1` | 4,213 | 637 | 42 / 93 | 27, 81, 30 | 77, 183, 41 | 4.78 | 8, 5.1 s |
| `kcopy` | 4,358 | 650 | 42 / 93 | 26, 82, 30 | 79, 190, 43 | 4.66 | 2, 3.9 s |
| `overlap` | 4,432 | 650 | 41 / 92 | 26, 81, 30 | 77, 183, 42 | 4.92 | 11, 5.2 s |
| `kcopy-ov` | 4,137 | 650 | 42 / 93 | 28, 83, 30 | 78, 191, 43 | 4.66 | none |
| `swaps48` | 4,116 | 650 | 42 / 93 | 27, 83, 30 | 77, 188, 43 | 4.79 | none |
| `nv` | 6,605 | 649 | 40 / 102 | 93, 157, 42 | idle | 4.20 | none |
| `r1-16` | 8,476 | 649 | 43 / 104 | idle | 89, 234, 51 | 5.44 | none |
| `r1-16-kcopy` | 8,515 | 649 | 43 / 105 | idle | 89, 236, 52 | 5.33 | 2, 0.5 s |
| `sdma` | 4,193 | 649 | 43 / 93 | 26, 84, 30 | 78, 191, 43 | 4.63 | none |
| `sdma-ov` | 4,121 | 648 | 43 / 94 | 27, 83, 30 | 79, 195, 43 | 4.69 | 7, 2.9 s |
| `r1-16-sdma` | 8,374 | 648 | 44 / 106 | idle | 88, 237, 53 | 5.16 | 1, 0.2 s |
| `ref-2` | 4,273 | 648 | 42 / 92 | 27, 82, 30 | 78, 188, 42 | 4.89 | none |

The second R9700 was idle throughout.

## Events

- **None in any run, SDMA runs included:** non-finite logits, window failures, link errors, engine restarts, penalty fallbacks, memory
  watchdog stops, kernel errors.
- **SDMA runs apart:** `sdma` had no pause in the timed part and 4.4 s in the warm-up; `sdma-ov` had the stall above, 7.0 s of warm-up
  pauses, and the one kernel warning; `r1-16-sdma` had 0.4 s of pauses in all. Pauses of this size also occur with SDMA off.
- **Driver pauses in the 1+1 warm-ups:** up to 7.3 s (`overlap`, SDMA off).

## Recommendation

1. **Use `STRATA_HIP_ADAPT_KERNEL_COPY=1` in 1+1.** It is an existing vanilla switch, works with SDMA off, and gives about 3% decode. Leave
   overlap out until a repeat shows a gain.
2. **Keep SDMA off.** Its decode gain is available without it, and the stall needs an explanation first. If its 12 to 24% faster prompts are
   worth pursuing, that needs its own handoff, with a watchdog for stalls of this kind.
3. **Time the residency-table upload in a traced run.** It may hold up to about 1 ms per window.
4. **Consider the same kernel copy for the experts streamed while reading prompts.** That might bring part of SDMA's prompt gain with SDMA off;
   it is an engine change and untested.
5. **Add the stall pattern to the after-run check** (high busy at low power for several seconds); `.ai/runs/0168-stalls.py` does it.

## Limits

- One run per config on one slice; differences between the best settings (`kcopy`, `kcopy-ov`, `sdma`) are inside the noise.
- `r1-16` simulates a 16 GB card with a memory reservation.
- `STRATA_SPLIT_TIMING` was on in all 1+1 runs and off in the others; its cost was not measured.

## Files

- **Runs:** `out/handoff-0168/replay-<run>/`, each with `sdma.json`; configs in `configs/`; driver `drive.sh`, log `drive.log`.
- **Tables:** `compare.md`, `summary-0168.md`, `window-time.md`, `replay-summary.md`, `sys.md`, `stalls.txt`, `registered.txt`.
- **Scripts (committed):** new `.ai/runs/0168-compare.py` and `0168-stalls.py`.
