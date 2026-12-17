# Report 0106

**Tier:** 2  
**Status:** Partial — all builds and sweep runs completed; the requested actual stage durations and slowest stage cannot be established from the trace's start-only markers.  
**Branch:** `release/mixed-split-preview`  
**Base:** `8263107b183d`

## Builds and method

Built both CUDA front stages from this commit with Release, CUDA enabled, HIP disabled, sm_89, mixed split enabled and CUDA 13 nvcc. `build-0106-cuda-mmq/` has `STRATA_MMQ=ON`, `STRATA_MMQ_TAB=OFF`; `build-0106-cuda-mmqtab/` has both ON. Both builds succeeded, logs at `out/handoff-0106/build-{mmq,mmqtab}.log`. The host and baseline front are the 0103 builds, whose engine sources match this commit. No installed engines were replaced and no source was changed.

RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700s; IQ3_XXS, MTP, int8 KV, 262,144 context, parallel 1, fresh start per run, three alternating rounds; one separate traced run. The source config and read-only archive snapshot 0099 model assets are as in report 0102. Mixed variants use front reserve 300 MiB. `v-*` use both AMD cards without NVIDIA. All 24 sweep runs completed with no failed requests.

## Trace: what is and is not measurable

The 32K request read 32,049 tokens; the prefill trace reports 32,042 rows. The trace markers below are **starts**, in milliseconds from a process-local origin, not durations or completion times. The front and host are separate processes with separate origins; their absolute timestamps cannot be assumed synchronized. `src/prefill/prefill.cpp` prints a marker before `remote_fill_`, so the AMD-1 marker can precede waiting for the front. AMD-2 is invoked separately for each 8K hand-off. The table therefore reports observed starts only, not GPU execution times. Chunk starts on the host may include waits, synchronization and scheduling; the last chunk's end is not logged.

| Stage | Trace start markers for 32K request, ms | Intervals between starts, ms |
|---|---|---|
| NVIDIA [0,15) | 20245.3, 21179.5, 23169.4, 24122.1 (last 7,466 rows) | 934.2, 1,989.9, 952.7 |
| AMD 1 [15,31) | 20245.5, 21900.6, 23169.5, 25073.2 | 1,655.1, 1,268.9, 1,903.7 |
| AMD 2 [31,48) | 21900.6, 23169.6, 25073.2, 26236.4 (last 7,466 rows) | 1,269.0, 1,903.6, 1,163.2 |

Front also emits 2,048-row inner starts approximately 230–243 ms apart. They do not measure final completion or prove that the GPU has finished. The full request log reports 7,373 ms for 32,049 prompt tokens. No stage-end instrumentation exists in these markers, so **the slowest actual stage and per-stage execution durations remain unverified**. Do not compare the traced speed with untraced results; timings are included only to characterize the trace. Adding timing instrumentation would require engine changes outside this handoff's scope.

## Sweep results

Medians (min–max) across three untraced starts; speeds in tok/s, 32K first token in seconds. The hit-rate dash means unavailable; these logs emitted no decode expert-cache hit-rate line. HIP-only has no mixed hand-off rows or mixed-layout slot list.

| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s | Chat decode tok/s | Agent decode tok/s | Runs | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| m-base | 8,192 | 2,535.3 (2,527.2-2,585.9) | 3,867.4 (3,852.9-3,887.6) | 4,281.6 (4,257.7-4,333.3) | 7.5 (7.4-7.6) | 99.5 (99.3-100.4) | 103.4 (100.9-103.8) | 3 | 0 |
| m-fl12 | 8,192 | 2,602.8 (2,591.2-2,638.2) | 4,011.4 (3,996.3-4,071.2) | 4,385.5 (4,373.6-4,391.8) | 7.3 (7.3-7.4) | 97.7 (96.0-97.8) | 98.5 (96.7-98.5) | 3 | 0 |
| m-fl10 | 8,192 | 2,618.2 (2,598.6-2,649.5) | 3,986.6 (3,977.9-4,047.4) | 4,359.8 (4,350.4-4,397.6) | 7.4 (7.3-7.4) | 97.2 (92.9-98.0) | 97.6 (90.9-103.7) | 3 | 0 |
| m-mmq | 8,192 | 2,488.9 (2,470.2-2,513.0) | 3,761.4 (3,751.5-3,780.0) | 4,208.9 (4,204.1-4,256.9) | 7.6 (7.6-7.7) | 98.7 (98.2-100.6) | 104.2 (101.3-110.1) | 3 | 0 |
| m-mmqdirect | 8,192 | 2,506.1 (2,503.6-2,536.0) | 3,802.5 (3,801.2-3,825.2) | 4,237.7 (4,234.5-4,273.9) | 7.6 (7.5-7.6) | 99.8 (98.0-100.1) | 101.1 (100.4-112.1) | 3 | 0 |
| v-auto | - | 2,733.6 (2,729.4-2,760.3) | 3,936.7 (3,926.0-3,978.7) | 4,473.5 (4,465.9-4,510.9) | 7.2 (7.1-7.2) | 92.3 (91.6-93.1) | 95.5 (95.4-97.7) | 3 | 0 |
| v-serial | - | 2,360.8 (2,356.4-2,381.5) | 3,640.4 (3,639.4-3,640.5) | 4,324.1 (4,323.1-4,349.2) | 7.4 (7.4-7.4) | 90.7 (90.4-90.8) | 103.8 (95.4-107.7) | 3 | 0 |
| v-user | - | 2,366.9 (2,365.4-2,384.9) | 3,657.4 (3,653.3-3,665.4) | 4,343.8 (4,336.6-4,365.2) | 7.4 (7.4-7.4) | 89.9 (89.6-90.1) | 91.0 (91.0-95.9) | 3 | 0 |

