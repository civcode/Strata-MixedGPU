# Report 0170

**Status: Completed.** Both traces and all four replays ran in the planned order. All after-run checks were normal, with no stall. GPU time: 26 of 50 minutes.
`HSA_ENABLE_SDMA=0` in every engine process; the two paged-memory settings only in `gtt`. No build, no engine change.

- **Long prompts on 1+2 are held up by the checkpoint rule, not by a slow card.** After every checkpoint (each 16,384 tokens, so every second
  chunk) the 4070 may not read ahead. It then idles, and the first R9700 waits a whole chunk for it: 7.6 of 23.2 s at 128K.
- **Removing that rule's wait could give about +16% at 32K, +28% at 64K and +35% at 128K** (a calculation; the model matches the measured
  times within 1 to 4%). Moving layers off the 4070 gives only about 5%.
- **The serial loop is not an alternative on 1+2:** 18% slower decode, for 32% less card power.
- **`gtt` acted but did not reduce the pauses:** 8 pauses with 6.2 s in the timed part, against 11 with 4.7 s and 7 with 6.6 s.
- **The pauses come from the kernel's background compaction:** 87 to 95% of the paused time falls in seconds in which it ran, with 46 GB of RAM available.

## Prompt reading, stage by stage

One traced run per setup; compare the two only roughly. 1+2: 4070 layers 0-13, first R9700 14-31, second R9700 32-47. 2x R9700: 24 and 24. Chunks of 8,192 tokens.

**How work and waiting were told apart:** the timer charges a gap to the phase before it. On the 4070 "host grouping" is the GPU waiting for the
CPU, which sorts the tokens by expert in every layer; the R9700s do not have this phase. On the R9700s "embed+steps" should only be the
upload of the rows (24 ms per chunk); what is above that is waiting for the stage before.

| Length | Stage | Chunks | Time per chunk, ms | GPU work, ms | Waiting inside, ms | Work / prompt time | ms per layer and 1,000 tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| **4K** | 4070 | 1 | 471 | 422 | 49 | 30% | 7.44 |
| | R9700, first / second | 1 | 413 / 377 | 413 / 377 | 0 / 0 | 30 / 27% | 5.66 / 5.81 |
| | 2x: first / second | 1 | 610 / 582 | 610 / 582 | 0 / 0 | 35 / 33% | 6.27 / 5.98 |
| **16K** | 4070 | 2 | 892 | 1,570 | 182 | 45% | 6.97 |
| | R9700, first / second | 2 | 830 / 755 | 1,631 / 1,484 | 66 / 0 | 47 / 42% | 5.63 / 5.76 |
| | 2x: first / second | 2 | 1,251 / 1,254 | 2,457 / 2,463 | 0 / 0 | 51 / 51% | 6.36 / 6.38 |
| **32K** | 4070 | 4 | 890 | 3,122 | 364 | 50% | 6.95 |
| | R9700, first / second | 4 | 859 / 776 | 3,366 / 3,041 | 991 / 0 | 54 / 49% | 5.83 / 5.92 |
| | 2x: first / second | 4 | 1,188 / 1,178 | 4,654 / 4,613 | 0 / 0 | 66 / 65% | 6.04 / 5.99 |
| **64K** | 4070 | 8 | 902 | 6,332 | 727 | 55% | 7.06 |
| | R9700, first / second | 8 | 856 / 773 | 6,695 / 6,050 | 3,003 / 0 | 58 / 52% | 5.80 / 5.90 |
| | 2x: first / second | 8 | 1,173 / 1,163 | 9,174 / 9,100 | 0 / 0 | 79 / 78% | 5.97 / 5.92 |
| **128K** | 4070 | 16 | 926 | 13,018 | 1,453 | 56% | 7.26 |
| | R9700, first / second | 16 | 890 / 801 | 13,902 / 12,512 | 7,291 / 0 | 60 / 54% | 6.03 / 6.11 |
| | 2x: first / second | 16 | 1,215 / 1,196 | 18,981 / 18,693 | 0 / 0 | 88 / 87% | 6.18 / 6.08 |

