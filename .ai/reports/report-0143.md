# Report 0143

**Tier 1 — Done.** The pipelined commit's wait is gone: the PlCommit link call fell from 0.78 / 0.97 ms (c3 / forced miss, report 0142) to **0.054 / 0.056 ms** a window. With every guess forced wrong, c3 is no longer measurably slower than serial: −2.1% chat and −0.9% agent decode, with overlapping ranges, across three untraced starts each. In report 0142 it was −8.5% agent decode, with the ranges apart. c3's own decode gain (agent +8.2%) is not established, because its range overlaps serial's by 0.7 tok/s. Branch `feat/pipelined-1plus1`: merge of `release/mixed-split-preview` `3da7e46cc` and the change `ac241337c`.

## What the commit waited for, and the change

The front's `PlCommit` handler began with `runner.settle()`, which waits for the pool runner to service the front window to its end. In c3 the host sends A's commit right before B's `PlRun`, once HIP's A has launched. At that point the front's A window still had about 1 ms of its ~4.4 ms left on the 4070, and the commit waited that time out on the CPU. A snapshot copy, a stream sync and the link round trip were not the cause. The undo's wait was already 0.06 ms, and serial's commit was 0.09 ms.

Change (`generate.cpp`, inside `STRATA_MIXED_SPLIT`, recorded in `.ai/DIVERGENCE.md`):

- **Front:** `PlCommit` no longer settles the runner. It queues `pl_commit_async` on the pipelined stream behind the window graph and the window's snapshot event, as vanilla does locally. The next `PlRun`, `PlUndo` or session call still joins the runner and checks its error, so the undo and error paths are unchanged.
- **Host:** the speculative B, which sends the commit and then B's `PlRun`, now goes only after A's ready word is up. A's front window has then written its hand-off. Before that, the loop keeps pumping HIP instead of blocking in B's `PlRun`, which needs the same single runner. The ready word is cleared by `PlRun` before it is acknowledged, so the check cannot see the previous window's raise.

Design note (from reading the code, not checked with a race detector): with the ready word up, the runner thread may still be polling `done()` and `pl_finish` on the same verifier while the main thread queues the commit. They touch different fields: the runner uses the window-finish state, and the commit uses the commit words, `ss.ple_prev` and the stream. No test failed in 15 starts.

Builds: HIP (ROCm 10.1, gfx1201, `STRATA_PREFILL_MMQ=ON` as in 0142) and CUDA (13.0, sm_89). Mixed CPU CTest 2/2. `check_off_is_vanilla.py` 11/11 against the default reference (`8a1601f80` + three backports). `git diff --check` clean.

## Tokens (greedy replays, top-5 logprobs, `.ai/runs/0142-analyze.py`; tolerance 1.0 nat)

- **Same layout, serial decode forced (`STRATA_PIPELINE_SWITCH` pw=0; both runs at 6,103 HIP slots):** c3 is within tolerance on all nine probes. Four were exact, and the largest gap was 0.273 nat.
- **Against a `--pipeline-windows 0` start (5,947 HIP slots, against c3's 5,856):** default c3 was within tolerance on all nine probes, with a largest gap of 0.625 nat. Forced miss had three agent turns over tolerance: **1.095, 1.215 and 1.540** nat. In the exactness setting, c3 against serial-exact had a largest gap of 0.989 nat. The pw=0 control against serial-exact was itself at **1.256** nat on agent turn 0. As in 0142, the gaps beyond tolerance appear only between different slot layouts.

## Quick bench, untraced (`--runs 1 --long --think`, three fresh starts each, alternating S/C/F)

Median of the three starts' medians, with [range] and the change against serial. None of the ranges is apart from serial's.

| Mode | 4K | 16K | 32K | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| Serial | 1636.6 [1632.5–1660.5] | 2672.4 [2668.6–2677.2] | 3178.0 [3062.9–3184.5] | 97.2 [89.7–101.3] | 97.6 [87.8–103.7] |
| c3 | 1653.1 [1241.1–1660.1] +1.0% | 2670.9 [2657.5–2686.0] −0.1% | 3164.7 [3147.2–3168.6] −0.4% | 95.2 [93.4–98.6] −2.1% | 105.6 [103.0–113.5] **+8.2%** |
| Forced miss | 1653.4 [1652.6–1664.7] +1.0% | 2672.4 [2668.7–2677.9] 0.0% | 3156.1 [3073.5–3167.3] −0.7% | 95.2 [93.2–96.4] −2.1% | 96.7 [94.9–101.6] −0.9% |

c3's 1,241 tok/s at 4K came from one start that logged driver pauses.

## Traced split timing (chat and agent follow-up decode, window-weighted, ms; spans overlap, do not add)

| Mode | CUDA graph kept / undone | HIP graph | HIP wait for CUDA | Commit / undo link | Wall / window | Tokens / window | ms / token |
|---|---:|---:|---:|---:|---:|---:|---:|
| Serial | 4.26 / — | 14.90 | 4.19 | 0.091 / — | 23.05 | 2.20 | 10.47 |
| c3 | 4.47 / 4.51 | 16.33 | 3.28 | **0.054** / 0.084 | 22.42 | 2.27 | 9.88 |
| Forced miss | 4.60 / 4.53 | 16.10 | 4.51 | **0.056** / 0.083 | 24.36 | 2.38 | 10.22 |

The R9700's graph is still 1.2–1.4 ms longer than in serial, because the MTP chain runs beside it on the R9700. That is M1's subject. Traces: 436 guesses (150 accepted) for c3 and 483 guesses (all rejected) for forced miss. All guesses were submitted during the previous HIP verify. No HIP launch came before a guess's verdict, and no wrong front window was still running at its verdict.

## Safety and resources

15 GPU starts, sequential, in transient user services (`strata-0143-*`, `SendSIGKILL=no`). Each used `HSA_ENABLE_SDMA=0` in the environment and the config, `bench_set.py --no-thp`, the system probe, and the PSI-full 40% / 10 s cooperative watchdog. The watchdog never tripped. Every after-run check was `normal`, and no engine process remained. GPU time was about 17 minutes.

- **Errors:** no non-finite events, window timeouts or pipelined-decode errors.
- **Memory:** minimum MemAvailable was 3,884 MiB; swap was at most 990 MiB.
- **VRAM, peak AMD / NVIDIA:** serial 16,147 / 14,365 MiB, c3 and forced miss 16,069 / 14,549 MiB.
- **Expert slots, R9700:** 5,947 serial, 5,856 c3, 6,103 / 6,191 in the exactness runs; the 4070 held 7,680.
- **Driver pause lines** (count / longest ms):

  | Start | Pause lines |
  |---|---|
  | serial | 7 / 2,237 |
  | serial-r2 | 2 / 1,344 |
  | serial-r3 | 5 / 1,191 |
  | pipe | 2 / 3,853 |
  | pipe-r2 | 5 / 2,400 |
  | pipe-r3 | 3 / 1,899 |
  | force | 5 / 1,221 |
  | force-r2, force-r3 | none |
  | traced runs | none |
  | serial-exact | 7 / 5,219 |
  | pipe-exact | 1 / 148 |
  | fallback-exact | 5 / 4,633 |

Configs are 0142's, with paths pointing to this turn's builds. Outputs are in `out/handoff-0143/`: `analysis.txt`, `token-trace.txt`, per-run logs, configs and traces. Summary script: `.ai/runs/0143-summary.py`. No pi sessions.
