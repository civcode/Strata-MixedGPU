# Report 0126

**Completed.** On 2× Radeon AI PRO R9700, the single v0.2.34 pi session measured **+10.0% thinking throughput** and **+0.2% tool-call throughput** while writing versus the single 0.2.15 session. No answer-phase percentage can be calculated: v0.2.34 had no usable sampled answer segment. These are different live agent trajectories, not identical requests or repeated A/B starts; the observed differences are not a controlled release-only effect.

## Comparison and limitations

| Phase | 0.2.15 tok/s while writing | 0.2.34 tok/s while writing | Difference | Report 0123 spread |
|---|---:|---:|---:|---:|
| Thinking | 82.6 | 90.9 | +10.0% | 0.8% |
| Tool call | 135.9 | 136.2 | +0.2% | 2.6% |
| Answer | 72.0 | no sample | not measurable | not measurable across three runs |

The 0123 yardstick is the max/min spread across three live sessions on **one** R9700, not measurement uncertainty for these two-card release comparisons. Here the thinking difference exceeds that prior spread and the tool-call difference is below it, but prompts, generated code and phase lengths differ. The tool-call segment interquartile ranges overlap (127.3–144.1 vs 126.6–144.2 tok/s); thinking ranges also overlap (75.7–87.2 vs 83.4–99.2). Answer has only one 0.2 s segment on 0.2.15. The generated applications were not validated as equivalent.

| Release | Completed requests | Largest total prompt | Largest new read | Drafts accepted / offered | pi tool starts: bash / read / write / edit |
|---|---:|---:|---:|---:|---|
| 0.2.15 | 59 | 145,483 | 14,330 | 59,033 / 83,278 (70.9%) | 19 / 3 / 39 / 18 |
| 0.2.34 | 59 | 141,274 | 11,601 | 65,199 / 101,359 (64.3%) | 26 / 4 / 43 / 15 |

Neither session read 16K or more **new** tokens in one request. The live reading sampler captured only one and two usable 1–4K intervals, respectively; the history-bin numbers and complete phase tables follow below. Long-prompt throughput is not established by these live sessions. Each pi session reported six tool-execution errors; these are agent tool results, not hardware safety symptoms. Both ran until the 15-minute limit.

## Engine options and setup

Both engine-info records reported MTP, context 262,144, INT8 KV with 32,768 resident cells, prefill cap 8,192 with two stages, 24,576 expert slots, arena 40,925 MiB, `mtp_max 4`, `spec 6`, `lookup 3` and `spec_min_p 0.50`. Both engine logs chose auto split layers 0–23 / 24–47, pipeline windows 2, and an 8,192-token prompt chunk. Configs specify `--spec 4`, `--prefill auto`, `--vram-reserve-mib 700`, `draft_vocab: cjk`, and SDMA off. GPU identifiers called CUDA0/1 in the HIP logs refer to the two R9700s.

Despite the matching MTP configuration, as in report 0125 the actual draft head covered **106,299 tokens** in 0.2.15 versus **50,150** in v0.2.34. This is a material decode-comparison confound; its cause was not investigated. The 0.2.15 side uses the 0109 HIP engine carrying the project's pinned-snapshot divergence, not a byte-identical upstream build. The v0.2.34 side uses report 0125's clone and engine at `eb6613fa60b2cf8ce565bd240950988ff67baf22`. Engine versions were 0.1.61 and 0.1.84.

The benchmark used pi 1.10.0, local `strata/qwen3.8-flash-next-iq3_xxs`, medium thinking from the copied settings, `--no-extensions --no-session`, and a fresh copy of the same sysgpu template per run. It used the respective release's server and the same telemetry client. Writing-phase polls were present for both releases; no adaptation to `phase_probe.py` was needed. Assets: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` in `.ai/DATA.md`.

## Safety

Both GPU runs had `HSA_ENABLE_SDMA=0` in their config and environment, ran sequentially detached through `bench_set.py`, and had normal after-run checks. Scoped kernel error logs were empty; no non-finite logits or remaining run processes were found. The engine logged driver pauses during requests: 105 / 829 / 130 ms on 0.2.15 and 400 / 243 / 551 / 324 / 114 / 132 / 117 / 137 / 130 / 171 ms on 0.2.34. Sampled generating-phase stalled time was 0.0 s in both; that sampler excludes cross-phase and non-generating intervals and does not disprove the engine warnings. Handoff 0124 was not run.