| Whole prompt | 4K | 16K | 32K | 64K | 128K |
|---|---:|---:|---:|---:|---:|
| 1+2, tok/s | 2,912 | 4,597 | 5,130 | 5,550 | 5,519 |
| 2x R9700, tok/s | 2,321 | 3,343 | 4,527 | 5,512 | 5,924 |
| Driver pauses in the request, 1+2 / 2x, ms | 0 / 0 | 0 / 840 | 0 / 521 | 0 / 0 | 388 / 0 |
| 1+2: time read, ms | 1,394 | 3,502 | 6,255 | 11,545 | 23,195 |
| **First R9700 waits for the 4070's rows, ms** (calls) | 484 (1) | 966 (2) | 1,866 (4) | 3,715 (8) | **7,567 (16)** |
| Second R9700 not computing, ms | 1,017 | 2,018 | 3,214 | 5,495 | 10,683 |
| **4070 without a chunk, ms** | 910 | 1,726 | 2,723 | 4,392 | **8,523** |
| Drafter: rows copied, ms | 12 | 46 | 93 | 185 | 370 |
| Drafter: the calls, waiting included, ms | 33 | 130 | 1,076 | 3,034 | 7,212 |

- **In this trace 1+2 is behind two R9700s only at 128K** (-7%). The 16K and 32K figures of the 2x side contain driver pauses.
- **The drafter's own work is small:** an estimated 45 ms per chunk on the 4070. Nearly all of its 7.2 s is waiting for the 4070's chunk in flight.
- **The second R9700 is held by that:** its time after a chunk alternates between 25 and about 1,000 to 1,130 ms.

**What sets the pace:**

- **4K:** no stage does: one chunk passes through the cards in turn. The 4070 takes the longest (471 ms against 413 and 377).
- **16K:** the 4070's chunks, by 7% over the first R9700 (892 against 830 ms). With two chunks most of the time is still the run through all cards.
- **32K:** the checkpoint rule. A chunk costs 1,564 ms on average; the slowest stage, the 4070, needs 890 (4% more than the first R9700).
- **64K:** the checkpoint rule: 1,443 ms per chunk against the 4070's 902 (5% more than the first R9700).
- **128K:** the checkpoint rule: 1,450 ms per chunk against the 4070's 926 (4% more than the first R9700).

## Why the 4070 waits

From the code (`src/program/generate.cpp`, `MixedSplitHost::prefill` and `pf_snapshot_due`):

1. The 4070 reads chunk c+1 ahead while the first R9700 reads chunk c. **After a chunk that ends at a checkpoint it does not,** because it must save
   its part of the state at exactly that position, and the first R9700 asks for that only when its own chunk is done.
2. Checkpoints come every 16,384 tokens (`--prompt-cache-every`), chunks have 8,192. So every second chunk starts late.
3. **The drafter adds a little:** it shares the 4070, waits for the chunk in flight, and the second R9700 waits with it.

I put these rules into a small timeline model with the measured chunk times (`.ai/runs/0170-model.py`):

| | 4K | 16K | 32K | 64K | 128K |
|---|---:|---:|---:|---:|---:|
| Measured, ms | 1,394 | 3,502 | 6,255 | 11,545 | 23,195 |
| Model, ms | 1,342 | 3,413 | 6,126 | 11,492 | 23,171 |
| First R9700's wait, measured / model, ms | 484 / 484 | 966 / 946 | 1,866 / 1,819 | 3,715 / 3,664 | 7,567 / 7,484 |
| **Calculated:** reading ahead past checkpoints, ms | 1,342 | 3,393 | 5,292 | 8,999 | 17,125 |
| Gain in prompt speed against the model | 0% | +1% | **+16%** | **+28%** | **+35%** |
| **Calculated:** checkpoint every 32,768 tokens, ms | 1,342 | 3,393 | 5,292 | 9,830 | 19,719 |
| Gain | 0% | +1% | +16% | +17% | +18% |

The drafter no longer waiting for the chunk in flight would add another 2 to 4%.

## What an even split would give (a calculation)

Prompt tok/s from the same model, with layers scaled by each card's measured time and the R9700s balanced between them:

