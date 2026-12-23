# Report 0171

**Status: Completed, with one finding. The handoff's rule for it was applied.** The four checks, two of the four quick benches and all six replays ran. Every
after-run check was normal. GPU time: 72 of 120 minutes. `HSA_ENABLE_SDMA=0` in every run. No GPU process is left running.

- **The finding:** in `check-11` (1+1, read ahead on) one of 58 codes was wrong; `check-11-off` had all 58 right. So `q12` and `q11` were left out, and
  the replays ran with `STRATA_MIXED_CKPT_AHEAD=0`. The cause is open: a real fault and a chance slip of the model are both possible.
- **So the read ahead has no benchmark yet.** The checks only hint at it: 1+2 read the 60K prompt 28% faster (0170 calculated +28% at 64K), 1+1 14% faster.
- **1+1 at 16 GB is on par with the 4070 alone in decode, not ahead:** 113.2 against 111.2 tok/s (+1.8%, undecided), and +0.3 to +1.0% at an equal mix.
  Prompts are read 2.2 times as fast, and the slice finishes 18% sooner.
- **Against one R9700 at 16 GB, 1+1 leads:** decode +13.7%, prompts +11.8%.
- **1+2 leads everything:** 146.0 tok/s, +31% over the 4070 alone, prompts at 4 times its speed.
- **Parking on 1+2 works:** 4 parked, 2 restored, none skipped in each check. A return reuses all but 96 tokens.

## Build

- `feat/pipelined-1plus1` at `9e16af05e`, in `out/handoff-0171/{hip,cuda}/`, with report 0169's script and flags. Both backends compile. **No fixes, no commit there.**
- CPU tests: 2 of 2 on each backend (`test_checkpoint_ahead` is in the first). `check_off_is_vanilla.py`: 13 of 13.

## The four checks

Right answers; prompt tokens / cached tokens; seconds for the whole step.

| Step | Tokens, all runs | `check-12` | `check-12-off` | `check-11` | `check-11-off` |
|---|---|---|---|---|---|
| A cold | 59,479 / 0 | 12 of 12, 11.3 s | 12 of 12, 13.7 s | 12 of 12, 18.6 s | 12 of 12, 21.3 s |
| B from a checkpoint of A | 59,496 / 32,768 (1+1: 29,736) | 12 of 12, 7.0 s | 12 of 12, 8.5 s | 12 of 12, 11.0 s | 12 of 12, 11.0 s |
| A2 back to A | 59,738 / 59,642 | 11 of 11, 2.1 s | 11 of 11, 2.4 s | 11 of 11, 2.0 s | 11 of 11, 1.9 s |
| B2 back to B | 59,755 / 59,659 | 11 of 11, 2.3 s | 11 of 11, 3.1 s | 11 of 11, 1.8 s | 11 of 11, 1.6 s |
| C stopped after 5 s | read so far | 40,960 | 32,768 | 14,870 | 14,870 |
| C2 the same again | 59,486 / 32,768 (1+1: 0) | 12 of 12, 6.6 s | 12 of 12, 7.5 s | **11 of 12**, 17.8 s | 12 of 12, 20.0 s |

No request failed, no engine error, and no "was not saved ahead" line.

### The wrong code

- **What:** C2 on 1+1. Entry 1376 is 56523; the model answered 20913, **the code of entry 1375, one line above**. The other 11 were right.
- **Every other answer is identical** in all four runs, character for character.
- **For a chance slip:** a neighbour's code is a typical reading error; step A took the same path (cold, four chunks) without an error; results on this
  engine vary slightly with what the CPU and the cache hold.
- **For a fault:** it is exactly the comparison the handoff names, and right after a stopped prompt.
- **What I looked at:** the stopped prompt had saved no checkpoint part ahead (it was stopped after chunk 1), the front stage was reset, and C2 read from
  token 0. I read the host's and the front stage's code for this path (row buffers, saved part, reset) and found no cause. That does not prove there is none.

### Prompt reading in the checks: only a hint

One run each, and driver pauses disturb some of them (in brackets, ms).

| Prompt part, engine time | 1+2 on | 1+2 off | Speed | 1+1 on | 1+1 off | Speed |
|---|---:|---:|---:|---:|---:|---:|
| A, 59,479 tokens, ms | 9,305 (2,634) | 11,951 (1,696) | **+28%** | 17,258 (235) | 19,729 (5,159) | **+14%** |
| B, 26,728 / 29,760 tokens, ms | 5,414 (1,430) | 6,688 (2,111) | +24% | 9,740 (0) | 9,748 (0) | 0% |
| C2, 26,718 / 59,486 tokens, ms | 5,028 (0) | 5,891 (0) | +17% | 16,549 (0) | 18,858 (877) | +14% |

On 1+1 the R9700's wait for the 4070's rows halved: 1,957 against 3,982 ms in A, 1,860 against 3,896 ms in C2. In B it did not change (2,025 against 2,035 ms):
its second chunk was already read ahead without the change.

