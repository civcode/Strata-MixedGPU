# Report 0169

**Status: Stopped (safety).** The R9700 stalled in the third replay (`prompt`, the first replay with the prompt kernel copy) and the engine
aborted itself. The after-run check reported it, so I stopped the plan there.

**Then resumed on the Human User's word** ("I recommend leaving the prompt kernel copy off and repeating only the table patch, with nv and
both references. accepted"): `ref`, `patch`, `nv`, `ref` again, all with normal checks and no stall.

- **Take the table patch.** It decodes at 108.0 and 110.0 tok/s, against 101.4 to 103.0 in three references: +6.4% between the means, ranges apart.
  About 5% of it is shorter waiting; the rest is more tokens per window, which varies between runs.
- **1+1 is now on par with the 4070 alone, perhaps slightly ahead.** The headline is +4.5% (110.0 against 105.3), but `nv` generated more thinking,
  which is slower. By phase it is +0.5% (thinking) and +2.6% (tool calls), both undecided. Prompts are read 2.3 times as fast.
- **The residency table was the fixed part of the swap wait:** 4.9 to 5.6 ms a round, with the patch 0.03 to 0.05 ms.
- **The table stays correct:** 0 mismatches in both checks.
- **Keep the prompt kernel copy off.** It stalled in one of three starts, and the two clean ones hint at little gain.
- **Not run:** `both`, `r1`, `r1-both` and the four quick benches. `prompt` has no result. So one R9700 has no figure with the patch.

GPU time: 58 of 100 minutes. `HSA_ENABLE_SDMA=0` in every run. No GPU process is left running.

## The stall

`prompt` = `ref-1` plus `STRATA_MIXED_PROMPT_KERNEL_COPY=1`; the table patch was off.

| Time | What happened |
|---|---|
| 17:19:32 | Start; the warm-up prompt (175,708 tokens) reads normally up to token 99,784 |
| 17:20:29 | The R9700 shows 100% busy at about 85 W; the 4070 and the CPU are idle |
| 17:22:00-17:22:17 | Short breaks in the pattern; the kernel warning below falls here |
| 17:22:17 | It stalls again, at layer 28 of the same prompt chunk |
| about 17:23:20 | The engine's watchdog: no progress for 60 s, "the prompt's GPU work (GPU 0) was still running". It aborts (exit code -6) |
| 17:23:29 | The run ends; the check lists four stalls of 63, 25, 34 and 26 s |

- **Kernel log:** no error. One warning at 17:22:03: `svm_range_restore_work [amdgpu] hogged CPU for >10000us 4099 times`. In report 0168's
  stall a similar warning (`restore_userptr_worker`) came 45 s before.
- **Driver pauses:** the engine counted 16.6 s since its start, 3.5 s of them in this request. They do not cover the roughly 170 s of standstill.
- **Not a shortage of RAM:** 6.2 GB were available and swap did not move.
- **Afterwards:** all cards answer, the R9700 idles at 17 W, nothing is left running.
- **Cause: unknown.** `check` and `r1-check` read the same warm-up prompt with the same switch and did not stall. Report 0168's stall had
  the switch off and SDMA on. So a wider driver problem is possible, with the switch making it more likely; one event cannot show that.

## Build

- `feat/pipelined-1plus1` at `4dede2df3`, cloned to `out/handoff-0169/src`, with report 0166's script and flags. Both backends compile; no fixes, no commit there.
- CPU tests: 2 of 2 on each backend. `check_off_is_vanilla.py`: 14 of 14.

## Correctness checks

| Run | Windows compared | Mismatches | After-run check |
|---|---:|---:|---|
| `check` (1+1) | at least 2,048 | **0** | normal |
| `r1-check` (one R9700) | at least 2,048 | **0** | normal |

- The engine prints the count every 256 windows, and prints any mismatch at once; there was none.
- The check waits for the verifier's stream before it reads the table back. It proves the content, not the order against the window; the
  order rests on both using the same stream.

## Did each switch act?

| Run | Table patch | Prompt kernel copy |
|---|---|---|
| `check`, `r1-check` | "sends the changed residency entries only" | its line is there; no ordinary copy reported |
| `ref-1` | no line; all 2,345 rounds sent the whole table | no line |
| `patch` | its line is there; 2,567 of 2,580 rounds patched, 135 entries each, 13 whole | no line |
| `prompt` | no line | its line is there; no ordinary copy reported before the abort |

