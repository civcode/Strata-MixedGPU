# Report 0135

**Moving the front's threads to sibling logical CPUs improved the observed 17-layer pi writing rates:** effective 35/65 was 100.4 tok/s versus 82.6 (79.2–83.2) in report 0134, +21.5% versus its median and above its three-run range. This is **one 10-minute session against three 15-minute sessions from another session**, with different live trajectories; it is a useful lead, not a three-pair benchmark or proof of the cause. The separated fl15 session was 105.8 versus 103.8 (102.7–103.9), +1.9%, also just above the earlier range.

## Placement and setup

The CPU has 16 physical cores / 32 logical CPUs; logical 0 and 16 are siblings, as are 1/17 through 15/31. In both report 0134's `fl15` and `fl17`, **both processes** logged their host thread on CPU 0 and 15 pool workers on CPUs 1–15 (`--host-core first`). In every new quick and pi run, the CUDA front logged its host thread on CPU 16 (`--host-core sibling`) and its pool on CPUs 17–31 (`--pool-cores 17-31`); the HIP host still logged CPU 0 and workers 1–15. These are separate **logical** CPUs but share physical cores and other SMT resources. No affinity-failure line was found.

Configs `out/handoff-0135/configs/fl15-sep.json` and `fl17-sep.json` copy 0134's `fl15` and `fl17`, respectively, adding only `--front-arg --host-core --front-arg sibling --front-arg --pool-cores --front-arg 17-31`. The same 0131 HIP/CUDA engines and CPU-vision config were used on an RTX 4070 Ti SUPER + one R9700 (second R9700 idle), Ryzen 9 9950X, 60.5 GiB RAM. Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite` in `.ai/DATA.md`. The R9700 simulated 16 GB with host reserve 16550 MiB, the 4070 reserve was 300 MiB. All four engine records report MTP, `spec=6`, `mtp_max=4`, `lookup=3`, resident KV 4096 and prompt cap 16384; host expert slots were 5947 / 5888 for fl15 / fl17.

Each config had one fresh quick server and one fresh pi server. The quick command used `--runs 1 --long`: **`--long` was added to the handoff's `--runs 1` command to obtain its requested 32K result**; no 64K or 128K test ran. Both pi sessions reached their 10-minute limit. All runs used the detached transient user service, `bench_set.py --no-thp --sysprobe`, `HSA_ENABLE_SDMA=0` in configs and environment, cooperative stops, and the 40% PSI-full avg10 / 10-second watchdog. All after-run checks were normal, scoped kernel-error logs empty, and no benchmark/GPU process remained. The two copied `pi-agent` folders were deleted after the runs; results remain. No watchdog stop occurred.

## Quick benchmark

Prompt values are tok/s: 0134's median (min–max) of three prompt requests on one server, versus one new prompt per length. Chat is median of nine vs three replies; agent decode is median of 15 vs five follow-up turns. “Outside” means the single new value lies outside the 0134 range, **not** that two three-run spreads are apart. Chat and agent ranges are request-level, not fresh-start ranges.

| Metric | 0134 fl15 (range) | fl15-sep | vs fl15 range | 0134 fl17 (range) | fl17-sep | vs fl17 range |
|---|---:|---:|---|---:|---:|---|
| 4K prompt | 1655.3 (1589.7–1659.0) | 1659.9 | above | 1721.9 (1543.2–1736.7) | 1578.9 | inside |
| 16K prompt | 2661.2 (2660.4–2667.1) | 2668.7 | above | 2739.6 (2730.6–2759.3) | 2758.0 | inside |
| 32K prompt | 3140.4 (3130.3–3150.7) | 3093.2 | below | 3292.0 (1953.2–3331.8) | 2940.0 | inside |
| Chat decode | 86.8 (77.6–120.4) | 89.7 | inside | 70.1 (58.2–89.0) | 77.7 | inside |
| Agent decode | 104.1 (46.8–119.1) | 89.8 | inside | 82.3 (70.1–99.4) | 89.5 | inside |

