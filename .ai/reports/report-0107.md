# Report 0107

**Tier:** 2  
**Status:** Stopped (safety) — benchmark matrix finished; optional profiling was stopped after its process check reported a leftover, later identified as the checking shell itself. No further GPU runs were started.  
**Branch:** `release/mixed-split-preview`  
**Base:** `4a6330baa`

## Input and build limits

The specified 262K HIP-only source config was not present in the working directory. I copied the read-only vanilla checkout's `strata-iq3_xxs.json` (128K, no calibration flags) to `out/handoff-0107/source-hip.json`, changed the copy to 262,144, added the three specified calibration flags and `HSA_ENABLE_SDMA=0`. That checkout's installed engine is **0.1.56**, not the 0.1.61 engine associated with the Human User's 5,497 run. It is the only installed HIP-only engine identified with that config; thus `h-ref` is a reconstructed reference, not the original run. Its installed binary matches `../Strata/build-hip/strata` by SHA-256. That build's CMake cache reports `STRATA_PREFILL_MMQ=ON`; `STRATA_MMQ` and `STRATA_MIXED_SPLIT` entries are absent, not provably OFF from the cache alone.

Built `build-0107-hip-nommq/` and `build-0107-hip-mmq/` from this commit with Release, gfx1201, HIP ON, CUDA OFF, mixed split OFF, tests OFF, prefill MMQ ON, Q6K experts ON and MMQ K-quants ON. The first has `STRATA_MMQ=OFF`, the second ON. Both built successfully. No engine source or installed engine was changed.

The first 18-run sweep silently selected **DFlash2**, even though the copied arguments contained MTP: server auto selection rewrote the effective engine command. It is retained at `out/handoff-0107/sweep/`, including its own two tables. Its h-ref round 1 had an engine exit -6 during an agent request, with one failed request; the server restarted and later runs completed. The hardware checks passed. To match the stated MTP workload I made `out/handoff-0107/source-hip-mtp.json`, selecting `drafting: mtp` explicitly, and reran all six variants plus the addendum's `h-nommq-kvr0` for three alternating rounds each. The effective `/v1/engine` info reports MTP for every run. This second, authoritative matrix is at `out/handoff-0107/mtp-sweep/`; all 21 runs succeeded without failed requests. Both sweeps together were within the amended 110-minute hardware budget.

## MTP matrix

Two Radeon AI PRO R9700s; IQ3_XXS, int8 KV, 262K context, parallel 1, three fresh starts per cell. Medians (min–max), tok/s except first-token seconds. The HIP-only engine has no mixed hand-off rows. Decode expert-cache hit rate was not logged; dash is not zero. Slot and free-VRAM details follow separately.

| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s | Chat decode tok/s | Agent decode tok/s | Runs | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| h-ref | - | 2,198.6 (2,194.6-2,201.2) | 3,328.9 (3,326.5-3,330.8) | 3,890.9 (3,778.1-3,896.4) | 8.3 (8.3-8.5) | 91.9 (91.4-91.9) | 95.1 (93.6-101.9) | 3 | 0 |
| h-nommq | - | 2,783.8 (2,780.9-2,786.7) | 4,021.0 (4,016.9-4,022.1) | 4,583.2 (4,544.9-4,583.7) | 7.0 (7.0-7.1) | 91.8 (89.2-91.9) | 96.7 (92.2-97.6) | 3 | 0 |
| h-mmq | - | 2,777.1 (2,747.3-2,781.5) | 4,016.1 (3,992.1-4,021.1) | 4,582.6 (4,543.8-4,584.7) | 7.0 (7.0-7.1) | 92.1 (91.6-93.4) | 94.4 (90.4-95.2) | 3 | 0 |
| h-mmq-pf0 | - | 2,444.8 (2,442.4-2,445.8) | 3,622.3 (3,620.1-3,624.6) | 4,134.6 (4,127.6-4,135.7) | 7.8 (7.8-7.8) | 90.2 (90.0-91.7) | 94.6 (94.5-97.0) | 3 | 0 |
| h-nommq-pf0 | - | 2,118.8 (2,112.3-2,120.1) | 3,074.4 (3,071.9-3,079.5) | 3,533.0 (3,526.3-3,533.2) | 9.1 (9.1-9.1) | 91.7 (89.4-93.4) | 94.3 (86.9-96.2) | 3 | 0 |
| h-noadapt | - | 2,773.6 (2,766.6-2,777.3) | 4,018.7 (4,018.0-4,019.3) | 4,585.2 (4,583.3-4,586.9) | 7.0 (7.0-7.0) | 91.8 (90.3-92.2) | 90.2 (88.1-93.1) | 3 | 0 |
| h-nommq-kvr0 | - | 2,750.1 (2,748.4-2,780.7) | 3,956.0 (3,955.0-3,978.4) | 4,489.3 (4,488.5-4,521.1) | 7.2 (7.1-7.2) | 91.0 (90.2-91.8) | 102.6 (97.0-103.3) | 3 | 0 |

