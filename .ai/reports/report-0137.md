# Report 0137

With four rather than 15 CPU pool workers, this one quick check's NVIDIA-only chat decode median fell **22.0%**, and its agent decode median fell **6.7%**. The corresponding 1+1 changes were **−0.9%** and **−4.0%**. Prompt changes were between −2.7% and +3.8%, except NVIDIA 32K was effectively unchanged. These are single fresh-server checks, not a three-start benchmark; they show a lead, not a dependable estimate of CPU sensitivity or performance on another processor. Reducing the worker count on the same strong CPU is not equivalent to testing a weaker CPU.

**Important qualification:** in 1+1 the host's `--pool-workers 4` also reached the CUDA front: it logged four workers, not 15. The requested source-config change was made only on the host's own options, but it does not isolate a host-only worker-count change. The front had all 7,680 of its experts resident in these runs; that fact alone does not establish that its CPU pool did no work.

## Build and checks

Fresh clone `out/handoff-0137/mixed` at `40c59847e`: CUDA 13.0 front (`sm_89`) and ROCm 10.1 HIP host (`gfx1201`, prefill MMQ on, MMQ off), Release, 28 build jobs. Both `strata` targets built. `mixed_split_tests` passed (1/1). `check_off_is_vanilla.py` passed: **11 of 11** changed files match with mixed split off, against the carried-divergence reference plus the three backports. For that check the tool created and removed its temporary reference worktree; it did not alter the working checkout.

## Setup and worker placement

The four configs copy 0133's `nv-fair` and 0134's `fl15`, with engine paths changed to this build. The `-w4` copies additionally set the engine's own `--pool-workers 4`; other source options match their corresponding full-pool config. The NVIDIA-only server used CUDA; 1+1 used the HIP host and CUDA front. Model `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, and `bench-suite` are in `.ai/DATA.md`. Hardware: RTX 4070 Ti SUPER, two R9700s (one active in 1+1), Ryzen 9 9950X, 60.5 GiB RAM. Both use CPU vision; 1+1's host reserve of 16550 MiB simulates 16 GB and the NVIDIA reserve is 300 MiB.

The engines reported MTP, `spec=6`, `mtp_max=4`, `lookup=3`. NVIDIA alone reported 5,499 expert slots and 32,768 resident KV; 1+1 reported 5,947 host slots, 7,680 front slots, and 4,096 resident KV. Startup placement lines, logical CPUs (main thread shown separately):

| Run / process | Workers and CPUs | Main CPU |
|---|---|---:|
| nv | 15 on 1–15 | 0 |
| 1+1 HIP host | 15 on 1–15 | 0 |
| 1+1 CUDA front | 15 on 17–31 | 16 |
| nv-w4 | 4 on 1–4 | 0 |
| 1+1-w4 HIP host | 4 on 1–4 | 0 |
| 1+1-w4 CUDA front | 4 on 17–20 | 16 |

The front and host CPUs are SMT siblings and share physical cores. The mixed host logged its default front pool list as 17–31 in both runs; the four-worker front actually selected 17–20. See each `engine.log` for the complete startup lines.

Runs were ordered `nv`, `1+1`, `nv-w4`, `1+1-w4`, one fresh server each. Each was a detached `bench_set.py --tool quick --bench "--runs 1 --long" --sysprobe --no-thp` run in a separate transient user service, with `HSA_ENABLE_SDMA=0` in the service environment and each config, and the 40% PSI-full avg10 / 10-second cooperative watchdog. `--long` added 32K only. All four benchmark exits were 0; after-run checks were normal, scoped kernel-error logs empty, and no watchdog stop occurred. Shutdown was cooperative. The watchdog cannot guarantee protection from sudden OOM.

## Quick benchmark

Prompt values are tok/s from one request per length. Chat decode is the median of three replies; agent decode is the median of five follow-up turns. Changes are `(four workers / full pool − 1) × 100`. Request-level ranges below are not fresh-start spreads.

| Metric | nv, 15 workers | nv-w4 | Change | 1+1, 15 workers | 1+1-w4 | Change |
|---|---:|---:|---:|---:|---:|---:|
| 4K prompt | 646.1 | 663.1 | +2.6% | 1597.7 | 1658.6 | +3.8% |
| 16K prompt | 2205.3 | 2190.8 | −0.7% | 2698.1 | 2624.7 | −2.7% |
| 32K prompt | 2218.6 | 2218.2 | −0.02% | 3091.7 | 3191.1 | +3.2% |
| Chat decode | 72.4 (71.9–89.3) | 56.5 (55.8–60.9) | −22.0% | 85.9 (85.2–126.5) | 85.1 (74.2–102.3) | −0.9% |
| Agent decode | 97.2 (86.2–115.8) | 90.7 (69.5–112.5) | −6.7% | 93.0 (63.4–106.2) | 89.3 (85.8–100.0) | −4.0% |

## Expert hit rate, power and events

Hit rate is `sum(hit_rate × engine_generated) / sum(engine_generated)` over the saved server `/metrics` request history, including warmup and the quick suite, for rows with a hit rate and positive `engine_generated`. Each run had 12 such rows, all rows in the saved history. Rates are rounded server-reported per-request hit rates weighted by generated tokens, **not** a direct count of all expert uses, and these synthetic quick workloads differ from 0133's live-agent trajectories.

| Run | Weighted expert hit rate | Weighted generated tokens | CPU % avg | CPU package W avg | A W avg/peak | B W avg/peak | N W avg/peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| nv | 74.15% | 623 | 14.9 | 62.1 | 11.2 / 19 | 12.8 / 17 | 112.4 / 245.7 |
| 1+1 | 88.87% | 615 | 14.9 | 63.5 | 120.4 / 473 | 13.0 / 17 | 70.3 / 225.4 |
| nv-w4 | 73.47% | 597 | 8.6 | 54.2 | 11.9 / 20 | 12.8 / 17 | 108.0 / 240.9 |
| 1+1-w4 | 90.57% | 695 | 9.1 | 56.7 | 124.7 / 401 | 13.1 / 17 | 70.4 / 228.3 |

A and B are the first and second R9700; N is the 4070. A is active in 1+1; both AMD cards are idle in NVIDIA-only runs, and B is idle throughout. Probe averages include startup and shutdown. CPU % is system-wide; CPU W is package power. Sampled power peaks can exceed the nominal cap because sampling and cap windows differ. Minimum sampled MemAvailable MiB was 6592 / 4500 / 6476 / 4170, and peak swap MiB 1029 / 1633 / 1100 / 1100, in run order.

| Run | Driver pause lines / longest ms | Non-finite events | Window failures |
|---|---:|---:|---:|
| nv | 0 / 0 | 0 | 0 |
| 1+1 | 3 / 3235 | 0 | 0 |
| nv-w4 | 0 / 0 | 0 | 0 |
| 1+1-w4 | 1 / 285 | 0 | 0 |

Pause lines are driver counters, not necessarily single continuous stalls. Evidence: `out/handoff-0137/runner.log`, `configs/`, `quick/` (engine logs, saved request histories, benchmark results, system probes, after-run states and scoped kernel logs), `systems.md`, build and test logs. The runner is `.ai/runs/0137-runner.py`.