| Layers: 4070 / first / second | 32K now | 64K now | 128K now | 32K, reading ahead | 64K, reading ahead | 128K, reading ahead |
|---|---:|---:|---:|---:|---:|---:|
| 14 / 17 / 17 | 5,091 | 5,516 | 5,522 | 5,817 | 6,992 | 7,404 |
| 13 / 18 / 17 | 5,208 | 5,681 | 5,701 | **5,992** | **7,292** | **7,790** |
| 12 / 18 / 18 | 5,214 | 5,745 | 5,799 | 5,888 | 7,097 | 7,599 |
| 11 / 19 / 18 | 5,209 | 5,759 | 5,799 | 5,888 | 7,104 | 7,575 |
| 10 / 19 / 19 | 5,217 | 5,779 | 5,845 | 5,762 | 6,864 | 7,291 |

- **13 layers on the 4070 is the most even split.** With today's rule fewer layers give up to 2% (32K), 5% (64K) and 6% (128K), in line with report 0106.
- At 4K and 16K the split changes less than 3%.
- **Larger chunks for the 4070: not useful now.** At 16,384 tokens every chunk would end at a checkpoint and none could be read ahead. They
  would not fit either: 477 MiB are free, 300 of them reserved, and the buffer for the rows alone needs 320 MiB more. Each layer moved off frees
  about 730 MiB. The total need at 16,384 I could not read from the logs.

## The four replays

`session-0156a` late, 42 requests each, 0 errors, 0 prompt mismatches, 53,937 tokens read. The drafter was on the 4070 in all four.

