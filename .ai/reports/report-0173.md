# Report 0173

**Verdict: the read ahead past checkpoints is correct.** The 4070 hands over the same bits with and without it, and report 0171's wrong code comes back **with the
read ahead off**.

**Status: Completed.** Ten checks, four quick benches and two replays, all in the planned order, all after-run checks normal. GPU time: 47 of 80 minutes.
`HSA_ENABLE_SDMA=0` in every run.

- **On 1+2 long prompts are read 16% (32K), 28% (64K) and 37% (128K) faster.** Report 0170 calculated 16, 28 and 35%.
- **On 1+1 it gives 11% at 64K and 18% at 128K,** and nothing up to 32K.
- **No measurable cost:** below those lengths the ranges overlap, and decode is unchanged.
- **Recommendation: turn it on by default.**

## Build

- `feat/pipelined-1plus1` at `8477530fd`, in `out/handoff-0173/{hip,cuda}/`, with report 0171's script and flags. Both backends compile. **No fixes, no commit there.**
- CPU tests: 2 of 2 on each backend. `check_off_is_vanilla.py`: 13 of 13.

## The checksums

| Comparison | Prompt chunks of 1,024 tokens or more | Checkpoint parts, equal | Read ahead: `off` / the other run |
|---|---:|---:|---:|
| `c11-off-a` against `c11-off-b` | 10 of 10 equal | 5 of 7 | 5 / 5 chunks |
| against `c11-on-a` | 10 of 10 | 5 of 7 | 5 / 7 |
| against `c11-on-b` | 10 of 10 | 5 of 7 | 5 / 7 |
| `c11-off-c` against `c11-on-c` | 10 of 10 | 5 of 7 | 5 / 7 |
| `c11-off-d` against `c11-on-d` | 10 of 10 | 5 of 7 | 5 / 7 |
| `c12-off-a` against `c12-on-a` | **20 of 20** | **12 of 12** | 10 / 16 |

No "ROWS CHANGED" line, no part restored with other bits than saved, no failed request, no engine error in any run.

### The two parts that differ on 1+1

- **Which:** always the parts at about 59,730 and 59,750 tokens (steps A2 and B2), fields `gdn` and `tails`, and the 89-token chunk just before each.
- **They follow a written answer.** The state then contains decoded windows, and those need not be cut the same way twice (the compare script says so for short
  chunks, but still counts the parts). They differ between the two `off` runs as well, so the read ahead is not the reason.
- Nothing was being read ahead there: the prompt is a single chunk.

### Which case of the rule?

Taken literally, the third: "the two `off` runs differ", so the codes decide. No code is wrong only with the read ahead, so part 2 ran. In substance it is the clean
case: everything that is read from a prompt alone is equal in every comparison.

## The codes

58 per run, 580 in all, 578 right.

| Step | `on-a` | `off-a` | `on-b` | `off-b` | `on-c`, `off-c`, `on-d`, `off-d` | `c12-on-a`, `c12-off-a` |
|---|---|---|---|---|---|---|
| A (12), B (12), A2 (11), B2 (11) | all | all | all | all | all | all |
| C2 after the stop (12) | 12 | **11** | 12 | **11** | 12 each | 12 each |

- **Both errors are report 0171's:** entry 1376, answered with 20913, the code of entry 1375. It stands at about 26.6K tokens, before the first checkpoint
  at 29,740.
- **Over both reports, this question on 1+1:** wrong in 1 of 3 runs with the read ahead, and in 2 of 3 without. It is a close call for the model that small
  differences on the R9700's side can tip.

## Prompt speed, on against off

Median (range) of three runs, tok/s.

| 1+2 | Off | On | Change | Ranges overlap | Calculated (0170) | First token, s | First R9700 waits, ms |
|---|---:|---:|---:|---|---:|---:|---:|
| 4K | 2,754 (2,583-2,784) | 2,622 (2,533-2,639) | -4.8% | yes | 0% | 1.49 / 1.57 | 453 / 471 |
| 16K | 4,412 (4,412-4,484) | 4,355 (3,962-4,458) | -1.3% | yes | +1% | 3.67 / 3.72 | 946 / 930 |
| 32K | 4,893 (4,765-4,986) | **5,667** (5,651-5,748) | **+15.8%** | no | +16% | 6.59 / 5.69 | 1,852 / 950 |
| 64K | 5,347 (5,015-5,456) | **6,816** (6,160-7,007) | **+27.5%** | no | +28% | 12.03 / 9.44 | 3,683 / 957 |
| 128K | 5,266 (5,266-5,378) | **7,228** (7,152-7,447) | **+37.3%** | no | +35% | 24.37 / 17.79 | 7,520 / 976 |

| 1+1 | Off | On | Change | Ranges overlap | First token, s | R9700 waits, ms |
|---|---:|---:|---:|---|---:|---:|
| 4K | 1,752 (1,596-1,782) | 1,662 (1,631-1,784) | -5.2% | yes | 2.33 / 2.46 | 497 / 499 |
| 16K | 2,653 (2,637-2,674) | 2,665 (2,652-2,669) | +0.5% | yes | 6.09 / 6.07 | 1,911 / 1,910 |
| 32K | 3,168 (3,149-3,173) | 3,168 (3,164-3,186) | 0.0% | yes | 10.16 / 10.16 | 1,890 / 1,898 |
| 64K | 3,225 (3,205-3,248) | **3,570** (3,518-3,610) | **+10.7%** | no | 19.91 / 17.99 | 3,969 / 1,889 |
| 128K | 3,168 (3,154-3,174) | **3,739** (3,733-3,770) | **+18.0%** | no | 40.47 / 34.32 | 8,630 / 1,887 |

