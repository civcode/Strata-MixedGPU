# Report 0104

**Tier:** 2  
**Status:** Complete (decode expert-cache hit rates unavailable)  
**Branch:** `release/mixed-split-preview`  
**Base:** `33eeabfa270c`

## Engine provenance and builds

| Pair | Source / stamp | HIP build | CUDA build |
|---|---|---|---|
| release | Both installed `BUILD.json` files: engine 0.1.61, source fingerprint `19f64a347400d7fc`; no `BUILD_COMMIT` | local-hip, gfx1201, mixed split | local, front stage, sm_89 |
| pre | Source exported with `git archive 5356926ec` into `out/handoff-0104/src-pre/`; no setup stamp or embedded `BUILD_COMMIT` found | hand-built `out/handoff-0104/build-pre-hip/` | hand-built `out/handoff-0104/build-pre-cuda/` |
| fix | Built during 0103 from `69c8e6b0e`, before any code changes in that turn; no setup stamp or `BUILD_COMMIT` | `build-0103-hip/` | `build-0103-cuda/` |

Setup's source fingerprint calculated over the archived 5356926ec engine sources matches the installed fingerprint exactly. This establishes that the fingerprinted sources match that commit, **not** the exact Git commit used to build the installed binaries: multiple commits can have the same engine sources and the setup stamp does not record a commit. The installed binaries are byte-identical to `build-hip/strata` and `build-front-cuda/strata`, respectively, so their CMake caches were used for the installed build options.

All three pairs use Release, mixed split, HIP gfx1201 with MMQ and prefill MMQ on, CUDA sm_89 with CUDA MMQ and prefill MMQ off, and the same recorded C++ compiler and CUDA 13 nvcc. The release caches have `STRATA_BUILD_TESTS=OFF`; both hand-built pairs have it ON. HIP records a different compiler path spelling for release versus hand builds; both hand-built HIP caches specify `/opt/rocm/lib` build RPATH. Other recorded `STRATA_` runtime build options match, apart from test/build-tree paths. The cache extracts and full build log are retained under `out/handoff-0104/`. No installed or 0103 engine was replaced.

## Matrix

RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700s; IQ3_XXS, MTP, int8 KV, `--prefill auto`, parallel 1, three fresh starts per cell in alternating order. Source config copied from 0102, with only engine pair and maximum context varied. `256k` means 262,144 tokens. Median (minimum–maximum); speeds in tok/s, first-token time in seconds. Slots are NVIDIA front, then the two AMD stages. Draft acceptance is pooled across each run's three chat requests and then the median of those percentages.

| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s | Chat decode tok/s | Agent decode tok/s | Runs | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2-auto@release@64k | 8,192 | 2,554.5 (2,329.2-2,566.7) | 3,885.5 (3,872.2-3,897.3) | 4,292.2 (4,283.3-4,336.6) | 7.5 (7.4-7.5) | 97.8 (87.0-99.3) | 96.1 (95.4-103.5) | 3 | 0 |
| 2-auto@release@256k | 8,192 | 2,542.1 (2,539.2-2,582.2) | 3,844.1 (3,838.5-3,882.0) | 4,274.6 (4,267.8-4,324.1) | 7.5 (7.4-7.5) | 82.9 (80.8-84.7) | 99.8 (98.2-101.1) | 3 | 0 |
| 2-auto@pre@64k | 8,192 | 2,557.9 (2,553.5-2,595.4) | 3,880.1 (3,867.1-3,903.9) | 4,283.6 (4,281.4-4,287.8) | 7.5 (7.5-7.5) | 99.1 (98.3-99.7) | 104.7 (99.6-105.2) | 3 | 0 |
| 2-auto@pre@256k | 8,192 | 2,549.0 (2,540.6-2,575.0) | 3,848.0 (3,841.8-3,872.5) | 4,265.2 (4,201.9-4,266.9) | 7.5 (7.5-7.7) | 85.6 (82.5-85.8) | 103.5 (94.2-110.8) | 3 | 0 |
| 2-auto@fix@64k | 8,192 | 2,561.8 (2,547.7-2,576.0) | 3,879.7 (3,870.4-3,896.3) | 4,265.2 (4,232.5-4,300.0) | 7.5 (7.5-7.6) | 98.6 (98.3-98.9) | 105.3 (100.4-108.1) | 3 | 0 |
| 2-auto@fix@256k | 8,192 | 2,536.1 (2,528.5-2,563.1) | 3,853.3 (3,843.4-3,869.6) | 4,252.3 (4,245.7-4,273.8) | 7.6 (7.5-7.6) | 84.9 (82.9-85.7) | 99.4 (93.2-107.7) | 3 | 0 |

| Variant | Chat drafts accepted % | Expert cache slots per card | Host free VRAM MiB | Decode cache hit % (median, lowest) |
|---|---:|---|---:|---:|
| 2-auto@release@64k | 62.4 | 7,680, 8,192, 8,704 | 12912 | - |
| 2-auto@release@256k | 61.9 | 7,513, 8,192, 8,704 | 11748 | - |
| 2-auto@pre@64k | 59.9 | 7,680, 8,192, 8,704 | 12912 | - |
| 2-auto@pre@256k | 60.9 | 7,513, 8,192, 8,704 | 11748 | - |
| 2-auto@fix@64k | 61.1 | 7,680, 8,192, 8,704 | 12912 | - |
| 2-auto@fix@256k | 61.6 | 7,513, 8,192, 8,704 | 11748 | - |

## Findings

- **Context moves chat decode in this matrix.** At 64K versus 256K the release medians are 97.8 vs 82.9, pre 99.1 vs 85.6, and fix 98.6 vs 84.9 tok/s. Each same-pair range is disjoint. This reproduces the 0102–0103 difference even with the *same installed binaries*. It does not by itself identify the mechanism or explain the Human User's earlier 262K result.
- **No measurable build or checkpoint-fix effect on chat decode at a fixed context:** release/pre/fix ranges overlap at 64K and also at 256K. This does not prove equivalence outside this workload.
- At 256K the front expert cache drops from 7,680 to 7,513 slots and reported host free VRAM from 12,912 to 11,748 MiB; both AMD slot counts stay 8,192 and 8,704. Draft-acceptance medians span 59.9–62.4% without a consistent context or build pattern. These are associations, not proof of cause.
- Decode expert-cache hit rate is **unavailable**, not zero: no corresponding lines were present in the retained logs. The logging code emits the line only when its request lookup count is positive. Logs are reused per variant, so the diagnostic table reads the retained log, not a separately preserved log for each round. Conversation-cache hit percentages in benchmark reports measure a different cache and are not substituted.

## Safety and artifacts

All 18 runs were sequential and used `HSA_ENABLE_SDMA=0`. The sweep's after-run device, boot, process and scoped kernel-error checks passed; no benchmark server or engine remained. Successful individual check transcripts were not retained; the overall kernel error query is saved in `out/handoff-0104/kernel-errors.txt`. No relevant workqueue CPU-hog warnings, `paused the GPU`, or `non-finite logits` lines were found in the queried interval / retained logs. Full results and both tables are in `out/handoff-0104/sweep/`. The source config uses the read-only local archive snapshot 0099 model assets described in report 0102. No engine or tool source was changed.
