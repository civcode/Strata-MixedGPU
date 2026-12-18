# Report 0122

**Completed.** Limiting the CUDA front's arena registration to at most 1 GiB reduced the observed aggregate KFD counter increments in all three alternating pairs: default pin 130.9 / 90.1 / 72.8 seconds versus capped 7.9 / 6.0 / 27.4 seconds. Across runs, pause intervals with failed migration fell from 75 to 39. This supports an association with the front registration, but does not prove that pinned shared pages caused compaction failures or identify which pages moved. Pauses and failed-migration intervals did not disappear. No system setting was changed.

Test machine: RTX 4070 Ti SUPER + one Radeon AI PRO R9700, Ryzen 9 9950X, 60.5 GiB RAM. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt`, `bench-suite` in `.ai/DATA.md`. Server/tool checkout `b46b621de`; existing 0109 HIP and CUDA mixed engines. Six fresh starts, alternating default and capped registration; three quick-suite repetitions per start, 262,144 context, thinking off. All configs and environments used `HSA_ENABLE_SDMA=0`; all engine-info results reported MTP. The capped configuration is an experiment, not a proposed speed fix.

## Report 0120: migration split

Counts combine both runs of each arm. A pause interval is a distinct sample interval with at least one KFD counter increase, not a PID-event. `fail` includes intervals where both migration counters increased; `success only` requires success and no failure. Compaction columns count all pause intervals, regardless of migration result, and can overlap each other. System-wide counters and delayed KFD updates do not establish which pages or operation caused a pause.

| 0120 arm | Pause intervals | Fail, including both | Success only | Neither | Background compaction scanned | Direct compaction stall |
|---|---:|---:|---:|---:|---:|---:|
| arena | 41 | 34 | 2 | 5 | 20 | 10 |
| HIP-only | 22 | 17 | 2 | 3 | 19 | 16 |
| mmap | 15 | 11 | 0 | 4 | 10 | 0 |
| no THP | 75 | 69 | 1 | 5 | 35 | 24 |

Failed migration was also present in 17 of 22 HIP-only pause intervals, so the 0120 data do not support the hypothesis that HIP-only pauses occur only when migrations succeed. Background scanning is not present in every pause interval.

## Six-run probe

`Σ KFD` sums positive sampled counter increments over all KFD processes and GPUs, including vision and startup; it is **not elapsed wall time**. `Max Δ` is the largest process counter jump in a sample interval, not necessarily a single contiguous pause. Engine-log maximum is the longest pause explicitly logged by the engine; `—` means none logged, not no pause. Intervals are deduplicated across PIDs. Failure counts include intervals where success also moved; success-only excludes them.

| Run | Σ KFD ms | Max Δ ms | Engine-log max ms | Pause / sampled intervals | Fail | Success only |
|---|---:|---:|---:|---:|---:|---:|
| pin-1 | 130,906 | 53,955 | 15,058 | 35 / 314 | 34 | 0 |
| nopin-1 | 7,870 | 4,235 | — | 11 / 281 | 9 | 2 |
| pin-2 | 90,103 | 26,601 | — | 24 / 306 | 23 | 0 |
| nopin-2 | 5,967 | 2,676 | — | 11 / 282 | 7 | 3 |
| pin-3 | 72,796 | 41,745 | 7,962 | 33 / 304 | 18 | 1 |
| nopin-3 | 27,446 | 5,613 | 1,458 | 23 / 288 | 23 | 0 |

The default totals sum to 293,805 ms; capped totals 41,283 ms (86% lower). Default had 92 pause intervals, capped 45. This is a small, unblinded sequential sample; counter sums can overlap across processes and devices, and migration statistics are system-wide. Counter updates can lag actual pauses, so same-interval correlation is not proof of cause. The vision helper contributed to the totals. Engine-reported during-request pauses were 2,344 / 15,058 / 3,120 ms for pin-1, none for pin-2, 6,305 / 7,962 ms for pin-3; none for nopin-1 or nopin-2, and 756 / 643 / 710 / 565 / 1,458 / 1,177 / 847 ms for nopin-3.

### Registration check

All six server logs contain `MixedGPU: one shared expert arena for the host and the front stage`. Each default front logged `cudaHostRegister PORTABLE ok; MAP_SHARED file` for the whole arena. In pin-1 and pin-3, the host's whole-arena registration failed and fell back to 48 slices (39 GiB); pin-2's host logged whole-arena success. Each capped front logged `cudaHostRegister limited to 1 GiB by the engine ...; 1 slices pinned (0 GiB); MAP_SHARED file`; the logged integer GiB rounds the pinned amount down, so it does not establish an exact byte count. Each capped host logged whole-arena registration success. Thus the intended front cap was applied, but host registration outcomes also varied between runs.

### Benchmark medians, for the record

Tok/s, 4K / 16K / 32K / 64K / 128K prompt; chat / agent decode. Do not treat this as a speed comparison: the front's host-memory registration differs.

| Run | Prompt medians | Decode medians |
|---|---|---|
| pin-1 | 2400.3 / 2935.3 / 3582.1 / 3624.0 / 3503.5 | 100.7 / 109.2 |
| nopin-1 | 2384.0 / 2926.7 / 3566.3 / 3618.5 / 3506.3 | 103.3 / 100.3 |
| pin-2 | 2381.1 / 2928.2 / 3564.2 / 3620.1 / 3499.4 | 102.9 / 102.4 |
| nopin-2 | 2385.7 / 2927.5 / 3570.1 / 3620.9 / 3503.7 | 101.5 / 100.5 |
| pin-3 | 2381.3 / 2926.1 / 3568.1 / 3232.1 / 3499.5 | 102.9 / 112.7 |
| nopin-3 | 2381.6 / 2920.6 / 3557.1 / 3611.5 / 3500.4 | 99.9 / 106.3 |

## Safety and evidence

Dry-run copies verified no `--mmap-experts`, `--prefill auto:16384`, SDMA off and MTP; capped front wrappers export `STRATA_ARENA_PIN_GIB=1` and `STRATA_ARENA_LOCK=0` before executing the 0109 front engine. All six benchmarks exited 0 with no failed requests, and all after-run checks were normal. Scoped kernel error logs are empty; no non-finite logits or remaining run processes were found. One `svm_range_deferred_list_work` CPU-hog warning occurred just before pin-3, and one `amdgpu_amdkfd_restore_userptr_worker` warning during pin-3; the archive has the warning log. No source changes.

Evidence: `out/handoff-0122/0120-split.md`, `summary.md`, `finished`, six result folders, probe files, `pauses.md`, wrapper scripts, engine logs, check states and scoped kernel logs. `pause_probe.py report` counts PID-events rather than distinct intervals; the tables above deduplicate them.
