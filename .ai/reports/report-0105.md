# Report 0105

**Tier:** 2  
**Status:** Complete  
**Branch:** `release/mixed-split-preview`  
**Base:** `46e85aa1a147`

## Method

Ran the requested four variants, three alternating rounds each, from fresh starts with the installed engine pair and `HSA_ENABLE_SDMA=0`. Hardware: RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700s; IQ3_XXS, MTP, int8 KV, `--prefill auto`, parallel 1. The source config was `out/handoff-0102/source-2.json`; its archive snapshot 0099 model assets were read in place (report 0102). No engine rebuild or source change.

**Important correction to the handoff:** the source config has *no* `--kv-resident` argument, not `--kv-resident 32768`. The server's host INFO reports `kv_resident=0` for all four variants; no KV-streaming startup line appears in any of their logs. Thus `ctx256-kvr0` compares the implicit setting with an explicit zero, not streaming versus no streaming. All variants started and completed without failed requests.

## Results

Medians (min–max) across three starts. Speeds are tokens/s; first-token time is seconds. Slot order is NVIDIA, first AMD, second AMD. A dash in the second table means no decode expert-cache hit-rate line was present, not zero.

| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s | Chat decode tok/s | Agent decode tok/s | Runs | Failed requests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ctx64 | 8,192 | 2,575.8 (2,560.4-2,599.1) | 3,878.9 (3,877.2-3,896.6) | 4,289.2 (4,241.0-4,294.0) | 7.5 (7.5-7.6) | 96.6 (96.0-97.8) | 102.0 (101.0-114.3) | 3 | 0 |
| ctx256 | 8,192 | 2,559.9 (2,523.7-2,570.4) | 3,859.5 (3,850.7-3,876.2) | 4,205.2 (4,201.7-4,291.6) | 7.7 (7.5-7.7) | 84.4 (79.7-84.8) | 96.6 (85.8-100.8) | 3 | 0 |
| ctx256-kvr0 | 8,192 | 2,555.0 (2,539.5-2,556.6) | 3,856.7 (3,847.9-3,867.3) | 4,243.0 (4,242.4-4,287.7) | 7.6 (7.5-7.6) | 85.7 (82.7-86.6) | 96.2 (92.3-97.4) | 3 | 0 |
| ctx256-fres300 | 8,192 | 2,554.5 (2,530.9-2,561.2) | 3,875.7 (3,861.6-3,886.3) | 4,287.1 (4,260.1-4,303.8) | 7.5 (7.5-7.6) | 98.0 (97.2-100.8) | 93.5 (87.1-106.0) | 3 | 0 |

| Variant | Chat drafts accepted % | Expert cache slots per card | Host free VRAM MiB | Decode cache hit % (median, lowest) |
|---|---:|---|---:|---:|
| ctx64 | 57.9 | 7,680, 8,192, 8,704 | 12912 | - |
| ctx256 | 60.2 | 7,513, 8,192, 8,704 | 11748 | - |
| ctx256-kvr0 | 60.9 | 7,513, 8,192, 8,704 | 11748 | - |
| ctx256-fres300 | 59.5 | 7,680, 8,192, 8,704 | 11748 | - |

## Start-up evidence

These are the relevant lines from each variant's first start; logs contain all three starts. The host INFO fields were collected in the corresponding first-run `results.json`; the NVIDIA front INFO lines are also present in the logs. Neither process emitted a KV-streaming line in these runs.

| Variant | Host INFO: context, KV, kv_resident | Front INFO: context, KV, kv_resident |
|---|---|---|
| ctx64 | `context=65536 kv=int8 kv_resident=0` | `context=65536 kv=int8 kv_resident=0` |
| ctx256 | `context=262144 kv=int8 kv_resident=0` | `context=262144 kv=int8 kv_resident=0` |
| ctx256-kvr0 | `context=262144 kv=int8 kv_resident=0` | `context=262144 kv=int8 kv_resident=0` |
| ctx256-fres300 | `context=262144 kv=int8 kv_resident=0` | `context=262144 kv=int8 kv_resident=0` |

Cache lines (the first `expert cache` line is front, the second is first AMD; the split line is second AMD):

```text
ctx64:
strata generate: expert cache 7680 slots, 10.71 GiB of VRAM; policy is
strata generate: expert cache 8192 slots, 13.09 GiB of VRAM; policy is
strata generate: layer split: CUDA1 runs layers 31-47, expert cache 8704 slots (16.17 GiB), 8704 of its 8704 profiled pairs; slot 0 verified

ctx256:
strata generate: expert cache 7513 slots, 10.48 GiB of VRAM; policy is
strata generate: expert cache 8192 slots, 13.09 GiB of VRAM; policy is
strata generate: layer split: CUDA1 runs layers 31-47, expert cache 8704 slots (16.17 GiB), 8704 of its 8704 profiled pairs; slot 0 verified

ctx256-kvr0:
strata generate: expert cache 7513 slots, 10.48 GiB of VRAM; policy is
strata generate: expert cache 8192 slots, 13.09 GiB of VRAM; policy is
strata generate: layer split: CUDA1 runs layers 31-47, expert cache 8704 slots (16.17 GiB), 8704 of its 8704 profiled pairs; slot 0 verified

ctx256-fres300:
strata generate: expert cache 7680 slots, 10.71 GiB of VRAM; policy is
strata generate: expert cache 8192 slots, 13.09 GiB of VRAM; policy is
strata generate: layer split: CUDA1 runs layers 31-47, expert cache 8704 slots (16.17 GiB), 8704 of its 8704 profiled pairs; slot 0 verified
```

## Findings

- `ctx256-fres300` returns chat decode to the 64K level: 98.0 (97.2–100.8) vs 96.6 (96.0–97.8) tok/s; the ranges overlap, so no measurable difference under the requested rule. Against unchanged 256K, 84.4 (79.7–84.8), the ranges are disjoint. Front expert slots increase from 7,513 to 7,680; AMD slots are unchanged. Lowering the reserve reduces NVIDIA VRAM headroom, so it is not a generally safe default without considering other GPU users and workloads.
- Compared with ctx64, prompt speed at all three sizes and agent decode have overlapping ranges with fres300: no measurable difference by the spread rule. Against ctx256, fres300 prompt and agent ranges also overlap. The short-chat improvement correlates with the restored front slots, but these tests do not independently prove the cache mechanism.
- Explicit `--kv-resident 0` has no measurable effect versus the 256K baseline: their chat ranges overlap, and both already report zero. A 32,768-resident streaming variant was not run; this experiment cannot determine the cost of streaming versus non-streaming.

## Safety and artifacts

All 12 after-run device, boot, process and scoped kernel-error checks passed; no benchmark server or engine remained. Successful individual check transcripts were not retained. The overall kernel error query is saved at `out/handoff-0105/kernel-errors.txt`; no workqueue CPU-hog warnings, `paused the GPU`, or `non-finite logits` lines were found in the queried interval / retained logs. Both summary tables, configs, full startup logs and per-run results are under `out/handoff-0105/sweep/`. No tool changes were needed.
