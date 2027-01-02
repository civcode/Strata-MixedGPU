# Report 0204 — swap-copy check

**Initial series: stopped (safety); continued after restart below.** The direct copy produced differences in 51 of 2,831 per-card checks: 30 after restore and 21 after park. The page-locked copy produced none in 1,438 checks. The direct-copy runs had 5 non-finite events in 695 restores; the one page-locked run had 0 in 358. Wrong answers were 21 of 478 checked with the direct copy and 11 of 240 with the page-locked copy. These are unequal, limited samples, not proof that the new copy eliminates the problem or that every wrong answer is caused by copying.

The `old-2` after-run check found AMD GPU page faults, so the fixed series ended after three of six runs. `old-2` completed its requests but is marked **not done** by the runner because the safety check failed. `new-2`, `new-3` and `new-4` were not started in that initial series. No GPU process was force-killed; both engines and the server exited cooperatively before the after-run check. No further GPU jobs were started until the restart and continuation below.

## Continued after restart

**The three remaining runs completed.** Across all four page-locked-copy runs there were **0 events in 1,432 restores**, 44 wrong answers out of 960 checked and no failed requests. The two checked runs found **0 differences in 2,876 per-card park/restore checks**; the other two runs did not check bytes. This is stronger evidence for the new copy, not proof that it eliminates all damage. The old-copy results and their safety stop above remain unchanged. The new boot began at 17:29, after the old run and its faults. No other model server was found on the cards before the continuation. No rebuild or old-copy run was performed.

| Run | Checks with differences | Events / restores | Wrong answers | Failed requests | Driver pauses | Restore ms / 100,000 tokens, median |
|---|---:|---:|---:|---:|---:|---:|
| new-1, checked | 0 / 1,438 | 0 / 358 | 11 / 240 | 0 | 30, 41.2 s | 290 |
| new-2, checked | 0 / 1,438 | 0 / 358 | 11 / 240 | 0 | 0, 0.0 s | 284 |
| new-3, unchecked | not checked | 0 / 358 | 11 / 240 | 0 | 0, 0.0 s | 160 |
| new-4, unchecked | not checked | 0 / 358 | 11 / 240 | 0 | 5, 1.5 s | 162 |
| **All new** | **0 / 2,876** | **0 / 1,432** | **44 / 960** | **0** | | |

The unchecked restore medians were 160 and 162 ms per 100,000 tokens, against 159 ms for report 0203's unchecked direct copy, a different session. Checked and unchecked timings are not directly comparable. The 11 wrong answers in each new run are counts, not necessarily independent failures. Full generated tables are in `out/handoff-0204/tables-continued.md`.

All three continued after-run checks were normal. The lowest sampled available RAM during the continuation was 37,941 MiB and maximum swap use was 0 MiB; no pressure stop occurred. No matching window-error, link-error or hogged-CPU lines were found in the three engine logs. The runs used the existing transient-service launcher, THP disable and memory-pressure watchdog, with `HSA_ENABLE_SDMA=0`. No GPU process was force-killed.

### Old-2 fault timeline

The kernel logged the R9700 gfxhub page faults at **17:13:19**, followed by a workqueue hogged-CPU warning at 17:13:20. The engine log shows a clean checked restore of 166,531 tokens and a completed 166,787-token prompt, then a clean park of 166,804 tokens. The next restore, of **77,719 tokens**, logged a clean comparison on AMD card 0, then `HSA_STATUS_ERROR_MEMORY_FAULT` and HIP illegal-memory-access errors before a card 1 comparison or restore completion was logged. Thus the fault occurred at that restore, but its source and whether that restore had damaged bytes are not established. The last completed restore's checks were clean; earlier damaged restores cannot be tied to this fault by the available timestamps.

The two failed requests were the two agents' `on` requests at turn 108: south received HTTP 400 at 17:13:19.99, north HTTP 503 at 17:13:20.34. Their timing and the engine failure associate them with the fault, but the saved results do not give their response bodies. The engine started again at **17:13:20** and later requests continued; it had first started at 16:57:43. The exact mapping of the interrupted restore to an agent is not established by the engine log.

## Method and limitations