### Parking

| | Parked | Restored | Skipped | Parking, ms | Restoring, ms |
|---|---:|---:|---:|---|---|
| `check-12` | 4 | 2 | 0 | 246-389 | 128, 290 |
| `check-12-off` | 4 | 2 | 0 | 229-359 | 127, 198 |

- **A return costs about 2 to 3 s in all** on 1+2, 1.4 to 2.4 s of it writing the answer. Reading the new 96 tokens took 0.6 to 1.0 s.
- The drafter starts without context, as designed; it still got 75 of 80 and 74 of 75 drafts accepted in `check-12`.
- The two quick benches parked 30 conversations each and skipped none.

## Quick benches: read ahead off only

Median (range) of three runs. The comparison on against off does not exist, because `q12` and `q11` were left out.

| Length | `q12-off`, tok/s | First token, s | First R9700 waits, ms | `q11-off`, tok/s | First token, s | R9700 waits, ms |
|---|---:|---:|---:|---:|---:|---:|
| 4K | 2,781 (2,681-2,814) | 1.48 | 453 | 1,769 (1,707-1,778) | 2.31 | 494 |
| 16K | 4,471 (4,428-4,479) | 3.63 | 941 | 2,556 (2,555-2,669) | 6.32 | 1,907 |
| 32K | 4,912 (4,870-4,992) | 6.56 | 1,848 | 3,155 (3,152-3,164) | 10.20 | 1,898 |
| 64K | 5,366 (5,363-5,446) | 11.99 | 3,687 | 3,241 (3,233-3,261) | 19.81 | 3,966 |
| 128K | 5,390 (5,378-5,492) | 23.81 | 7,513 | 3,157 (3,156-3,191) | 40.62 | 8,632 |

- **The wait on 1+2 repeats report 0170's** (7,567 ms at 128K there), so its calculation still describes the state without the change.
- **1+1 has the same wait:** 21% of the reading time at 128K and 30% at 16K. That is what the read ahead can shorten there.
- Decode, agent turns, median: 123.3 (`q12-off`) and 112.4 tok/s (`q11-off`). No failures.

| 1+2, read ahead off, against two R9700s | 4K | 16K | 32K | 64K | 128K |
|---|---:|---:|---:|---:|---:|
| `tr-2x` (report 0170, one traced run), tok/s | 2,320 | 3,343 | 4,527 | 5,512 | 5,924 |
| `q12-off` against it | +20% | +34% | +9% | -3% | -9% |

Only a rough comparison: `tr-2x` was traced, and its 16K and 32K contain driver pauses.

## The agent-session slice

`session-0156b` late, 73 requests each, greedy. 0 errors and 0 prompt mismatches in all six. Read ahead off in all.

| | `nv-1` | `nv-2` | `11-1` | `11-2` | `r1` | `12` |
|---|---:|---:|---:|---:|---:|---:|
| **Decode, tok/s** | 111.1 | 111.3 | 112.2 | 114.2 | 99.6 | **146.0** |
| Thinking | 89.8 | 92.3 | 87.3 | 88.7 | 80.3 | 104.9 |
| Tool calls | 116.6 | 116.7 | 118.4 | 120.1 | 104.3 | 154.9 |
| **Prompt, tok/s** (median) | 387 (271) | 387 (269) | 859 (623) | 854 (605) | 766 (561) | **1,531** (1,099) |
| First token, median, s | 1.87 | 1.88 | 0.88 | 0.89 | 0.94 | 0.52 |
| Wall time, s | 565 | 572 | 472 | 459 | 506 | 345 |
| Warm-up (171,143 tokens), s | 84.0 | 85.1 | 58.8 | 64.0 | 65.0 | 35.5 |
| Drafts accepted (MTP only), % | 83.7 (83.1) | 83.4 (83.5) | 81.5 (81.9) | 81.2 (81.2) | 82.8 (82.4) | 86.5 (88.1) |
| Tokens per window | 3.17 | 3.16 | 3.12 | 3.22 | 3.17 | 1.91 |
| ms per window | 28.64 | 28.48 | 27.85 | 28.32 | 31.99 | 13.16 |
| of it swap wait, ms | 0.28 | 0.29 | 0.50 | 0.51 | 0.18 | - |
| J per token (cards and CPU) | 4.18 | 4.11 | 4.56 | 4.50 | 5.21 | 4.23 |
| MemAvailable minimum, MiB | 7,070 | 8,459 | 4,582 | 5,922 | 8,999 | 46,285 |
| CPU, % / W | 41 / 105 | 40 / 102 | 43 / 95 | 43 / 95 | 45 / 110 | 6 / 43 |

Wall time includes the recording's own pauses, the same in every run.

