# Report 0103

**Tier:** 2  
**Status:** Complete  
**Branch:** `release/mixed-split-preview`  
**Base:** `69c8e6b0e700`

## Build and check

Built HIP and CUDA engines from the base commit in `build-0103-hip/` and `build-0103-cuda/`, using the hand-build commands in `docs/MIXED_SPLIT.md`, HIP MMQ and prefill MMQ enabled, and 28 jobs. Both builds succeeded; CUDA emitted compiler unreachable-loop warnings. Neither installed engine was replaced and no engine source was changed.

Reused `out/handoff-0102/source-2.json`, with copied variants using 262,144 context and the new engines. The check's `1-8k` completed its 16K and 32K prompts at 3,327.3 and 3,282.6 tok/s, with **zero failed requests**. In report 0102, the 32K request failed in all three 1-8k rounds with a front-stage checkpoint mismatch; the context there was 65,536. Here the two-AMD `2-auto` check also completed with zero failed requests. The subsequent three 1-8k sweep rounds also had no failed requests. This checks these workloads, not every possible checkpoint boundary.

The first two attempted starts refused the handoff's relative front executable path; their logs are saved under `out/handoff-0103/first-attempt/`. Fixed the sweep tool to resolve both executable overrides to absolute paths. Also fixed its failed-request counter: the benchmark's `failures` list already contains the failed requests, so adding the failed request objects counted each twice. Verified against report 0102's failing result (one failure) and this check (zero); Python compilation passed.

## Sweep

NVIDIA RTX 4070 Ti SUPER + one or two Radeon AI PRO R9700s; IQ3_XXS, MTP, int8 KV, parallel 1, three fresh starts per variant in alternating order. 16K and 32K prompts contained 16,058 and 32,049 tokens. Medians (min–max), tok/s except first-token seconds. The rows are hand-off chunk capacities; HIP-only has no hand-off. `Failed requests` sums the benchmark's failure list across rounds.

| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s | Chat decode tok/s | Agent decode tok/s | Runs | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2-auto | 8,192 | 2,574.0 (2,470.9-2,582.4) | 3,874.0 (3,870.8-3,882.2) | 4,128.2 (4,100.0-4,327.1) | 7.8 (7.4-7.9) | 82.5 (81.8-84.5) | 99.7 (94.4-104.3) | 3 | 0 |
| 1-auto | 32,768 | 2,189.1 (2,185.4-2,198.5) | 2,820.0 (2,653.2-2,821.4) | 2,763.1 (2,505.5-2,830.8) | 11.7 (11.4-12.8) | 94.3 (93.0-95.5) | 104.3 (97.0-106.2) | 3 | 0 |
| 1-auto8k | 8,192 | 2,191.0 (2,190.9-2,194.7) | 3,257.3 (3,248.9-3,262.9) | 3,526.5 (3,278.7-3,545.4) | 9.1 (9.1-9.8) | 95.3 (95.3-95.4) | 102.3 (98.6-102.6) | 3 | 0 |
| 1-auto16k | 16,384 | 2,194.0 (2,193.9-2,207.2) | 2,819.7 (2,817.7-2,825.6) | 2,883.1 (2,861.6-2,932.4) | 11.1 (11.0-11.2) | 95.2 (95.0-95.3) | 106.8 (93.9-112.4) | 3 | 0 |
| 1-8k | 8,192 | 1,925.5 (1,924.9-1,926.4) | 3,313.5 (3,306.7-3,323.9) | 3,578.3 (3,575.2-3,580.2) | 9.0 (9.0-9.0) | 61.7 (60.3-63.0) | 88.5 (87.1-98.3) | 3 | 0 |
| hip-1 | - | 1,714.4 (1,705.6-1,723.3) | 2,879.3 (2,879.3-2,892.3) | 3,085.4 (3,067.8-3,087.8) | 10.4 (10.4-10.5) | 80.0 (78.7-80.8) | 85.7 (85.0-93.9) | 3 | 0 |

## Interpretation

- On 1+1, `auto:8192` read both the 16K and 32K prompts faster than `auto`: 3,257.3 vs 2,820.0 and 3,526.5 vs 2,763.1 tok/s, respectively. Their chat and agent decode ranges overlap: no measurable decode difference under the requested spread rule. `auto:16384` has overlapping 16K prompt and decode ranges with auto, hence no measurable difference there; its 32K range is above auto's (2,883.1 vs 2,763.1 median).
- Compared with hip-1, `auto:8192` read 16K at 3,257.3 vs 2,879.3 and 32K at 3,526.5 vs 3,085.4 tok/s; chat decode was 95.3 vs 80.0 and agent decode 102.3 vs 85.7. The respective ranges do not overlap. Fixed 8K has similar prompt speed but substantially lower chat decode.
- Recommend `auto:8192` for this 1+1 hardware and workload, contingent on the fix and further coverage. This is a measurement on one machine, not evidence for a universal default across different GPUs or models; setup itself was not changed.
- For 2-auto, 262K-context medians versus report 0102's 64K-context medians were 2,574.0 vs 2,585.6 (4K), 3,874.0 vs 3,889.3 (16K), and 4,128.2 vs 4,328.9 tok/s (32K). The ranges overlap for each: no measurable prompt difference by the spread rule. Chat decode was lower here, 82.5 (81.8–84.5) vs 97.2 (96.1–98.4); agent decode ranges overlap. The context and engine build both changed, so the chat difference cannot be attributed to the fix alone.

## Safety and artifacts

`HSA_ENABLE_SDMA=0` was set for every GPU process. All after-run checks passed for the two initial refused starts, two check runs, and 18 sweep runs; no benchmark server or engine remained. The checks did not save individual passing transcripts. The overall kernel error query is saved at `out/handoff-0103/kernel-errors.txt`; no scoped errors appeared, and no workqueue CPU-hog warnings appeared in the queried interval. No `paused the GPU`, `non-finite logits`, or warning lines were found in the retained engine logs; logs are reused between rounds. All runs, configs and summaries are under `out/handoff-0103/`. The source config's read-only archive snapshot 0099 pack, GGUFs and MTP were used in place (see report 0102).
