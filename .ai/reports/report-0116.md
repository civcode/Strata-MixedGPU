# Report 0116

**Completed with one failed request and one failed sanity check.** Both quick benchmarks and all seven standard reports were produced; all nine after-run checks were normal. On this machine, the simulated 16 GB mixed configuration was slower than the simulated 16 GB R9700 alone for every measured quick prompt size (median −17% to −27%); both decode ranges overlap. The earlier 32 GB results in report 0110 showed the opposite for long prompts. These are one fresh server start per configuration, not alternating repeated starts; request ranges are descriptive, not confidence intervals.

Hardware: RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700, HIP-only or mixed as named. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` and generated `bench-suite` in `.ai/DATA.md`. The 16 GB simulation reserves 17,000 MiB on the AMD host; the physical card remains 32 GB and a real 16 GB system's setup may differ. The server recognized this limit and reduced the **effective** resident K/V from the config's 32,768 to **4,096 tokens** in both 16 GB configurations; it reported that more is read from RAM and SSD. The NVIDIA front reserve remained 300 MiB. All configs set SDMA off and MTP; engine logs show the MTP draft layer loaded. Quick reports also identify MTP.

## Quick checks

Tok/s, median (min–max). Five prompt repetitions, 15 chat responses and 25 agent follow-up turns per row. The 32 GB rows are copied from report 0110 (2026-12-17), not a same-session baseline.

| Configuration | 4K | 16K | 32K | 64K | 128K | Chat | Agent |
|---|---|---|---|---|---|---|---|
| R9700 simulated 16 GB | 1392.8 (1390.0–1393.9) | 2757.1 (2743.7–2757.7) | 2731.3 (2714.6–2737.1) | 2790.8 (2787.6–2801.8) | 2748.7 (2748.2–2759.4) | 81.4 (77.0–105.9) | 87.3 (71.5–101.5) |
| NVIDIA + R9700 simulated 16 GB | 1159.8 (963.9–1175.6) | 2005.6 (2003.7–2011.2) | 1986.8 (1946.0–1991.6) | 2057.2 (2050.1–2066.0) | 2001.1 (1919.8–2017.8) | 77.4 (53.0–97.0) | 84.5 (65.1–104.3) |
| R9700 32 GB, report 0110 | 2005.9 (1945.8–2010.5) | 3068.4 (3042.6–3072.2) | 3059.4 (3048.4–3066.3) | 3144.4 (3130.2–3152.5) | 3080.5 (3061.2–3103.5) | 95.8 (84.0–137.4) | 98.2 (83.0–108.9) |
| NVIDIA + R9700 32 GB, report 0110 | 2107.5 (1880.1–2130.2) | 3272.6 (3224.4–3284.9) | 3276.3 (3096.3–3284.0) | 3508.1 (3498.2–3523.0) | 3391.0 (3379.8–3420.6) | 100.7 (81.1–142.5) | 105.5 (86.4–122.3) |

Mixed vs AMD alone, simulated 16 GB: −16.7%, −27.3%, −27.3%, −26.3%, −27.2% for 4K through 128K, with prompt ranges apart. Decode ranges overlap: no measurable difference by the handoff's criterion. In report 0110's 32 GB runs, corresponding median prompt differences were +5.1%, +6.7%, +7.1%, +11.6%, +10.1%; the 4K ranges overlapped, but 16K–128K were apart. The cross-day comparison does not isolate a causal mechanism.

## Standard protocol

Thinking on, temperature 1, three requests per performance case, one server start per configuration. Table gives prompt tok/s, short decode tok/s and first-token seconds; values are medians. Short decode on the 32 GB R9700 has only two samples because the first request failed. Full ranges, caps and first-answer times are in the individual reports.

| Configuration | 4K prompt | 16K prompt | Short decode | TTFT short / 4K / 16K (s) | Sanity |
|---|---:|---:|---:|---|---|
| 2x R9700 | 2882.4 | 4031.5 | 105.1 | 0.29 / 1.44 / 4.09 | 12/12 |
| NVIDIA + 2x R9700 | 2552.4 | 3794.3 | 115.9 | 0.32 / 1.62 / 4.34 | 11/12 |
| R9700 32 GB | 2043.8 | 3116.1 | 102.6 (n=2) | 0.32 / 2.03 / 5.29 | 12/12 |
| NVIDIA + R9700 32 GB | 2140.7 | 3263.0 | 98.9 | 0.40 / 1.93 / 5.05 | 12/12 |
| R9700 simulated 16 GB | 1404.3 | 2762.4 | 90.9 | 0.44 / 2.94 / 5.96 | 12/12 |
| NVIDIA + R9700 simulated 16 GB | 1156.7 | 2024.7 | 87.4 | 0.95 / 3.56 / 8.12 | 12/12 |
| NVIDIA only | 669.7 | 2202.0 | 95.1 | 0.72 / 6.13 / 7.47 | 12/12 |

The 1+2 mixed run failed sanity T2: expected one structured tool call, got none. Many performance requests reached the protocol's 512-token cap; their total times are to the cap, not necessarily to a finished answer. For the standard 32 GB R9700, `performance-short-r1` failed: the server reported 302 seconds without engine output and restarted the engine; remaining requests completed. The server log reports the engine exited **−9** after its internal silence watchdog ended it: this was an automatic server action, not an agent-issued kill, and did not follow the project's cooperative-stop requirement. The same run's engine log reports a 120,717 ms driver pause between requests and 1,356 ms during a request, followed by a failed restart (`cudaMemcpy failed for output_hc_down.weight`) and a subsequent successful restart. The run is not an uninterrupted single-engine measurement. No retry was run.

## Execution and safety

Both sets were dry-run first; config copies were checked for host reserve 17,000, front reserve 300 and SDMA off. Nine `bench_set.py` after-run checks returned normal and their scoped kernel logs are empty. Journal warnings: `kfd_process_wq_release` at 09:48:40 during standard R9700 and `svm_range_restore_work` at 09:54:02 during standard simulated-16GB R9700. GPU-pause warnings also appear in several engine logs; notably the 32 GB R9700 pause above. No engine/server remained at completion. A normal after-run check does not erase the request failure or the server's forced kill.

The runner previously left engine `cwd` and `log` pointing into `out/handoff-0109/`, contrary to the handoff's requirement to leave that archive unchanged. `mixed_split/tools/bench_set.py` now redirects both into a per-run directory under the current set; engine paths and other options remain as supplied. The `test_after_run.py` (10) and `test_bench_facts_mixed.py` (4) stub tests passed. Standard HIP-only, mixed and CUDA reports listed the selected cards correctly. Raw summaries, configs, logs and all nine results are under `out/handoff-0116/`.