## Telemetry tables

The following are the `phase_probe.py report` tables. Empty cells indicate no usable sample; segment percentiles use segments of at least two seconds.

### thinking

|  | 2x-0215 | 2x-0234 |
|---|---|---|
| tok/s while writing (as the telemetry script) | 82.6 | 90.9 |
| tok/s including stalls | 82.6 | 90.9 |
| stalled seconds (no new token) | 0.0 | 0.0 |
| segment median tok/s | 81.2 | 89.7 |
| segment 25th percentile | 75.7 | 83.4 |
| segment 75th percentile | 87.2 | 99.2 |
| segment spread (std / mean) | 0.1 | 0.143 |
| segments | 44 | 47 |
| segments of at least 2.0 s | 19 | 30 |
| tokens | 29500 | 24491 |
| seconds | 357.1 | 269.6 |
| runs apart (max / min - 1) | 10.0% |  |

### tool call

|  | 2x-0215 | 2x-0234 |
|---|---|---|
| tok/s while writing (as the telemetry script) | 135.9 | 136.2 |
| tok/s including stalls | 135.9 | 136.2 |
| stalled seconds (no new token) | 0.0 | 0.0 |
| segment median tok/s | 132.3 | 132.2 |
| segment 25th percentile | 127.3 | 126.6 |
| segment 75th percentile | 144.1 | 144.2 |
| segment spread (std / mean) | 0.114 | 0.103 |
| segments | 58 | 54 |
| segments of at least 2.0 s | 37 | 38 |
| tokens | 61999 | 74988 |
| seconds | 456.1 | 550.4 |
| runs apart (max / min - 1) | 0.2% |  |

### answer

|  | 2x-0215 | 2x-0234 |
|---|---|---|
| tok/s while writing (as the telemetry script) | 72.0 |  |
| tok/s including stalls | 72.0 |  |
| stalled seconds (no new token) | 0.0 |  |
| segment median tok/s |  |  |
| segment 25th percentile |  |  |
| segment 75th percentile |  |  |
| segment spread (std / mean) |  |  |
| segments | 1 |  |
| segments of at least 2.0 s | 0 |  |
| tokens | 18 |  |
| seconds | 0.2 |  |

### reading and drafts

|  | 2x-0215 | 2x-0234 |
|---|---|---|
| requests | 59 | 59 |
| requests reading at least 512 new tokens | 15 | 22 |
| median prompt tok/s | 2311.0 | 1981.0 |
| largest prompt (tokens) | 145483 | 141274 |
| drafts accepted / offered | 0.709 | 0.643 |

### prompt tok/s sampled live from /metrics (tokens read between the first and last position seen)

| tokens between positions | 2x-0215 n | 2x-0215 median tok/s | 2x-0215 engine's running mean | 2x-0234 n | 2x-0234 median tok/s | 2x-0234 engine's running mean |
|---|---|---|---|---|---|---|
| <1K | 0 |  |  | 0 |  |  |
| 1-4K | 1 | 2210.0 | 2414.0 | 2 | 4509.0 | 2675.7 |
| 4-16K | 0 |  |  | 0 |  |  |
| 16-64K | 0 |  |  | 0 |  |  |
| 64-128K | 0 |  |  | 0 |  |  |
| 128K+ | 0 |  |  | 0 |  |  |

### prompt tok/s by new tokens read (engine's prompt time)

| new tokens | 2x-0215 n | 2x-0215 median tok/s | 2x-0215 range | 2x-0234 n | 2x-0234 median tok/s | 2x-0234 range |
|---|---|---|---|---|---|---|
| <1K | 45 | 219.6 | 170.6 - 1814.3 | 44 | 261.4 | 173.3 - 1715.7 |
| 1-4K | 7 | 2121.2 | 1947.8 - 2560.0 | 10 | 1989.1 | 1824.4 - 2612.3 |
| 4-16K | 7 | 2639.9 | 2263.3 - 3862.7 | 5 | 2668.7 | 2083.4 - 3091.6 |
| 16-64K | 0 |  |  | 0 |  |  |
| 64-128K | 0 |  |  | 0 |  |  |
| 128K+ | 0 |  |  | 0 |  |  |

Evidence: `out/handoff-0126/summary.md`, `finished`, `phases.md`, and both result folders hold engine records, pi events, telemetry and copied work products. No source code was changed.
