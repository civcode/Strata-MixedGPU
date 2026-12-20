# Report 0136

**The new default placed the front threads as intended in both serial 1+1 quick runs:** its main thread on logical CPU 16 and its 15 pool workers on 17–31; the HIP host remained on CPU 0 with workers 1–15. These are SMT siblings, not separate physical cores. The build and mixed-split CPU test passed. The vanilla-off comparison **failed** against its specified reference; all six differing files were already different in the 0131 build, and their resolved-off contents are identical to 0131's.

## Build and tests

Fresh clone `out/handoff-0136/mixed` at `f676d1edf`: CUDA 13.0 front (`sm_89`) and ROCm 10.1 HIP host (`gfx1201`, prefill MMQ on, MMQ off), Release, 28 build jobs. Both `strata` targets built. The first HIP configure could not find `hipConfig.cmake`; configuring again with `CMAKE_PREFIX_PATH=/opt/rocm/core-10.1` succeeded. CUDA `mixed_split_tests` passed (1/1, including the mock worker).

`check_off_is_vanilla.py` exited 1: 5 of 11 changed files match reference `5481f5cfb` with the option off. Differences: `include/strata/core/conversation_cache.hpp`, `src/core/conversation_cache_test.cpp`, `src/core/conversation_copy.hpp`, `src/core/conversation_copy_streams_test.cpp`, `src/core/verify.cpp`, and `src/program/generate.cpp`. Running the same check in the 0131 clone produced the same list. Comparing the resolved-off contents of each of these six files against 0131 found them identical. This establishes that this placement change did not introduce those differences relative to 0131; it does not make the vanilla-reference check pass. Logs are in `out/handoff-0136/`.

## Placement and runs

Configs `fl15-def` and `fl17-def` copy 0134's `fl15` and `fl17`, changing only the two executable paths to this build. No front placement options were supplied. In **each** run the host logged:

```text
mixed split: front host core sibling
mixed split: front pool cores 17,18,19,20,21,22,23,24,25,26,27,28,29,30,31, the SMT siblings of the host's
```

Both processes then logged the same placement in both runs:

```text
front: 15 pool workers on logical processors 17,18,19,20,21,22,23,24,25,26,27,28,29,30,31, the host thread on 16 (draining too) (--host-core sibling)
front: CPU workers on logical processors 17-31 (15 workers, your --pool-cores list, one per physical core; host on 16)
HIP host: 15 pool workers on logical processors 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15, the host thread on 0 (draining too) (--host-core first)
```

Each config had one fresh server, `bench_set.py --tool quick --bench "--runs 1 --long" --sysprobe --no-thp`; `--long` added 32K only. No agent sessions were run. Both used MTP, shared expert arena, resident KV 4096, simulated 16 GB on the R9700 (reserve 16550 MiB), and a 300 MiB reserve on the 4070, with the same model, pack, drafter, vision and suite assets as 0135 (`.ai/DATA.md`). Hardware: RTX 4070 Ti SUPER, one active and one idle R9700, Ryzen 9 9950X, 60.5 GiB RAM. Engine logs confirm MTP; both show `spec=6`, `mtp_max=4`, `lookup=3`. The server and engines were started sequentially by the detached transient user service via `bench_set.py`, with `HSA_ENABLE_SDMA=0` in the environment and each config, and the 40% PSI-full avg10 / 10-second cooperative watchdog. Both benchmark exits were 0, after-run checks normal, scoped kernel-error logs empty, and no watchdog stop occurred. Shutdown was cooperative.

## Quick benchmark

Prompt values are tok/s: 0134's median (min–max) of three prompt requests on one server; 0135 and 0136 each one prompt per length on one fresh server. Chat is median of nine vs three replies; agent decode median of 15 vs five follow-up turns. Ranges are request-level, not fresh-start ranges. Single checks do not establish a stable speed change.

| Metric | 0134 fl15 (range) | 0135 fl15-sep | 0136 fl15-def | 0134 fl17 (range) | 0135 fl17-sep | 0136 fl17-def |
|---|---:|---:|---:|---:|---:|---:|
| 4K prompt | 1655.3 (1589.7–1659.0) | 1659.9 | 1626.1 | 1721.9 (1543.2–1736.7) | 1578.9 | 1564.3 |
| 16K prompt | 2661.2 (2660.4–2667.1) | 2668.7 | 2690.6 | 2739.6 (2730.6–2759.3) | 2758.0 | 2763.5 |
| 32K prompt | 3140.4 (3130.3–3150.7) | 3093.2 | 3101.4 | 3292.0 (1953.2–3331.8) | 2940.0 | 3190.4 |
| Chat decode | 86.8 (77.6–120.4) | 89.7 | 89.6 | 70.1 (58.2–89.0) | 77.7 | 81.8 |
| Agent decode | 104.1 (46.8–119.1) | 89.8 | 86.7 | 82.3 (70.1–99.4) | 89.5 | 91.3 |

## Power, memory and events

System-probe averages cover startup and shutdown as well as workload. CPU utilisation is system-wide; CPU W is package power. GPU values are average / peak W: A active R9700, B idle R9700, N 4070. A sampled peak may exceed the nominal power cap because sampling and cap windows differ.

| Run | CPU % avg | CPU package W avg | A W avg/peak | B W avg/peak | N W avg/peak | RAM used MiB avg/peak | Min MemAvailable MiB | Swap peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fl15-def | 15.3 | 64.0 | 117.8 / 450 | 13.2 / 18 | 74.6 / 231.4 | 51289 / 57583 | 4359 | 1538 |
| fl17-def | 19.8 | 65.5 | 112.4 / 332 | 13.1 / 17 | 75.1 / 242.9 | 51682 / 57820 | 4122 | 1048 |

| Run | Driver pause lines / longest ms | Non-finite events | Window failures |
|---|---:|---:|---:|
| fl15-def | 2 / 544 | 0 | 0 |
| fl17-def | 5 / 1227 | 0 | 0 |

Pause lines are driver counters, not necessarily single continuous stalls. Evidence: `out/handoff-0136/runner.log`, `configs/`, `quick/` (engine, benchmark, system probe, after-run state and scoped kernel logs), `systems.md`, build and test logs. The runner is `.ai/runs/0136-runner.py`; earlier comparison evidence is in reports 0134–0135 and their `out/` folders.
