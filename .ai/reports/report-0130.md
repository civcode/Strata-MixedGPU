# Report 0130

**All four sessions reached the 15-minute limit without a reported verify failure; the cause of the 0129 failures remains unconfirmed.** The shared-arena runs still had long driver-pause readings, including 37.5 s in one request. The mmap runs also paused, but their largest reported pauses were 11.0 s and 6.5 s. These two pairs do not prove mmap prevents long pauses or that the raised window limit saved a window.

## Report 0129: two minutes before the errors

Times are local CET on 2026-12-19, from the 250 ms phase sampler. The engine's request and pause lines have no individual timestamps. A pause line follows the request it describes; its counter can cover accumulated driver paused time and cannot be placed more precisely inside that request from these logs. A missing pause line does not prove no pause. The final sampler transition to idle is used as the error time, within its sampling resolution.

**Original `1+2-stage0-2`, error ~10:51:56.** At 10:49:56 the prompt-100959 request was writing a tool call. At 10:50:05 prompt 103401 started (540 generated); 10:50:08 prompt 104003 (2550); 10:50:26 prompt 106611 (602); 10:50:31 prompt 107277 (1218); 10:50:44 prompt 108559 (3512); 10:51:09 prompt 112129 (3494). The engine logged 364 ms for the 100959 request, 279 ms for 107277, 266 ms for 108559 and 3864 ms for 112129. At 10:51:32 the next request began reading prompt 115682; its display remained at 115677 tokens at 2, 12 and 22 seconds. The engine said the replaced reply was not parked, being 3498 tokens past checkpoint 112124, then `verify: the window never finished; its GPU waits were released and the GPU finished (#267)`. The request returned zero generated tokens in 24 s. The request prior to failure finished; the last pause line does not establish that the driver pause caused the subsequent failure.

**Retry `1+2-stage0-1`, error ~12:33:08.** At 12:31:08 prompt 79032 was generating (2698 tokens); at 12:31:23 prompt 81769 began (4065 tokens); at 12:31:51 prompt 85872 began (941); at 12:31:57 prompt 86856 began (665); at 12:32:01 prompt 87571 began a write tool call. The preceding prompt 77108 completed around 12:31:07, after which the engine reported 34167 ms of GPU driver paused time during that request. It also reported 1120 ms after prompt 81769. On the final request the server reported 2775 tokens at 31, 41, 51 and 61 s, then `verify: the window never finished; its GPU waits were released but the GPU did not finish within 5 s (#267)`; the request ended with 2775 tokens in 67 s. The 34167 ms counter line preceded several successful requests and is not proof of the cause of the last failure.

Evidence: `out/handoff-0129/{runs,retry/runs}/results/`, their `run-state/*/engine.log`, and phase JSONL. Pi exited 0 in both failures, as noted in report 0129. Both after-run checks were normal.

## Vanilla cache and non-finite changes

Static history inspection only: report 0125's v0.2.34 checkout is `eb6613fa6`; compare `c77572806`, following the 0.2.16 source layout move. These are relevant changes, not a proof of the root cause of the Human User's event:

- `4df219b15` (#5847): checkpoint copies retain prefill-pipeline plans.
- `be8f4d1f3` (#5848): splitting per-stage checkpoints retains the device tag. This directly changes layer-split checkpoint metadata and could matter to a restore; it does not demonstrate that it caused the observed non-finite logits.
- `b683a5f03` (#6011): discard stale per-stage partial checkpoints at the end of prompt reading, before a later park counts their RAM.
- `b6ce9d479` (#6075): serialize ownership of the asynchronous checkpoint staging buffer, preventing overlapping use; applies to `STRATA_CKPT_ASYNC`.
- `4c3470aa8`, `96edb9337`, `a1b7cd186` (#5697, #2253): refuse impossible parks before eviction and bound eviction under RAM pressure.
- `02deda130`, `577e1287a`, `69857af16`, `64dde763c` (#5697, #5835, #6034): add per-process SSD spill storage, restore evicted conversations and write in the background. `f87121058` (#6833) drops superseded snapshots rather than spilling them.
- `fe686835d`, `ed76fe5b0` (#5862): opt-in rewind-keep skips a park when the conversation remains live, including a layer split. `2b6417bef` documents this.
- `4f7843fa5` (#4384) improves K/V estimate diagnostics; `f56ef6fe9` (#6081) counts refused parks; `a73ef2419` (#3337, #3047) clears server cache figures after engine recovery.
- `26aee8ce4`, `7d25cb9b1`, `03c230a3e`, `0fcfa45a6` (#879, #3287) make the non-finite guard work and report correctly on Metal and optimize its host scan. `a1c56f544`, `3e7524e16`, `82e0d2d46` address Metal-specific sources of non-finites. These are not fixes demonstrated on this mixed CUDA/HIP setup.
- `f830a0001` (#5160) classifies a GPU-stopped-waiting engine line as fatal, like #267. The vanilla verifier still contains 20,000 ms window checks. The #879 guard, #3465 full-prompt retry, and #267 timeout were already present at `c77572806`; `894f133b7` (#3465) is an ancestor, not a new v0.2.34 change.

The Human User's one event followed restoration of 106783 tokens and the retry reread the prompt. That sequence is consistent with the pre-existing non-finite recovery, but cannot distinguish bad restored state from a non-finite produced afterward. The checkpoint-copy and device-tag fixes warrant investigation, not attribution. Other changes above affect eligibility, storage or other backends; this inspection did not establish the user's exact code path or reproduce the event.

## Build and runs

Fresh clone `out/handoff-0130/mixed` at `fb45a859a`: direct CMake/Ninja builds of CUDA front (`sm_89`) and HIP host (`gfx1201`), using the 0127 compiler paths, options and 28 jobs, succeeded. Unlike 0127's setup-driven build, these directly built the two `strata` targets; the existing 0127 vision executables and data are reused. Build log: `out/handoff-0130/build.log`.

The first service startup reached ready but did not start pi because the service PATH omitted pi. The server and engines stopped cooperatively; the after-run check was normal. Evidence is preserved in `out/handoff-0130/startup-attempt/` and `startup-runner.log`. This was a startup failure, not a pi session; the service PATH was corrected before the four planned sessions.

Test machine: RTX 4070 Ti SUPER + two Radeon AI PRO R9700, Ryzen 9 9950X, 60.5 GiB RAM. As in 0129, live pi worked on separate copies of the same project and prompt, with 15 minutes per session. The 0129 config changed only the two engine paths and added `STRATA_WINDOW_WAIT_MS=120000`; the mmap runs additionally used `--mmap-experts`. `HSA_ENABLE_SDMA=0` was in the environment and all config copies. The separate user service used `--no-thp`, the 0129 memory-pressure watchdog and cooperative stopping. The watchdog is not protection against every possible OS OOM kill.

| Run | Pi minutes / ending | Driver pause lines: count / longest / total ms | Thinking / tool tok/s |
|---|---|---|---|
| arena-1 | 15.01, time limit | 13 / 13,893 / 35,489 | 97.9 / 152.2 |
| mmap-1 | 15.01, time limit | 7 / 10,980 / 19,172 | 92.0 / 149.9 |
| arena-2 | 15.01, time limit | 17 / 37,546 / 67,344 | 104.2 / 153.1 |
| mmap-2 | 15.01, time limit | 26 / 6,452 / 33,068 | 96.6 / 152.9 |

Each pi was stopped cooperatively at the limit, disconnecting its current request; server shutdown was clean. Including loading and shutdown, the four runs took 15.6, 15.7, 15.7 and 15.7 minutes respectively. All four after-run checks were normal and the scoped kernel error logs were empty. No benchmark or GPU engine process remained. No `#267` or non-finite error was found in the engine logs. The writing rates exclude within-phase stalled intervals; live agent trajectories and prompt lengths differ, so these are not identical-workload comparisons. The two arena thinking rates were higher than the two mmap rates in these runs; tool-call rates were close and overlap. Two observations per variant are not enough to establish a general speed difference.

The 37,546 ms pause line in arena-2 was followed by successful requests and the session reached the limit. **No log establishes that one verify window waited over 20 s and then finished.** The driver counter is not a measurement of one window's wait or necessarily one continuous pause; no successful >20 s window-wait line was observed. Thus the results do not prove the longer limit was exercised or prevented a timeout. The code's timeout paths log when the adaptive gate times out, not an unconditional record of every successful window's wait.

### Pause probe

Positive KFD counter increments in milliseconds, including startup and vision, as reported by `pause_probe.py report`. The maximum is the largest one-sample process increment; updates may arrive late and can exceed the sampling interval. Sums over processes are not elapsed wall time and may overlap. The NVIDIA front stage does not have an AMD KFD counter here.

| Run | HIP host PID: ms | Vision PID: ms | Sum ms | Largest jump ms (PID) |
|---|---|---|---|---|
| arena-1 | 2732860: 72,361 | 2732833: 18,870 | 91,231 | 12,607 (2732860) |
| mmap-1 | 2755131: 19,323 | 2755109: 4,587 | 23,910 | 5,958 (2755131) |
| arena-2 | 2776805: 117,713 | 2776778: 18,404 | 136,117 | 37,310 (2776805) |
| mmap-2 | 2799385: 36,574 | 2798374: 5,177 | 41,751 | 3,032 (2799385) |

Mmap had lower sampled KFD totals than arena in both pairs, but pauses remained; startup, changing memory state, sampling and the differing live trajectories limit the comparison. Linux migration counters are system-wide; coincident changes do not prove causation. See `out/handoff-0130/pauses.md` and the four probe JSONL files for the samples; `out/handoff-0130/phases.md` has the phase report.

### Arena registration

In **both** arena sessions the front stage's 15-layer range logged `15 ranges registered (10962 MiB)` with `29964 MiB of holes`; the host's 33-layer range logged `33 ranges registered (29962 MiB)` with `10964 MiB of holes`. Both lines said `mlock failed (raise ulimit -l)` and `pin by need`, with the shared memfd pack hash checked. The attempted locking of holes therefore did not succeed. The front range is layers 0–14 and the host range 15–47; these are per-stage registrations, not individual physical-GPU registration counts.

Evidence: `out/handoff-0130/runner.log`, `runs/summary.md`, four `runs/results/` directories, `runs/run-state/` engine logs, config copies, probe and phase reports, per-run check states and kernel logs. The output directory is local and is not included in this report commit.