| Difference | Decode | Thinking | Tool calls | Prompt | Wall time | ms per window |
|---|---:|---:|---:|---:|---:|---:|
| `nv-2` against `nv-1` | +0.1% | +2.8% | 0.0% | +0.2% | +1.2% | -0.6% |
| `11-2` against `11-1` | +1.8% | +1.5% | +1.5% | -0.6% | -2.6% | +1.7% |
| **1+1 against the 4070 alone** (means of two) | **+1.8%** | -3.4% | +2.2% | **+121%** | **-18%** | -1.6% |
| 1+1 against `r1` | **+13.7%** | +9.6% | +14.3% | +11.8% | -8% | -12.2% |
| `r1` against the 4070 alone | -10.5% | -11.9% | -10.6% | +98% | -11% | +12.0% |
| `12` against the 4070 alone | +31.3% | +15.2% | +32.8% | +296% | -39% | |
| `12` against 1+1 | +29.0% | +19.2% | +29.9% | +79% | -26% | |
| `12` against `r1` | +46.7% | +30.7% | +48.5% | +100% | -32% | |

### 1+1 against the 4070 alone: a lead, or on par?

**On par.** The answer does not depend on how one counts:

- **Headline:** both `11` runs are above both `nv` runs, but by 1.8% on average. That is inside the 3% the handoff calls undecided.
- **Equal mix of thinking and tool calls:** +1.0% at the share the `nv` runs had (16.6% thinking tokens), +0.3% at the recording's (27.6%).
- **By phase it splits:** thinking 3.4% slower, tool calls 2.2% faster.
- **The gain is in the prompts:** 2.2 times as fast, first token in half the time (earlier in 72 of 73 requests in each pairing).

This is the project's "faster prompt reading with decode on par", not "clearly outperforms" in decode. The read ahead would help prompts, not decode.

### Cards, timed part

Busy %, average W, fan % average / peak.

| Run | 4070 | R9700 `03:00.0` | R9700 `07:00.0` |
|---|---|---|---|
| `nv-1` | 94, 154, 41 / 100 | idle | idle |
| `nv-2` | 94, 155, 41 / 100 | idle | idle |
| `11-1` | 28, 86, 30 / 33 | 79, 193, 43 / 48 | idle |
| `11-2` | 30, 86, 30 / 33 | 79, 191, 43 / 48 | idle |
| `r1` | idle | 93, 256, 56 / 61 | idle |
| `12` | 46, 142, 37 / 53 | 69, 172, 40 / 45 | 50, 122, 34 / 44 |

- **The 4070's fan peak of 100%** comes from the end of the warm-up: above 60% for about 35 s, of which 4 to 6 s reach into the timed part; the card was at 70 to 72 C.
- `r1` is the loudest R9700 setup, `12` keeps both R9700s at or below 45%.

## Events

- **None in any run:** non-finite logits, window failures, link errors, restarts, engine errors, stalls, kernel errors. Neither of the long-prompt stalls
  of reports 0168 and 0169 came back in the nine 1+1 and 1+2 runs.
- **Driver pauses:**

| Run | Warm-up, ms | Timed part: number, sum |
|---|---:|---|
| `nv-1`, `nv-2` | 0 | none |
| `11-1` | 626 | none |
| `11-2` | **16,603, one report** | none |
| `r1` | 344 | 2, 0.2 s |
| `12` | 1,930 | 13, 3.1 s |

- **The 16.6 s in `11-2` were no stall:** the cards' power, looked at every 2 s, shows no long standstill, and the prompt took only 4.4 s longer than in `11-1`. The
  timed figures are not affected.
- **Swap:** 1.4 GB until `nv-2` started, 2.9 GB in `nv-2` and `11-2`.

## Next steps

1. **Settle the finding first.** Run `check-11` and `check-11-off` several times each, about 1.5 minutes per run, with different lists. If wrong codes appear
   with the read ahead off as well, it was the model. A sharper test: compare the state or the logits after the same prompt with and without it.
2. **Until then leave the read ahead off.** It is on by default at `9e16af05e`, so configs need `STRATA_MIXED_CKPT_AHEAD=0`, or the default has to change.
3. **Then run `q12` and `q11`** against the figures above. The hint is large enough to be worth it.
4. **Parking on 1+2 can stay.**

## Limits

- One wrong code in one run is thin evidence either way; the plan allowed no repeat.
- `r1` and `12` have one run each on this slice. Their differences are far above 3%.

## Files

- **Runs:** `out/handoff-0171/replay-{check-*,nv-*,11-*,r1,12}/`, `quick-{q12,q11}-off/`; the answers in `replay-check-*/results/*/check.json`; `drive.sh`, `drive.log`.
- **Configs:** `configs/`; as planned before the finding in `configs-before-finding/` and `plan-before-finding.txt`.
- **Tables:** `analysis/compare.md`, `analysis/summary-0171.md`, `analysis/compare-0169.md`, `sys.md`, `replay-summary.md`, `window-time.md`.
- **Scripts (committed):** `.ai/runs/0171-configs.py` now holds the plan after the finding; new `.ai/runs/0171-compare.py`. Report 0170's scripts were not used:
  they need its trace and its pause probe.