Q2_0, 1+2 cards, one slot and two agents, 180 turns each plus two initial requests. `HSA_ENABLE_SDMA=0` was in the environment and every run configuration. The byte checks are per AMD card per park or restore, not distinct conversation swaps. The first two completed runs passed their after-run checks. The third showed GPU page faults; its kernel excerpt is saved in `out/handoff-0204/old-2-kernel.txt`. The full five event excerpts, 60 preceding log lines plus the event line each, are in `out/handoff-0204/old-1-event-1.txt` and `out/handoff-0204/old-2-event-1.txt` through `old-2-event-4.txt`.

The old-path restore checks detected non-finite values immediately before all five events. This supports a causal connection between restore damage and those events, but the observation alone does not establish the mechanism of every difference. Later park checks sometimes repeated a difference, so they are not independent evidence that a park created it. Agent and turn for the individual events could not be established reliably from the engine log.

## Safety and resources

The third after-run check reported AMD gfxhub page faults, including a TCP read, walker, permission and mapping faults. The engines and server had exited; no process was left running. Lowest sampled available RAM was 34,998 MiB; maximum sampled swap used was 2,814 MiB. No PSI pressure stop was triggered. There were no matching window-error, link-error or hogged-CPU lines in the engine logs. Driver pauses and failed requests are in the table; `old-2` had one HTTP 400 and one HTTP 503. All runs used the transient service, inherited THP disable and the memory-pressure watchdog.

## Build and CPU checks

Only the HIP engine was built. The first build failed because the new `swap_copy.hpp` include was not in `strata_engine`'s include path. The mixed-split CMake block now supplies that path, without changing runtime behavior; the HIP build then succeeded. The requested cache-option comparison against 0196 had **no differences**. CPU checks: 2/2 CTest tests passed; pytest 186 passed and 2 skipped; mixed-split-off comparison 16/16 matched. No files were downloaded.

## Interpretation of the tables

The runner's normal tables omit `old-2` because it lacks a completion marker. The following tables include its saved results explicitly; the safety failure above remains decisive. The reported byte totals sum per-card checks and may count the same damage again. Among the 51 differing checks, only the `old-2` restores at 87,331 and 87,449 tokens had a driver pause logged within the preceding 20 engine-log lines; none of the other 49 did.

In the initial series, the unchecked new-copy cost could not be measured because `new-3` and `new-4` had not run; the continuation above measures it. Report 0203's unchecked direct copy had a median 159 ms per 100,000 restored tokens; the checked runs below include diagnostic overhead and cannot establish the new copy's production cost.

## The runs