| Variant | Chat drafts accepted % | Expert cache slots per card | Host free VRAM MiB | Decode cache hit % (median, lowest) |
|---|---:|---|---:|---:|
| m-base | 61.6 | 7,680, 8,192, 8,704 | 11748 | - |
| m-fl12 | 61.1 | 6,144, 9,216, 9,216 | 10858 | - |
| m-fl10 | 59.6 | 5,120, 9,728, 9,728 | 10108 | - |
| m-mmq | 61.7 | 7,680, 8,192, 8,704 | 11748 | - |
| m-mmqdirect | 61.9 | 7,680, 8,192, 8,704 | 11748 | - |
| v-auto | 60.6 | - | 5946 | - |
| v-serial | 58.2 | - | 7426 | - |
| v-user | 57.4 | - | 7238 | - |

## Interpretation

- `v-auto` is the strongest tested AMD-only prompt variant: median 3,936.7 at 16K and 4,473.5 at 32K, both above `v-serial` and `v-user` with disjoint ranges. Agent decode ranges of `v-auto` (95.4–97.7), `v-serial` (95.4–107.7) and `v-user` (91.0–95.9) overlap: no measurable difference by the requested rule. Thus there is no unique agent-decode winner.
- Fewer front layers improve the mixed baseline's 16K and 32K prompt rates: m-fl12 is 4,011.4/4,385.5 versus m-base 3,867.4/4,281.6, with disjoint ranges at both sizes. At 16K m-fl12 exceeds v-auto's range; at 32K it remains below v-auto (4,373.6–4,391.8 vs 4,465.9–4,510.9). m-fl10 also improves 16K/32K versus m-base, but remains below v-auto at 32K. m-fl12 has lower chat and agent decode than m-base with disjoint ranges; m-fl10 chat is lower, while its agent range overlaps m-base. These comparisons do not establish which stage caused the change.
- Neither MMQ variant closes the gap to v-auto; both are slower than it at 16K and 32K with disjoint ranges. MMQ and MMQ-direct also have lower 16K prompt rates than m-base; their chat and agent decode ranges overlap m-base, so no measurable decode difference. The test enables the requested build and environment settings; it does not independently establish which kernel served every operation.

## AMD-only startup evidence

The log calls the HIP devices CUDA0/CUDA1 internally. The following lines are from one start of each variant. The draft load line does not itself name a GPU; its placement below is inferred from the configured pipeline and `mtp_first` code, and the explicit v-user note, not directly logged by the loader.

- **v-auto**, default pipeline, draft on first card by code path: `strata generate: --pipeline-windows 2 is on by default for a layer split of 2 stages (--pipeline-windows 0 or STRATA_PIPELINE_AUTO=0 turns it off)`; `strata mtp: draft layer loaded, 1100 MiB of VRAM (experts 675, dense 111)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`.
- **v-serial**, explicitly `--pipeline-windows 0`, draft on last card by code path: `strata mtp: draft layer loaded, 1098 MiB of VRAM (experts 675, dense 111)`; no pipeline-on line. The logged engine command includes `--pipeline-windows 0`.
- **v-user**, draft on last card: `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card ... the draft chain then shares the last card with its window ...`; the same two-verifier pipeline-on line appears. `strata serve: STRATA_SPLIT_OVERLAP is off beside --pipeline-windows 2 (that loop overlaps the stages itself)`.

For both pipelined variants the engine also says requests with repetition penalties decode serially.

## Safety

Every GPU process used `HSA_ENABLE_SDMA=0`. The trace and all 24 sweep runs passed the sweep's after-run device, boot, process and scoped kernel-error checks; no benchmark server or engine remained. Successful check transcripts were not retained. The overall kernel error query is saved at `out/handoff-0106/kernel-errors.txt`; no workqueue CPU-hog warnings, `paused the GPU`, or `non-finite logits` lines were found in the queried interval / retained logs. Full logs, configs, results and both summary tables remain in `out/handoff-0106/`.
