# Report 0169

**Status: Stopped (safety).** The R9700 stalled in the third replay (`prompt`, the first replay with the prompt kernel copy) and the engine
aborted itself. The after-run check reported it, so I started no further GPU runs.

- **Done:** the build with its tests, both correctness checks, `ref-1` and `patch`. **Not run:** `both`, `nv`, `r1`, `r1-both`, `ref-2` and all
  four quick benches. `prompt` has no result.
- **The residency table is the fixed part of the swap wait.** It cost 5.41 ms a round (1.35 of 1.87 ms per window); with the patch 0.03 ms.
- **`patch` decodes at 108.0 tok/s against 102.9 (`ref-1`), +4.9%.** One run each, and `ref-2` is missing, so drift is not excluded. The shorter
  wait is measured directly.
- **The table stays correct:** 0 mismatches in both checks.
- **The prompt kernel copy should stay off.** It stalled in one of three starts, and the two clean ones hint at little gain.

GPU time: 25 of 100 minutes. `HSA_ENABLE_SDMA=0` in every run. No GPU process is left running.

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

The kernel copy for expert swaps was on in all five runs.

## Where the swap wait is

| | `ref-1` | `patch` |
|---|---:|---:|
| Waiting for the copies, ms per round | 2.09 | 1.86 |
| **Residency table, ms per round** | **5.41** | **0.03** |
| Waiting for the copies, ms per window | 0.52 | 0.46 |
| **Residency table, ms per window** | **1.35** | **0.01** |
| Swap wait, ms per window | 1.87 | 0.47 |

**Report 0168's suspicion is confirmed.** The table was 72% of the wait and matches the 4 to 5 ms per round estimated there. What is left
is the copies themselves, close to `nv`'s 0.38 ms per window in report 0168.

## The two finished replays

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
- **Against the 4070 alone: open.** `nv` did not run. Report 0168 had it at 106.4, but differences this small are not compared across sessions.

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

- The second R9700 was idle throughout.
- **Events in `check`, `r1-check`, `ref-1`, `patch`:** no non-finite logits, stalls or kernel errors, and in the two replays no window failures or link errors.
- **Driver pauses in the warm-ups:** 4.3 s (`ref-1`) and 4.0 s (`patch`).

## Recommendation

1. **Decide first whether and how GPU runs resume** (the Human User).
2. **Keep `STRATA_MIXED_PROMPT_KERNEL_COPY` off** and leave it out of the next plan. The gain it hints at does not justify a stall.
3. **Take `STRATA_MIXED_RES_PATCH=1` forward.** Next plan: `ref`, `patch`, `nv`, `r1`, `r1` with the patch, `ref`. That settles the gain and where
   1+1 stands against the 4070 alone.
4. **Two stalls in two sessions deserve their own look.** Both came while a prompt was read, with a driver restore worker busy nearby.

## Files

- **Stall:** `out/handoff-0169/stall/` (engine and server log, system probe, kernel log, state of the cards); the run is in `replay-prompt/`.
- **Runs and tables:** `out/handoff-0169/replay-<run>/`; `analysis/compare.md`, `analysis/summary-0169.md`, `sys.md`, `replay-summary.md`; driver `drive.sh`, log `drive.log`.
- **Script (committed):** new `.ai/runs/0169-compare.py`. Its quick-bench part has not run on data yet.