| Run | Decode tok/s | Thinking | Tool calls | Prompt tok/s (median) | Tokens per window | ms per window | Drafts accepted (MTP) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ref-1` | 136.36 | 116.2 | 153.2 | 1,617 (1,271) | 1.82 | 13.48 | 84.1% (85.8%) |
| `serial` | **112.78** | 97.2 | 123.9 | 1,567 (1,148) | 2.88 | 25.74 | 79.4% (79.5%) |
| `gtt` | 136.63 | 116.8 | 154.5 | 1,622 (1,256) | 1.82 | 13.41 | 85.6% (86.5%) |
| `ref-2` | 139.00 | 116.4 | 154.0 | 1,641 (1,276) | 1.83 | 13.30 | 85.6% (87.0%) |
| `ref-2` against `ref-1` | +1.9% | +0.2% | +0.5% | +1.5% | +0.7% | -1.4% | |
| **`serial` against the mean** | **-18.1%** | -16.4% | -19.3% | -3.8% | +57.5% | +92.3% | |
| `gtt` against the mean | -0.8% (undecided) | +0.5% | +0.6% | -0.4% | -0.6% | +0.1% | |

**Why serial loses here and not in 1+1:** its window carries 58% more tokens but takes 92% longer: 22.7 ms verify plus 2.3 ms drafting. In 1+2 the
pipeline overlaps three stages; in 1+1 only two, and there it gained nothing.

Timed part. Cards: busy %, W, fan % average / peak.

| Run | 4070 | First R9700 `03:00.0` | Second R9700 `07:00.0` | CPU % / W | J per token |
|---|---|---|---|---|---:|
| `ref-1` | 44, 138, 37 / 48 | 69, 169, 40 / 46 | 48, 117, 33 / 56 | 5.5 / 44 | 4.44 |
| `serial` | 25, 85, 31 / 46 | 47, 105, **27** / 46 | 35, 98, 27 / 46 | 5.0 / 36 | **3.55** |
| `gtt` | 45, 140, 36 / 45 | 69, 173, 41 / 51 | 49, 121, 33 / 48 | 5.5 / 44 | 4.45 |
| `ref-2` | 45, 138, 37 / 47 | 67, 169, 41 / 49 | 48, 119, 33 / 48 | 5.5 / 44 | 4.43 |

Serial draws 288 W on the three cards instead of 425 (-32%), 20% less energy per token, and the first R9700's fan runs at 27% instead of 40%. That
makes it a quiet setting, not a fast one.

## Driver pauses

Engine: its own "paused" lines. Probe: the driver's counter, summed over all AMD cards and processes; it has no split per card. The vision helper has
its own pauses. Last column: MiB of pages the kernel moved.

| Run | Phase | Engine: number, longest, sum | Probe: engine / vision helper, ms | Pages moved, MiB |
|---|---|---|---|---:|
| `ref-1` | load | - | 470 / 6 | 404 |
| | warm-up | 1, 4,446 ms, 4,446 ms | 4,446 / 1,861 | 1,384 |
| | **timed** | 11, 1,045 ms, **4,681 ms** | 5,105 / 0 | 1,173 |
| `serial` | load | - | 700 / 101 | 482 |
| | warm-up | 2, 874 ms, 1,165 ms | 933 / 222 | 268 |
| | **timed** | 10, 3,032 ms, **8,772 ms** | 9,269 / 1,047 | 1,486 |
| `gtt` | load | - | 802 / 285 | 815 |
| | warm-up | 1, 4,067 ms, 4,067 ms | 2,967 / 940 | 660 |
| | **timed** | 8, 2,100 ms, **6,179 ms** | 7,794 / 496 | 1,528 |
| `ref-2` | load | - | 539 / 42 | 343 |
| | warm-up | 2, 2,345 ms, 2,791 ms | 2,682 / 976 | 910 |
| | **timed** | 7, 3,269 ms, **6,596 ms** | 7,187 / 1,804 | 2,536 |

- **Did `gtt` act? Yes.** All three processes had both settings at `0`, and GTT use on `03:00.0` rose from 27 to 1,759 MiB at ready, against 40 MiB in the
  other runs. `07:00.0` stayed at 28 MiB.
- **It did not help.** Its pauses lie inside the range of the two references. What it does not cover includes the shared hand-off (961 MiB), which the
  engine registers itself; I did not trace which pages caused the pauses.
- **No cost either:** MemAvailable minimum 46.4 GB (46.3-46.4), swap 1.34 GB (1.30-1.31), load about 15 s (12-15).
- **The trigger is background compaction** (`kcompactd`): it ran in seconds holding 87, 93, 94 and 95% of all paused time, and in under 1% of
  the seconds without a pause. It is not memory shortage. `vm.compaction_proactiveness` is 20 on this machine.

## Events

- **None in any run:** non-finite logits, window failures, link errors, restarts, penalty fallbacks, kernel errors, stalls.
- **A side finding: 1+2 does not park finished conversations.** `tr-c3df` logged "skip parking (stage CUDA1: conversation snapshot: invalid or
  overflowing K/V byte estimate)" 12 times and parked none; `tr-2x` parked 12 and skipped none. Switching between conversations would then
  re-read the prompt. The replays use one conversation and do not show it. Not looked into.

## What to change next

**For prompts**

1. **Let the 4070 save its part of a checkpoint as soon as its own chunk ends,** before it starts the next one. The host knows the position in advance, so
   the read-ahead need not stop. Largest gain, from 32K up; needs an engine change.
2. **Without an engine change: try `--prompt-cache-every 32768`.** Calculated: +16 to +18% from 32K up. Price: after a change in the conversation up to 32K
   tokens are read again instead of 16K.
3. **After 1., try 13 layers on the 4070** (another 3 to 5%).
4. **Look at 1+1 for the same wait.** In report 0169's `b-ref-1` the R9700 waited 15.2 of 60.4 s of the warm-up prompt for the 4070's rows, and the same rule
   exists there. Not analysed further.
5. **Later:** the expert grouping on the CPU costs the 4070 10% of its chunk time.

6. **Find out why 1+2 cannot park conversations** (see Events).

**For decode:** keep the pipeline on 1+2.

**For the pauses:** leave the paged-memory settings out. A run with `vm.compaction_proactiveness=0` would test the cause directly; it is a system setting
and needs the Human User's decision.

## Limits

- One traced run per setup and length; one replay per setting. Gains from the model are calculations, and it leaves out driver pauses.
- The shares of "waiting" rest on the phase names above, not on a separate timer.

## Files

- **Runs:** `out/handoff-0170/quick-{tr-c3df,tr-2x}/`, `replay-{ref-1,serial,gtt,ref-2}/` (each with `gtt.json` and the pause probe); configs in `configs/`; `drive.sh`, `drive.log`.
- **Tables:** `prompts.md`, `pauses.md`, `sys.md`, `replay-summary.md`, `window-time.md`, `analysis/compare.md`, `analysis/summary-0170.md`.
- **Scripts (committed):** new `.ai/runs/0170-model.py`, `0170-prompts.py`, `0170-compare.py`.