| Run | Copy to the card | **Events (#879)** | Requests / restores | **Swaps checked on the R9700s: with a difference** | Bytes that differ | Wrong answers | Failed requests | Driver pauses |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| old-1 | direct, as before | **1** | 362 / 355 | 1,432: **2** | 9,256 | 10 of 240 | 0 | 49, 72.5 s |
| new-1 | page-locked buffers | **0** | 362 / 358 | 1,438: **0** | 0 | 11 of 240 | 0 | 30, 41.2 s |
| old-2 | direct, as before | **4** | 362 / 340 | 1,399: **49** | 6,506,573 | 11 of 238 | 2 | 16, 5.3 s |
| **old, all** | | **5** | 724 / 695 | 2,831: **51** | 6,515,829 | 21 of 478 | 2 | |
| **new, all** | | **0** | 362 / 358 | 1,438: **0** | 0 | 11 of 240 | 0 | |


## The swaps with a difference

| Run | When | R9700 | Tokens | Bytes | Not finite | Where |
|---|---|---:|---:|---:|---:|---|
| old-1 | restored | 0 | 106,247 | 4,600 | 87 | the first in its attention layer 4, V scales, tokens 66420 to 74579; not finite: the first in its attention layer 4, V scales, tokens 66420 to 74579 |
| old-1 | restored | 0 | 144,144 | 4,656 | 82 | the first in its attention layer 4, K scales, tokens 137688 to 143799; not finite: the first in its attention layer 4, K scales, tokens 137688 to 143799 |
| old-2 | restored | 0 | 87,331 | 63 | 0 | the first in its attention layer 1, V scales, tokens 80344 to 80351 |
| old-2 | parked | 0 | 87,449 | 63 | 0 | the first in its attention layer 1, V scales, tokens 80344 to 80351 |
| old-2 | restored | 0 | 87,449 | 63 | 0 | the first in its attention layer 1, V scales, tokens 80344 to 80351 |
| old-2 | parked | 0 | 88,999 | 63 | 0 | the first in its attention layer 1, V scales, tokens 80344 to 80351 |
| old-2 | restored | 0 | 137,673 | 13,241 | 116 | the first in its attention layer 2, V scales, tokens 127340 to 133791; not finite: the first in its attention layer 2, V scales, tokens 127388 to 133631 |
| old-2 | restored | 0 | 140,219 | 420,506 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | parked | 0 | 140,344 | 420,253 | 0 | the first in its attention layer 1, V, tokens 131072 to 140211 |
| old-2 | restored | 0 | 143,727 | 427,597 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | parked | 0 | 143,851 | 427,597 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | restored | 1 | 116,464 | 606 | 0 | the first in its attention layer 3, K scales, tokens 116108 to 116207 |
| old-2 | restored | 0 | 156,442 | 16,004 | 921 | the first in its attention layer 3, K scales, tokens 153212 to 156351; not finite: the first in its attention layer 4, V scales, tokens 141440 to 156383 |
| old-2 | restored | 1 | 156,442 | 14,727 | 105 | the first in its attention layer 1, K scales, tokens 149260 to 156431; not finite: the first in its attention layer 1, K scales, tokens 149448 to 156075 |
| old-2 | restored | 0 | 145,665 | 4,022 | 0 | the first in its attention layer 1, V, tokens 139812 to 140031 |
| old-2 | parked | 0 | 147,221 | 4,022 | 0 | the first in its attention layer 1, V, tokens 139812 to 140031 |
| old-2 | restored | 0 | 147,890 | 64 | 0 | the first in its attention layer 1, V, tokens 139100 to 139103 |
| old-2 | parked | 0 | 148,013 | 64 | 0 | the first in its attention layer 1, V, tokens 139100 to 139103 |
| old-2 | restored | 0 | 148,138 | 422,695 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | parked | 0 | 148,263 | 422,695 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | restored | 0 | 148,528 | 420,701 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | parked | 0 | 148,653 | 420,701 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | restored | 0 | 148,653 | 64 | 0 | the first in its attention layer 1, V, tokens 139100 to 139103 |
| old-2 | parked | 0 | 148,778 | 64 | 0 | the first in its attention layer 1, V, tokens 139100 to 139103 |
| old-2 | restored | 0 | 148,778 | 423,251 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | parked | 0 | 149,043 | 423,251 | 0 | the first in its attention layer 1, V, tokens 131072 to 140219 |
| old-2 | restored | 0 | 149,309 | 1,843 | 1 | the first in its attention layer 1, V scales, tokens 148424 to 149295; not finite: the first in its attention layer 1, V scales, tokens 149288 to 149291 |
| old-2 | restored | 1 | 72,291 | 206,043 | 0 | the first in its attention layer 2, K, tokens 67848 to 72187 |
| old-2 | parked | 1 | 73,838 | 206,043 | 0 | the first in its attention layer 2, K, tokens 67848 to 72187 |
| old-2 | restored | 1 | 163,233 | 2,265 | 38 | the first in its attention layer 0, K scales, tokens 159472 to 163067; not finite: the first in its attention layer 0, K scales, tokens 159472 to 163067 |
| old-2 | restored | 0 | 73,957 | 31,331 | 0 | the first in its attention layer 4, V, tokens 72228 to 73951 |
| old-2 | restored | 1 | 73,957 | 62,837 | 0 | the first in its attention layer 2, V, tokens 69144 to 69495 |
| old-2 | parked | 0 | 75,505 | 31,331 | 0 | the first in its attention layer 4, V, tokens 72228 to 73951 |
| old-2 | parked | 1 | 75,505 | 62,837 | 0 | the first in its attention layer 2, V, tokens 69144 to 69495 |
| old-2 | restored | 1 | 75,505 | 111,636 | 3 | the first in its attention layer 2, V, tokens 69168 to 73959; not finite: the first in its attention layer 2, K scales, tokens 72544 to 73327 |
| old-2 | restored | 0 | 124,580 | 25,631 | 0 | the first in its attention layer 1, K, tokens 122896 to 124323 |
| old-2 | parked | 0 | 124,695 | 25,631 | 0 | the first in its attention layer 1, K, tokens 122896 to 124323 |
| old-2 | restored | 0 | 124,695 | 156,293 | 0 | the first in its attention layer 1, K, tokens 122868 to 124143 |
| old-2 | parked | 0 | 125,385 | 156,293 | 0 | the first in its attention layer 1, K, tokens 122868 to 124143 |
| old-2 | restored | 0 | 125,500 | 140,411 | 0 | the first in its attention layer 1, K, tokens 122872 to 124315 |
| old-2 | parked | 0 | 125,764 | 140,411 | 0 | the first in its attention layer 1, K, tokens 122872 to 124315 |
| old-2 | restored | 0 | 125,879 | 94,468 | 0 | the first in its attention layer 1, K, tokens 122884 to 124127 |
| old-2 | parked | 0 | 125,994 | 94,468 | 0 | the first in its attention layer 1, K, tokens 122884 to 124127 |
| old-2 | restored | 0 | 125,994 | 143,670 | 0 | the first in its attention layer 2, V, tokens 119796 to 124323 |
| old-2 | parked | 0 | 126,257 | 143,670 | 0 | the first in its attention layer 2, V, tokens 119796 to 124323 |
| old-2 | restored | 0 | 126,257 | 74,317 | 0 | the first in its attention layer 2, V, tokens 119824 to 124323 |
| old-2 | parked | 0 | 126,372 | 74,317 | 0 | the first in its attention layer 2, V, tokens 119824 to 124323 |
| old-2 | restored | 0 | 126,372 | 45,418 | 0 | the first in its attention layer 1, K, tokens 122872 to 124323 |
| old-2 | parked | 0 | 126,635 | 45,418 | 0 | the first in its attention layer 1, K, tokens 122872 to 124323 |
| old-2 | restored | 0 | 126,635 | 73,807 | 0 | the first in its attention layer 2, V, tokens 119832 to 124323 |
| old-2 | parked | 0 | 126,751 | 73,807 | 0 | the first in its attention layer 2, V, tokens 119832 to 124323 |

## The events

- old-1: in a prompt window at position 107,513; the last restore before it: checkpoint, 98,304
  - K/V in VRAM, local stage 0, QSA layer 4, 107513 tokens: 87 values not finite, the first kind in V scales, tokens 66420 to 74579
  - K/V in VRAM, local stage 1, QSA layer 0, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
  - K/V in VRAM, local stage 1, QSA layer 1, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
  - K/V in VRAM, local stage 1, QSA layer 2, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
  - K/V in VRAM, local stage 1, QSA layer 3, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
- old-2: in a prompt window at position 140,383; the last restore before it: checkpoint, 131,072
- old-2: in a prompt window at position 150,844; the last restore before it: live, 149,309
- old-2: in a prompt window at position 163,910; the last restore before it: live, 163,233
- old-2: in a prompt window at position 76,150; the last restore before it: live, 75,505
  - K/V in VRAM, local stage 0, QSA layer 2, 140383 tokens: 78 values not finite, the first kind in V scales, tokens 127388 to 131071
  - K/V in VRAM, local stage 0, QSA layer 3, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
  - K/V in VRAM, local stage 0, QSA layer 4, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
  - K/V in VRAM, local stage 1, QSA layer 0, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
  - K/V in VRAM, local stage 1, QSA layer 1, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
  - K/V in VRAM, local stage 1, QSA layer 2, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
  - K/V in VRAM, local stage 1, QSA layer 3, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
  - K/V in VRAM, local stage 0, QSA layer 1, 150844 tokens: 1 values not finite, the first kind in V scales, tokens 149288 to 149291
  - K/V in VRAM, local stage 0, QSA layer 2, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 0, QSA layer 3, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 0, QSA layer 4, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 1, QSA layer 0, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 1, QSA layer 1, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 1, QSA layer 2, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 1, QSA layer 3, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
  - K/V in VRAM, local stage 1, QSA layer 0, 163910 tokens: 38 values not finite, the first kind in K scales, tokens 159472 to 163067
  - K/V in VRAM, local stage 1, QSA layer 1, 163910 tokens: 32624 values not finite, the first kind in K scales, tokens 163232 to 163911
  - K/V in VRAM, local stage 1, QSA layer 2, 163910 tokens: 32624 values not finite, the first kind in K scales, tokens 163232 to 163911
  - K/V in VRAM, local stage 1, QSA layer 3, 163910 tokens: 32624 values not finite, the first kind in K scales, tokens 163232 to 163911
  - K/V in VRAM, local stage 1, QSA layer 2, 76150 tokens: 3 values not finite, the first kind in K scales, tokens 72544 to 73327
  - K/V in VRAM, local stage 1, QSA layer 3, 76150 tokens: 27248 values not finite, the first kind in K scales, tokens 75584 to 76151

## What the change costs

| Run | Restore, ms per 100,000 tokens, median | on: seconds with waiting, median | agent: seconds with waiting, median | back: seconds with waiting, median |
|---|---:|---:|---:|---:|
| old-1 | 279 (with the check) | 2.2 | 10.1 | 5.2 |
| new-1 | 290 (with the check) | 2.3 | 9.8 | 5.3 |
| old-2 | 280 (with the check) | 2.9 | 8.7 | 2.6 |

## Per-event K/V details

### old-1, event 1, position 107,513

The last restore check differed on at least one AMD card. Nonzero K/V-in-VRAM lines:

- K/V in VRAM, local stage 0, QSA layer 4, 107513 tokens: 87 values not finite, the first kind in V scales, tokens 66420 to 74579
- K/V in VRAM, local stage 1, QSA layer 0, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
- K/V in VRAM, local stage 1, QSA layer 1, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
- K/V in VRAM, local stage 1, QSA layer 2, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515
- K/V in VRAM, local stage 1, QSA layer 3, 107513 tokens: 442176 values not finite, the first kind in K scales, tokens 98304 to 107515

### old-2, event 1, position 140,383

The last restore check differed on at least one AMD card. Nonzero K/V-in-VRAM lines:

- K/V in VRAM, local stage 0, QSA layer 2, 140383 tokens: 78 values not finite, the first kind in V scales, tokens 127388 to 131071
- K/V in VRAM, local stage 0, QSA layer 3, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
- K/V in VRAM, local stage 0, QSA layer 4, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
- K/V in VRAM, local stage 1, QSA layer 0, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
- K/V in VRAM, local stage 1, QSA layer 1, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
- K/V in VRAM, local stage 1, QSA layer 2, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383
- K/V in VRAM, local stage 1, QSA layer 3, 140383 tokens: 446976 values not finite, the first kind in K scales, tokens 131072 to 140383

### old-2, event 2, position 150,844

The last restore check differed on at least one AMD card. Nonzero K/V-in-VRAM lines:

- K/V in VRAM, local stage 0, QSA layer 1, 150844 tokens: 1 values not finite, the first kind in V scales, tokens 149288 to 149291
- K/V in VRAM, local stage 0, QSA layer 2, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
- K/V in VRAM, local stage 0, QSA layer 3, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
- K/V in VRAM, local stage 0, QSA layer 4, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
- K/V in VRAM, local stage 1, QSA layer 0, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
- K/V in VRAM, local stage 1, QSA layer 1, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
- K/V in VRAM, local stage 1, QSA layer 2, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843
- K/V in VRAM, local stage 1, QSA layer 3, 150844 tokens: 73840 values not finite, the first kind in K scales, tokens 149308 to 150843

### old-2, event 3, position 163,910

The last restore check differed on at least one AMD card. Nonzero K/V-in-VRAM lines:

- K/V in VRAM, local stage 1, QSA layer 0, 163910 tokens: 38 values not finite, the first kind in K scales, tokens 159472 to 163067
- K/V in VRAM, local stage 1, QSA layer 1, 163910 tokens: 32624 values not finite, the first kind in K scales, tokens 163232 to 163911
- K/V in VRAM, local stage 1, QSA layer 2, 163910 tokens: 32624 values not finite, the first kind in K scales, tokens 163232 to 163911
- K/V in VRAM, local stage 1, QSA layer 3, 163910 tokens: 32624 values not finite, the first kind in K scales, tokens 163232 to 163911

### old-2, event 4, position 76,150

The last restore check differed on at least one AMD card. Nonzero K/V-in-VRAM lines:

- K/V in VRAM, local stage 1, QSA layer 2, 76150 tokens: 3 values not finite, the first kind in K scales, tokens 72544 to 73327
- K/V in VRAM, local stage 1, QSA layer 3, 76150 tokens: 27248 values not finite, the first kind in K scales, tokens 75584 to 76151