The 0134 fl15 4K and 16K upper bounds are exceeded by only 0.9 and 1.6 tok/s. These one-start quick observations are not evidence of a stable prompt-speed change.

## Live pi

Thinking and tool rates exclude zero-token intervals; effective is `0.35 × thinking + 0.65 × tool` with each phase's sampled stalls included, a **time** mix. The new runs had zero sampled within-phase stalled seconds. 0134 fl15-2 spent about seven minutes in a stuck generated filesystem search before intervention; 0134's 35/65 calculation excludes that idle tool time. The differing session lengths, prompts and live trajectories limit the comparison.

| Variant | Thinking tok/s | Tool-call tok/s | Effective 35/65 tok/s |
|---|---:|---:|---:|
| 0134 fl15, three runs | 84.4 (83.0–85.9) | 113.6 (112.5–115.3) | 103.8 (102.7–103.9) |
| fl15-sep, one run | **87.6**, +3.8%, above range | **115.6**, +1.8%, above range | **105.8**, +1.9%, above range |
| 0134 fl17, three runs | 70.0 (66.2–71.1) | 89.7 (86.5–89.9) | 82.6 (79.2–83.2) |
| fl17-sep, one run | **83.5**, +19.3%, above range | **109.5**, +22.1%, above range | **100.4**, +21.5%, above range |

The 17-layer single-run gain lies well beyond the earlier spread, unlike a difference inside a spread, but repeat/alternate before treating its magnitude as established. It is consistent with the shared logical CPUs contributing to the earlier slowdown; it does not isolate affinity from run-to-run and workload differences.

## Power, RAM and run events

System-probe averages cover startup and shutdown as well as workload; CPU power is the package, not the whole host. A is the active R9700, B the idle R9700, N the 4070. Per-card values are average / peak watts. GPU J/token includes all sampled cards, including B, divided by completed generated tokens; CPU-inclusive adds package energy. Quick runs have no pi token history, so J/token is unavailable. Peaks may exceed the nominal power cap because sampling and cap windows differ.

| Run | CPU % avg | CPU package W avg | A W avg/peak | B W avg/peak | N W avg/peak | RAM used MiB avg/peak | Swap peak MiB | GPU / GPU+CPU J/token |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| quick fl15-sep | 15.4 | 63.5 | 119.9 / 398 | 13.0 / 17 | 71.9 / 231.2 | 51537 / 57636 | 1109 | — |
| quick fl17-sep | 20.0 | 66.6 | 113.6 / 378 | 13.0 / 16 | 76.2 / 242.6 | 50983 / 57814 | 1110 | — |
| pi fl15-sep | 45.7 | 94.6 | 226.9 / 435 | 13.0 / 19 | 68.6 / 217.0 | 55880 / 56976 | 1110 | 3.495 / 4.564 |
| pi fl17-sep | 67.6 | 99.3 | 204.7 / 384 | 13.1 / 20 | 71.8 / 241.3 | 56041 / 57182 | 1107 | 3.435 / 4.615 |

Minimum sampled `MemAvailable` was 4306 / 4128 MiB in the fl15 / fl17 quick runs and 4966 / 4760 MiB in their pi runs. For context, 0134's fl17 pi sessions averaged 46.7%, 46.7% and 46.9% system CPU utilisation, versus 67.6% here; package power there was 94.8 / 92.6 / 92.2 W versus 99.3 W here. System-wide utilisation is not process-exclusive.

| Run | Driver pause lines / longest ms | Non-finite events | Window failures |
|---|---:|---:|---:|
| quick fl15-sep | 3 / 785 | 0 | 0 |
| quick fl17-sep | 2 / 3347 | 0 | 0 |
| pi fl15-sep | 11 / 3733 | 0 | 0 |
| pi fl17-sep | 2 / 3565 | 0 | 0 |

Pause lines are driver counters, not necessarily single continuous stalls. No pi error or aborted reply was found in the JSONL records. Evidence: `out/handoff-0135/runner.log`, `configs/`, `quick/`, `pi/`, `phases.md`, `systems.md` and the scoped kernel logs; baseline evidence is `out/handoff-0134/` and `.ai/reports/report-0134.md`.