- **The wait is now the same at every length:** about 1.0 s on 1+2 and 1.9 s on 1+1, the 4070's first chunk, which nothing can hide.
- **1+1 gains nothing at 32K** because that prompt has only two chunks and no checkpoint between them.
- **4K:** the prompt is one chunk, so the switch has nothing to act on. I read the 5% as spread.
- **Driver pauses** in the long prompts, all three runs together: 1+2 at 64K and 128K 3.4 and 1.9 s off, 3.2 and 1.6 s on. 1+1 from 32K up had none off, but 2.4, 2.9 and 3.5 s on,
  so the gain there may be slightly understated.

**Against two R9700s** (`tr-2x`, report 0170: one traced run, with pauses at 16K and 32K, so only roughly):

| | 4K | 16K | 32K | 64K | 128K |
|---|---:|---:|---:|---:|---:|
| 1+2 with the read ahead | +13% | +30% | +25% | +24% | +22% |
| 1+2 without (this report) | +19% | +32% | +8% | -3% | -11% |

**1+2 no longer falls behind two R9700s at long prompts.**

## The replays

`session-0156b` late, 73 requests, 0 errors, 0 prompt mismatches. The runs without the read ahead are report 0171's, on the older build and hours earlier.

| | `12` (0171) | `r12-on` | `11-1` / `11-2` (0171) | `r11-on` |
|---|---:|---:|---:|---:|
| **Warm-up, 171,143 tokens, s** | 35.5 | **28.0** | 58.8 / 64.0 | **49.1** |
| Reading speed in it, tok/s | 4,842 | **6,152** | 2,918 / 2,713 | **3,592** |
| Prompt, timed part, tok/s (median) | 1,531 (1,099) | 1,490 (1,089) | 859 (623) / 854 (605) | 819 (576) |
| First token, median, s | 0.52 | 0.56 | 0.88 / 0.89 | 0.92 |
| Decode, tok/s | 146.0 | 148.6 | 112.2 / 114.2 | 114.5 |
| Thinking / tool calls | 104.9 / 154.9 | 111.1 / 155.2 | 87.3 / 118.4, 88.7 / 120.1 | 90.4 / 121.1 |
| Wall time, s | 345 | 335 | 472 / 459 | 467 |
| J per token | 4.23 | 4.29 | 4.56 / 4.50 | 4.52 |
| MemAvailable minimum, MiB | 46,285 | 41,882 | 4,582 / 5,922 | 5,818 |

- **The gain shows where a long prompt is read:** the warm-up reads 27% faster on 1+2 and 23% faster than `11-1` on 1+1.
- **The timed part has no long prompts:** the median is about 500 new tokens and the largest 5,011, all below one chunk's checkpoint distance. The read ahead cannot
  act there.
- **There 1+1 read 4.4% slower than the mean of 0171's two runs,** about 30 to 40 ms per request; 1+2 2.7% (undecided). With nothing for the switch to act on, another build and
  session are the likelier reason, but I did not test that.
- **Decode is unchanged:** +1.8% and +1.2%, undecided.

Busy %, average W, fan % average / peak, timed part:

| Run | 4070 | R9700 `03:00.0` | R9700 `07:00.0` |
|---|---|---|---|
| `r12-on` | 44, 141, 35 / 54 | 67, 167, 39 / 46 | 50, 122, 34 / 44 |
| `r11-on` | 28, 86, 30 / 36 | 79, 193, 45 / 62 | idle |

## Events

- **None in any run:** non-finite logits, window failures, link errors, restarts, engine errors, stalls, kernel errors.
- **Driver pauses, timed part:** `r12-on` 14 with 11.1 s, the longest 5.2 s; `r11-on` none.
- **A disturbance in `r12-on`:** from 21:51:46 the whole CPU was at 60 to 97% for about 20 to 30 s, against 5% normally. The run's own processes did not grow, and the system log names no
  cause. So its CPU figures (11.7% average) are not its own, and it may have cost a little speed.

## Next steps

1. **Make the read ahead the default** (`STRATA_MIXED_CKPT_AHEAD` unset = on) and note the result in `.ai/DIVERGENCE.md`. I changed nothing on the branch.
2. **Try 13 layers on the 4070 in 1+2:** report 0170 calculated another 3 to 5% once the read ahead works.
3. **The compare script** could leave out parts that follow a written answer; as it is, it reports a difference on every clean 1+1 pair.

## Files

- **Runs:** `out/handoff-0173/replay-{c11-*,c12-*,r12-on,r11-on}/`, `quick-{q12,q11}-{off,on}/`; `drive.sh`, `drive.log`; configs in `configs/`.
- **Tables:** `compare-checks.txt`, `analysis/compare.md`, `analysis/summary-0173.md`, `sys.md`, `replay-summary.md`.
- **Script (committed):** `.ai/runs/0171-compare.py` now also takes this report's runs.