| Variant | Chat drafts accepted % | Expert cache slots per card | Host free VRAM MiB | Decode cache hit % (median, lowest) |
|---|---:|---|---:|---:|
| h-ref | 61.3 | - | 3068 | - |
| h-nommq | 60.9 | - | 5934 | - |
| h-mmq | 61.3 | - | 5932 | - |
| h-mmq-pf0 | 60.9 | - | 5198 | - |
| h-nommq-pf0 | 60.1 | - | 5252 | - |
| h-noadapt | 59.2 | - | 5934 | - |
| h-nommq-kvr0 | 57.8 | - | 4560 | - |

## Expert slots and KV streaming

The table is `/v1/engine` data from every MTP run; each value was identical across its three rounds. `expert_slots` is the total, `expert_slots_primary` the first stage; the second stage's 12,288 slots are also explicitly logged. Free VRAM is the reported host-device value, in MiB.

| Variant | expert_slots | expert_slots_primary | vram_free_mib | KV startup |
|---|---:|---:|---:|---|
| h-ref | 24,576 | 12,288 | 3,068 | streaming |
| h-nommq | 24,576 | 12,288 | 5,934 | streaming |
| h-mmq | 24,576 | 12,288 | 5,932 | streaming |
| h-mmq-pf0 | 24,576 | 12,288 | 5,198 | streaming |
| h-nommq-pf0 | 24,576 | 12,288 | 5,252 | streaming |
| h-noadapt | 24,576 | 12,288 | 5,934 | streaming |
| h-nommq-kvr0 | 24,576 | 12,288 | 4,560 | no streaming line; `kv_resident=0` |

For every streaming variant the start-up line is: `strata generate: KV streaming: 32768 of 262144 cells per QSA layer in VRAM, the K/V in 1.55 GiB of pinned RAM`. The kvr0 log contains no streaming startup line. **Yes:** with all K/V in VRAM, this model and configuration still report 12,288 expert slots on each R9700; the second-stage log says `expert cache 12288 slots ... 12288 of its 12288 profiled pairs`.

## Prompt paths and comparisons

- The logs for `h-ref`, `h-nommq`, `h-mmq`, `h-noadapt` and `h-nommq-kvr0` say `strata: prompt experts on the fused int8 kernels (STRATA_PF_FUSED=1, #136)`. For both `*-pf0` variants no start-up line identifies the expert kernel. The generic MMQ log line refers to K-quant experts, not this IQ3_XXS model, so it is not evidence that these requests used MMQ. Kernel identity of the PF_FUSED=0 paths remains unconfirmed.
- `h-mmq-pf0` is slower than `h-mmq` at all three prompt sizes, e.g. 32K 4,134.6 (4,127.6–4,135.7) vs 4,582.6 (4,543.8–4,584.7). Disabling fused experts changes more than just an independently verified kernel identity; the exact fallback needs profiling.
- `h-mmq` vs `h-nommq` has overlapping 4K, 16K and 32K prompt ranges: no measurable build-only difference. `h-nommq-pf0` is slower still at 32K: 3,533.0 (3,526.3–3,533.2); its range is below both MMQ-pf0 and fused nommq.
- Agent decode `h-noadapt` 90.2 (88.1–93.1) vs `h-nommq` 96.7 (92.2–97.6): ranges overlap, so no measurable calibration effect under the requested rule.
- The reconstructed MTP `h-ref` did **not** reproduce 5,497: it measured 3,890.9 (3,778.1–3,896.4). The engine version and original source config differ, so this is not a valid exact reproduction. The initial unintended DFlash2 matrix reached 5,506.8 median for h-nommq and 5,518.2 for h-mmq, but that does not establish how the Human User obtained 5,497; its drafter differed from the stated MTP workload.

## Profiling and safety

All sweep runs used `HSA_ENABLE_SDMA=0`; their after-run checks passed. `rocprofv3` is installed. Two initial direct profiling attempts were refused because layer splitting requires `--serve`; evidence is under `out/handoff-0107/profiles/`. A subsequent server-wrapped h-mmq attempt returned a response, but produced no usable kernel statistics before cooperative shutdown. Its after-run check flagged the enclosing shell because its command line contained the server path; the evidence is `out/handoff-0107/profiles/h-mmq-server/safety.txt`. An independent process and device check after that shell exited found no remaining engine/server and both AMD cards and the NVIDIA card present. Nevertheless, per project policy the reported failed check ends GPU work for this turn: **h-mmq-pf0 profiling was not run**. Top-five kernels therefore cannot be reported.

The overall kernel error query is saved at `out/handoff-0107/kernel-errors.txt`; the kernel emitted AMD workqueue CPU-hog warnings at 19:03, 19:19 and 19:29, and delayed-fput warnings. No non-finite-logits or paused-GPU lines were found in the sweep logs. Individual passing check transcripts were not retained. Model assets were read in place from manifest `model-iq3_xxs`, `pack-iq3_xxs` and the MTP location, plus the first sweep's auto-selected DFlash2 asset; the user's original files were not edited.