The kernel copy for expert swaps was on in all these runs. In the repeat, the second `patch` patched 2,560 of 2,571 rounds, 134 entries each.

## Where the swap wait is

| | `ref-1` | `patch` |
|---|---:|---:|
| Waiting for the copies, ms per round | 2.09 | 1.86 |
| **Residency table, ms per round** | **5.41** | **0.03** |
| Waiting for the copies, ms per window | 0.52 | 0.46 |
| **Residency table, ms per window** | **1.35** | **0.01** |
| Swap wait, ms per window | 1.87 | 0.47 |

**Report 0168's suspicion is confirmed.** The table was 72% of the wait and matches the 4 to 5 ms per round estimated there. What is left
is the copies themselves. The repeat gives the same picture (next section).

## The repeat: `ref`, `patch`, `nv`, `ref`

42 requests each, 0 errors, 0 prompt mismatches, 53,937 tokens read. Run names in `out/`: `b-ref-1`, `b-patch`, `b-nv`, `b-ref-2`.

| Run | Decode tok/s | Thinking | Tool calls | Prompt tok/s (median) | Warm-up, s | First token after the prompt, ms (median) |
|---|---:|---:|---:|---:|---:|---:|
| `ref` (first) | 102.99 | 88.4 | 112.9 | 956 (680) | 60.5 | 59 |
| `patch` | **109.99** | 97.8 | 118.9 | 961 (709) | 62.6 | 58 |
| `nv` (4070 alone) | 105.26 | 97.3 | 115.9 | 420 (291) | 90.0 | 59 |
| `ref` (last) | 101.37 | 88.3 | 112.2 | 955 (687) | 61.1 | 61 |

| Run | ms per window | Verify | Drafting | Swap wait | of it copies | of it table | Swaps per window | Tokens per window |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ref` (first) | 28.38 | 23.77 | 2.83 | 1.68 | 0.46 | 1.22 | 16.7 | 2.90 |
| `patch` | **27.07** | 23.65 | 2.86 | **0.46** | 0.45 | 0.01 | 16.7 | 2.95 |
| `nv` | 26.51 | 23.43 | 2.64 | 0.42 | - | - | 23.3 | 2.77 |
| `ref` (last) | 28.17 | 23.40 | 2.81 | 1.85 | 0.45 | 1.40 | 16.2 | 2.83 |

| Pair | Decode | Thinking | Tool calls | Prompt | ms per window | Tokens per window |
|---|---:|---:|---:|---:|---:|---:|
| `ref` last against first | -1.6% | -0.2% | -0.6% | -0.1% | -0.7% | -2.4% |
| **`patch` against the mean of these two** | **+7.6%** | +10.7% | +5.7% | +0.6% | -4.3% | +2.9% |
| `patch` against `nv` | +4.5% | +0.5% | +2.6% | **+129%** | +2.1% | +6.7% |
| The references' mean against `nv` | -2.9% | -9.2% | -2.9% | +127% | +6.7% | +3.7% |

- **How solid is the patch?** The swap wait fell by 1.3 ms in this pair and 1.4 ms in the first, about 5% of a window each time. Expect about 5%, not 7.6%.
- **How solid is the lead over `nv`?** One `nv` run, with fewer tokens per window than in reports 0166 and 0168 (2.77 against 2.85 to 2.91). At an equal
  mix of thinking and tool calls the lead is about 1.5%. Its windows are still 2% shorter than 1+1's.
- **What is left of the swap wait** is the copies, and it now equals `nv`'s.

## The two replays before the stop

42 requests each, 0 errors, 0 prompt mismatches, 53,937 tokens read.

| Run | Decode tok/s | Thinking | Tool calls | Prompt tok/s (median) | Warm-up, s | First token after the prompt, ms (median) |
|---|---:|---:|---:|---:|---:|---:|
| `ref-1` | 102.94 | 93.1 | 110.8 | 957 (701) | 60.6 | 58 |
| `patch` | **108.02** | 94.5 | 118.0 | 950 (706) | 61.0 | 61 |
| Difference | **+4.9%** | +1.5% | +6.5% | -0.7% | +0.6% | |

| Run | ms per window | Verify | Drafting | Swap wait | Join | Swaps per window | Tokens per window |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ref-1` | 28.72 | 23.88 | 2.85 | 1.87 | 0.02 | 16.9 | 2.93 |
| `patch` | **26.93** | 23.51 | 2.85 | **0.47** | 0.01 | 16.8 | 2.89 |

