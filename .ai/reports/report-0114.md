# Report 0114

**Completed.** On the NVIDIA RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700 machine, all five sequential rounds reached their 60-minute switch time limit; all five after-run checks were normal. Three SDMA-on rounds showed no scoped kernel errors, GPU pauses or non-finite logits. This is evidence for these runs, not proof that SDMA-on is safe: peak swap was 934–1,051 MiB in those rounds, much less than the roughly 8 GiB reported for the original crash.

The set ran from 2026-12-17 23:43:50 to 2026-12-18 05:02:32 local time, using the 0109 configs/builds and the plan in `.ai/runs/park-0114.json`. The prescribed pre-run check was normal. `test_park_rounds.py`: 4 passed; `test_park_stress.py`: 8 passed, with unclosed-socket ResourceWarnings. The three SDMA-on rounds used the exception in `.ai/PROJECT.md`; all other processes used SDMA off.

| Round | SDMA | Requests | Restores / switches | Trims | Errors | Non-finite | GPU pauses (max ms) | Swap peak MiB | Min available MiB | Outcome | After-run |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|
| 1 | off | 2409 | 2339 / 2365 | 11 | 14 | 0 | 0 (0) | 1847 | 2525 | time limit | normal |
| 2 | on | 2439 | 2367 / 2395 | 12 | 15 | 0 | 0 (0) | 934 | 2317 | time limit | normal |
| 3 | on | 2451 | 2380 / 2407 | 12 | 15 | 0 | 0 (0) | 946 | 2371 | time limit | normal |
| 4 | on | 2439 | 2367 / 2395 | 12 | 15 | 0 | 0 (0) | 1051 | 2459 | time limit | normal |
| 5 | off | 2434 | 2364 / 2390 | 11 | 14 | 0 | 0 (0) | 1157 | 2389 | time limit | normal |

**Request errors:** every error was HTTP 400. The server log for round 2 reports requests exceeding the 262,144-token context window; the trimming change did not eliminate this problem. Errors occurred on conversation A with successful B requests interleaved, so the global three-consecutive-failures stop did not trigger. The runs therefore contain failed requests despite their normal after-run checks; do not describe them as error-free.

**Kernel and warnings:** each round's `kernel.log` was empty; no scoped kernel errors were recorded. One `workqueue` CPU-hog warning occurred during round 2, at 2026-12-18 01:51:27: `kfd_process_wq_release [amdgpu] hogged CPU for >10000us 7 times`. No such warning was found in the other round intervals. After completion, no runner, stress process, engine or server remained (the process search matched only its own checking shell).

Full status, summaries, request rows, server logs, and the warning excerpt are in `out/handoff-0114/`. No source code was changed.
