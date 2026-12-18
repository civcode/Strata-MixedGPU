# Report 0127

**Built and tested; the pause fix is not established.** The new engines registered the expected disjoint 15 / 33 layer ranges in all three runs. At 32 GB, sampled KFD totals were higher in the first new/old pair and lower in the second; the old first run was particularly quiet. At simulated 16 GB the new total was lower in one pair. Pauses and failed-migration intervals remained, so these runs do not show that the change removes the pauses. Most speed ranges overlap; the 16 GB 128K prompt was 1.3% slower with ranges apart.

Test machine: RTX 4070 Ti SUPER + one Radeon AI PRO R9700, Ryzen 9 9950X, 60.5 GiB RAM. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` and `bench-suite` in `.ai/DATA.md`. The 16 GB condition reserves 17,000 MiB on the AMD host; it is not a real 16 GB card. The server reduced its effective resident KV to 4,096 tokens, versus 32,768 at 32 GB. All six used MTP per engine-info, context 262,144, thinking off and SDMA off. Three suite repetitions per configuration and one server start per row; the two 32 GB pairs and one 16 GB pair ran in the requested alternating order. Ranges are within-start, not confidence intervals.

## Pauses and throughput

`Σ KFD` is the sum of positive sampled eviction-counter increments over all KFD processes and GPUs, including vision and startup; it is **not wall time**. `Max Δ` is the largest one-interval process counter jump, not necessarily a continuous pause. `Log max` is the largest engine-reported pause (`—`: no such log line). Pause intervals are distinct sampling intervals, deduplicated across processes. `Fail` counts those where system-wide `pgmigrate_fail` increased. Prompt and decode are medians, tok/s, in 4K / 16K / 32K / 64K / 128K and chat / agent order.

| Run | Σ KFD ms | Max Δ ms | Log max ms | Pause / sampled intervals | Fail intervals | Prompt medians | Decode medians |
|---|---:|---:|---:|---:|---:|---|---|
| old-1 | 5,219 | 3,304 | — | 5 / 285 | 0 | 2392.5 / 2938.1 / 3579.8 / 3620.6 / 3499.6 | 103.9 / 101.4 |
| new-1 | 21,053 | 4,001 | 4,001 | 15 / 285 | 12 | 2389.1 / 2929.3 / 3568.6 / 3617.9 / 3448.4 | 102.5 / 107.1 |
| old-2 | 56,126 | 10,516 | 10,130 | 30 / 293 | 25 | 2378.4 / 2923.6 / 3565.4 / 3617.8 / 3497.7 | 102.7 / 113.4 |
| new-2 | 28,090 | 2,800 | 2,800 | 16 / 285 | 15 | 2385.6 / 2924.1 / 3562.7 / 3612.0 / 3500.7 | 100.4 / 106.9 |
| old-16GB | 95,666 | 31,260 | 6,789 | 25 / 340 | 23 | 1590.0 / 2624.8 / 3134.2 / 3181.3 / 3119.4 | 91.2 / 93.5 |
| new-16GB | 18,928 | 2,028 | 2,028 | 15 / 323 | 14 | 1600.6 / 2630.7 / 3133.2 / 3172.5 / 3079.9 | 90.2 / 100.3 |

- 32 GB pair 1: aggregate KFD +303% (5.2 → 21.1 s), pause intervals 5 → 15, with no old logged pause and new logged pauses of 838 / 2,646 / 4,001 ms. Pair 2: aggregate KFD −50% (56.1 → 28.1 s), intervals 30 → 16, longest engine-logged pause 10.1 → 2.8 s. The opposing pair results do not separate the change reliably from run variation.
- Simulated 16 GB: aggregate KFD −80% (95.7 → 18.9 s), intervals 25 → 15, maximum engine-logged pause 6.8 → 2.0 s. This is one pair; it shows improvement in that observation, not elimination or reproducibility.
- Per-pair percentage differences of new versus old median speeds, in the table's seven-column order (`*` = within-run ranges overlap):
  - 32 GB pair 1: −0.1%* / −0.3%* / −0.3%* / −0.1%* / −1.5%* / −1.3%* / +5.6%*.
  - 32 GB pair 2: +0.3%* / +0.0%* / −0.1%* / −0.2%* / +0.1%* / −2.2%* / −5.7%*.
  - 16 GB: +0.7%* / +0.2% / −0.0%* / −0.3%* / −1.3% / −1.1%* / +7.3%*. The 16K and 128K ranges are apart; raw `results.json` contains all ranges.

The sampled counter can update late, include concurrent processes and double-count time across devices; migration counters are global. Same-interval correlation does not establish cause. One sampled process exited before its executable could be read (1,958 ms in new-2 and 389 ms in new-16GB); these increments remain in the totals.

## Registration and build

In **each** new run the shared-arena log contained these two lines (ephemeral memfd path replaced with `<memfd>`):

> strata generate: expert arena: mlock failed (raise ulimit -l) (29964 MiB of holes); pin by need: 15 ranges registered (10962 MiB); MAP_SHARED file <memfd> (pack hash checked)
>
> strata generate: expert arena: mlock failed (raise ulimit -l) (10964 MiB of holes); pin by need: 33 ranges registered (29962 MiB); MAP_SHARED file <memfd> (pack hash checked)

The front and host ranges match the 15/33 split. The unowned holes could not be fully locked; that is a limitation of the tested configuration, not a claim that the intended locking succeeded. In old-1 both processes reported whole-arena registration success. In old-2 and old-16GB one process reported whole-arena success and the other fell back to 48 pinned slices (39 GiB).

Fresh clone `out/handoff-0127/mixed` at `8e06a12af` includes unbuilt fix `994842ce1`. Setup built both mixed HIP host and CUDA front with the 0109 backend options, ROCm 10.1 and CUDA 13.0. To satisfy the project’s 28-job build rule, the clone's `setup.py` build-job count alone was changed locally from its calculated 16 to 28; the engine sources were not changed. Setup used clone-local settings and a temporary data-directory namespace overlay with existing model/pack/MTP subdirectories read-only; it reused the existing inputs. The copied 0109 config changed only host and front executable paths. The benchmark tool dropped old `--mmap-experts`, set `--prefill auto:16384`, and set the host reserve only in the two simulated-16GB runs.

## Safety and evidence

All six runs completed without failed requests or non-finite logits; the setup check and all six after-run checks were normal, with empty scoped kernel error logs. No benchmark, server, engine or sampler remained. The kernel logged `mmput_async_fn` CPU-hog warnings during setup, `delayed_fput` near the old-2/new-2 boundary, and `svm_range_restore_work` during new-16GB; the archive has timestamps. Handoff 0124 was not run.

Evidence: `out/handoff-0127/setup.log`, `setup-state.json`, the clone and copied config, `set/summary.md`, `finished`, six result folders, probe files, `set/pauses.md`, engine logs and check states. `pause_probe.py report` counts PID-events rather than distinct intervals; the table above deduplicates them. No source changes were made to the working branch.