- **Windows are 1.79 ms (6.2%) shorter.** The swap wait accounts for 1.40 ms (4.9% of a window). Verify gives another 0.37 ms, which may be chance.
- **Tokens per window were 1.4% lower,** so the gain does not come from lucky drafts.

## Prompts: only a hint

`prompt` and the quick benches gave nothing. What exists is the prompt reading of the two check runs. They were traced for the table
check, which acts before decode windows only; still, this is no benchmark.

| | Switch | Warm-up, s | First 10 requests, tok/s |
|---|---|---:|---:|
| 1+1 `ref-1` / `patch` | off | 60.6 / 61.0 | 949 / 940 |
| 1+1 `check` | on | 59.4 | 963 |
| 1+1 `sdma` (report 0168) | SDMA on | 54.8 | 1,064 |
| One R9700, `r1-16-kcopy` (report 0168) | off | 67.9 | 836 |
| One R9700, `r1-check` | on | 70.3 | 840 |
| One R9700, `r1-16-sdma` (report 0168) | SDMA on | 55.8 | 1,015 |

In 1+1 the switch gives 1 to 3% here, and one R9700 shows no gain. Nothing points to SDMA's 12 and 24%.

## Machine

| Run | MemAvailable min, MiB | Swap peak, MiB | CPU % / W | 4070: busy %, W, fan % | R9700: busy %, W, fan % | J per token | Driver pauses, timed part |
|---|---:|---:|---|---|---|---:|---|
| `ref-1` | 4,387 | 1,912 | 41 / 92 | 26, 82, 30 | 77, 186, 42 | 4.77 | 8, 6.2 s |
| `patch` | 4,663 | 1,292 | 42 / 93 | 29, 84, 30 | 78, 193, 44 | 4.64 | 4, 3.1 s |

| `b-ref-1` | 4,637 | 1,237 | 42 / 93 | 28, 83, 30 | 78, 187, 42 | 4.66 | 11, 5.8 s |
| `b-patch` | 4,708 | 1,228 | 43 / 93 | 28, 84, 30 | 79, 194, 44 | 4.56 | none |
| `b-nv` | 7,204 | 1,218 | 39 / 100 | 93, 157, 39 | idle | 4.22 | none |
| `b-ref-2` | 5,910 | 2,943 | 42 / 92 | 28, 82, 30 | 79, 187, 41 | 4.75 | none |

- The second R9700 was idle throughout.
- In `b-nv` the 4070's fan ran above 60% (peak 100%) for 10 s from 17:45:52, during the warm-up; the card peaked at 72 C over the run. It has no part in the timed figures.
- **Events in `check`, `r1-check`, `ref-1`, `patch` and the four repeats:** no non-finite logits, stalls or kernel errors, and in the replays no window failures or link errors.
- **Driver pauses in the warm-ups:** 4.3 s (`ref-1`), 4.0 s (`patch`), 3.8 s (`b-ref-1`), 8.4 s (`b-patch`, whose warm-up took 2 s longer), 0.4 s (`b-ref-2`).

## Recommendation

1. **Take `STRATA_MIXED_RES_PATCH=1` as the setting for serial 1+1.** The gain repeats and the table check is clean.
2. **Keep `STRATA_MIXED_PROMPT_KERNEL_COPY` off.** The gain it hints at does not justify a stall.
3. **Still to measure:** one R9700 at 16 GB with the patch, and `nv` against `patch` on the agent-session slice before claiming a lead.
4. **Two stalls in two sessions deserve their own look.** Both came while a prompt was read, with a driver restore worker busy nearby.

## Files

- **Stall:** `out/handoff-0169/stall/` (engine and server log, system probe, kernel log, state of the cards); the run is in `replay-prompt/`.
- **Runs and tables:** `out/handoff-0169/replay-<run>/`; `analysis/compare.md`, `analysis/summary-0169.md`, `sys.md`, `replay-summary.md`; the repeat in `replay-b-<run>/` and `analysis-b/`; driver `drive.sh`, log `drive.log`.
- **Script (committed):** new `.ai/runs/0169-compare.py`. Its quick-bench part has not run on data yet.
