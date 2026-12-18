# Report 0120

**Completed; no confirmed fix.** All eight runs finished and passed their after-run checks. Page-migration counters moved in most sampled intervals with KFD eviction-counter increases and rarely in other intervals. The mmap runs had much lower observed eviction totals than shared-arena runs, but HIP-only also showed multi-second counter jumps. Disabling THP for the processes did not eliminate the jumps. These observations implicate memory migration and suggest an arena-associated pressure difference, but do not establish the kernel operation, a causal fix, or whether the counted time was spent during requests.

Test machine: RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700, Ryzen 9 9950X, 60.5 GiB RAM. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt`, `bench-suite` in `.ai/DATA.md`. Server/tool checkout `d53fe14c7`, existing 0109 engines. All configs and environment used SDMA off; every engine reported MTP, context 262144, thinking off. Each arm ran twice, in the requested alternating order, one server start per run, three quick-suite repetitions. No system setting was changed.

## Per-run observations

Prompt medians: 4K / 16K / 32K / 64K / 128K; decode medians: chat / agent, in tok/s. `Σ KFD` is the sum of positive per-interval eviction-counter deltas over **all KFD processes and GPUs**, including the vision helper and startup; it is not wall time. `Max Δ` is the largest such one-interval process counter jump, not necessarily one continuous pause. `Longest logged` is the longest pause the engine explicitly logged, or —. Pause intervals are distinct sampling intervals, not PID-events. These are imperfect observations of actual pause durations.

| Run | Σ KFD ms | Max Δ ms | Longest logged ms | Pause / sampled intervals | Prompt medians | Decode medians |
|---|---:|---:|---:|---:|---|---|
| arena-1 | 17249 | 6573 | 6115 | 8 / 230 | 2665.5 / 3916.1 / 4429.2 / 4983.4 / 5013.3 | 98.6 / 108.0 |
| mmap-1 | 1223 | 436 | 436 | 6 / 241 | 2635.1 / 3885.0 / 4413.3 / 4947.1 / 4895.9 | 96.9 / 101.5 |
| hip-1 | 27973 | 18760 | 430 | 11 / 206 | 2910.2 / 4067.1 / 4582.1 / 5532.8 / 5938.6 | 90.4 / 97.6 |
| nothp-1 | 144916 | 72068 | — | 36 / 255 | 2642.3 / 3899.8 / 4411.6 / 4935.6 / 4896.9 | 99.0 / 102.5 |
| arena-2 | 162805 | 41956 | 8046 | 33 / 275 | 2627.5 / 3883.6 / 4382.7 / 4936.3 / 4883.8 | 98.8 / 104.1 |
| mmap-2 | 4667 | 1050 | 1050 | 9 / 240 | 2616.9 / 3874.9 / 4390.0 / 4937.7 / 4889.8 | 98.1 / 102.5 |
| hip-2 | 35858 | 17415 | — | 11 / 204 | 2901.8 / 4053.2 / 4569.9 / 5523.9 / 5923.4 | 91.2 / 99.7 |
| nothp-2 | 157873 | 79230 | — | 39 / 264 | 2645.6 / 3899.0 / 4406.8 / 4937.9 / 4903.1 | 98.3 / 102.8 |

The probe’s generated `pauses.md` calls each PID-event a “second with a pause”; when two PIDs change in the same interval this double-counts intervals. The table above deduplicates them. KFD counters can update late, and the per-process value sums devices, so a jump can exceed the sampling period and cannot be called a single contiguous pause. The comparison uses all observed processes consistently, but overlapping GPU/process times can be counted more than once. Sampling can miss initial/final counter changes. Logs provide a lower bound on longest engine-reported pause, not the longest KFD event.

KFD totals by process:
- arena-1: engine 16553 ms; vision helper 696 ms; engine-log pauses 6115 ms; failed benchmark requests 0.
- mmap-1: engine 922 ms; vision helper 301 ms; engine-log pauses 202, 117, 146, 436 ms; failed benchmark requests 0.
- hip-1: engine 23577 ms; vision helper 4396 ms; engine-log pauses 430 ms; failed benchmark requests 0.
- nothp-1: engine 100108 ms; vision helper 44808 ms; engine-log pauses none ms; failed benchmark requests 0.
- arena-2: engine 148193 ms; vision helper 14612 ms; engine-log pauses 8046 ms; failed benchmark requests 0.
- mmap-2: engine 4062 ms; vision helper 605 ms; engine-log pauses 1021, 194, 1038, 737, 1050 ms; failed benchmark requests 0.
- hip-2: engine 31914 ms; vision helper 3944 ms; engine-log pauses none ms; failed benchmark requests 0.
- nothp-2: engine 123579 ms; vision helper 34294 ms; engine-log pauses none ms; failed benchmark requests 0.

## Counter correlation

Across all runs, 153 distinct pause intervals and 1762 intervals without an observed KFD increase. Counts below are intervals where the system-wide counter changed; they are not per-process, and the KFD delta may be reported after the underlying pause. Correlation is not causal proof.

| Counter | Pause intervals | No-pause intervals |
|---|---:|---:|
| `pgmigrate_success` | 135/153 (88.2%) | 35/1762 (2.0%) |
| `pgmigrate_fail` | 131/153 (85.6%) | 39/1762 (2.2%) |
| `compact_migrate_scanned` | 85/153 (55.6%) | 21/1762 (1.2%) |
| `compact_stall` | 50/153 (32.7%) | 11/1762 (0.6%) |
| `thp_collapse_alloc` | 0/153 (0.0%) | 0/1762 (0.0%) |
| `thp_fault_alloc` | 0/153 (0.0%) | 0/1762 (0.0%) |
| `pswpin` | 101/153 (66.0%) | 466/1762 (26.4%) |
| `pswpout` | 38/153 (24.8%) | 11/1762 (0.6%) |
| `pgscan_kswapd` | 71/153 (46.4%) | 104/1762 (5.9%) |
| `pgscan_direct` | 45/153 (29.4%) | 12/1762 (0.7%) |

`pgmigrate_success` and `pgmigrate_fail` are the strongest leads here (88.2% and 85.6% of pause intervals versus 2.0% and 2.2% of others); compaction scans also associate, but do not cover every pause. THP collapse and fault counters never moved in these samples. Swap-in is common even without a pause; reclaim and swap-out appear in some pause intervals but not all. Counters do not identify which memory mapping or thread caused the work.

## Comparisons and limits

- **Arena vs mmap:** mixed arena KFD totals were 17.2 s and 162.8 s, mmap 1.2 s and 4.7 s; mmap removes the host shared expert arena (`arena_mib` 0 versus 40925), but still has pauses. Runs differ in RAM mode and timing; this does not prove shared mapping is the root cause. The vision helper contributes to totals.
- **HIP-only:** 28.0 s and 35.9 s of sampled aggregate KFD increments, including vision and startup, with 18.8 s and 17.4 s maximum jumps; therefore the phenomenon is not exclusive to MixedGPU or the shared arena. Logged during-request maximum was 430 ms in hip-1, none in hip-2.
- **No THP:** shared-arena no-THP totals were 144.9 s and 157.9 s, with 72.1 s and 79.2 s maximum counter jumps; this test does not support process-level THP disabling as a fix. `/proc/<pid>/status` showed `THP_enabled: 0` for both host and front in each no-THP run (evidence `thp-nothp-1.txt`, `thp-nothp-2.txt`). Global shmem THP was already `never`. These are two starts per arm, not a statistically established performance comparison.
- Four arena/no-THP runs logged `MixedGPU: one shared expert arena for the host and the front stage`; every mmap run had arena 0. Request speeds and their full ranges are in each result folder. No claims are made about the quality of generated answers.

## Settings and safety

Probe first lines agree: THP enabled `always [madvise] never`, defrag `always defer defer+madvise [madvise] never`, shmem `always within_size advise [never] deny force`, khugepaged defrag 1; compaction proactiveness 20; swappiness 60; watermark scale factor 10; NUMA balancing 0; extfrag threshold 500; memlock soft/hard 8,118,890,496 bytes. These are global/probe settings, not the per-process THP setting.

Dry run verified only mmap configs carried host `--mmap-experts`, and all copies had SDMA off and MTP. Eight after-run checks were normal, eight scoped kernel error logs empty, no failed requests or non-finite logits, and no server, engine, sampler or benchmark was left running. `python3 -m pytest mixed_split/tests/test_after_run.py -q`: 15 passed (the checkout venv lacks pytest; system Python was used). No source changes.

Evidence: `out/handoff-0120/summary.md`, `finished`, eight results and probe files, `pauses.md`, `run-state/`, check states and `kernel-*.log`. The reported KFD maxima and totals are not equivalent to the engine’s during-request pause measurements.
