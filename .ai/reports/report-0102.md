# Report 0102

**Tier:** 2  
**Status:** Partial — all variants ran three rounds, but the 32K requests for both fixed-chunk 1+1 variants failed.  
**Branch:** `release/mixed-split-preview`  
**Base:** `22853284bded`

## Method

RTX 4070 Ti SUPER + two Radeon AI PRO R9700s; IQ3_XXS, MTP, int8 KV, parallel 1, fresh start for each run. Sequential `strata_bench.py --long --runs 1`, three rounds in the same alternating variant order. `HSA_ENABLE_SDMA=0` throughout. No engine was rebuilt. The input files were the pack, GGUFs and MTP from the read-only local archive snapshot 0099 referred to by the original config, rather than the similarly named current assets in `.ai/DATA.md`. They were used in place.

The working `strata-iq3_xxs.json` had `gpu: 0`, not `[0, 1]`. I copied it to `out/handoff-0102/source-2.json` and invoked setup's `_start` configuration logic with `[0, 1]`, suppressing the actual server launch and the draft-vocabulary refresh. Setup saved the GPU list and automatic layer split to the copy only. The dry run produced eight configs; 2-* had both cards and a front stage, 1-* card 0, no layer split and serial windows, and hip-1 no front options.

The first 24-run sweep retained the source's 32,768 context. The benchmark skipped every 32K prompt because there was not enough context headroom. Its results remain in `out/handoff-0102/`. To measure 32K, I copied the source again, changed only `--max-context` to 65,536, and repeated all 24 runs under `out/handoff-0102/context64k/`. The table below is exclusively the 64K-context sweep; changing context can affect memory allocation, so do not mix the two sweeps. Both sweeps together took about 39 minutes, below the 90-minute budget.

## Results

Median (minimum–maximum) across three starts; speeds in tokens/s, first-token time in seconds. Runs counts starts with a results file, not successful 32K requests. A dash means no successful 32K measurement, not zero.

| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s | Chat decode tok/s | Agent decode tok/s | Runs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2-auto | 8,192 | 2,585.6 (2,584.2-2,587.9) | 3,889.3 (3,877.2-3,894.2) | 4,328.9 (4,254.1-4,335.1) | 7.4 (7.4-7.6) | 97.2 (96.1-98.4) | 106.8 (98.9-109.9) | 3 |
| 2-auto32k | 32,768 | 2,579.4 (2,572.7-2,590.2) | 2,898.1 (2,893.9-2,898.8) | 2,860.3 (2,860.0-2,861.4) | 11.2 (11.2-11.2) | 98.3 (61.1-99.9) | 102.4 (96.4-103.1) | 3 |
| 2-16k | 16,384 | 1,560.2 (1,547.0-1,564.8) | 2,708.2 (2,705.5-2,710.8) | 3,216.2 (3,065.2-3,218.9) | 10.0 (10.0-10.5) | 59.0 (57.4-62.7) | 73.3 (70.3-75.8) | 3 |
| 2-auto32k-fl12 | 32,768 | 2,624.1 (2,580.7-2,632.0) | 2,960.7 (2,960.1-2,963.0) | 2,886.1 (1,057.4-2,920.8) | 11.1 (11.0-30.3) | 94.2 (92.2-98.4) | 99.9 (94.3-101.3) | 3 |
| 1-auto | 32,768 | 2,311.0 (2,182.8-2,320.4) | 2,847.6 (2,847.5-2,848.7) | 2,686.5 (2,251.5-2,817.3) | 12.0 (11.4-14.3) | 97.4 (96.1-99.2) | 99.8 (97.2-106.8) | 3 |
| 1-8k | 8,192 | 2,133.6 (2,130.9-2,142.2) | 3,468.1 (3,466.9-3,469.7) | - | - | 65.0 (64.8-68.8) | 99.1 (96.6-100.0) | 3 |
| 1-16k | 16,384 | 1,500.9 (1,500.0-1,502.5) | 2,692.6 (2,687.7-2,693.2) | - | - | 52.6 (51.9-54.1) | 63.6 (59.4-65.9) | 3 |
| hip-1 | - | 1,867.5 (1,858.6-1,873.4) | 2,939.7 (2,936.2-2,944.5) | 3,080.2 (3,078.8-3,084.5) | 10.4 (10.4-10.4) | 82.5 (81.5-82.8) | 85.1 (82.2-93.2) | 3 |

The 32K prompt contained 32,049 tokens; the 16K prompt 16,058. Each fixed-chunk 1+1 variant failed its 32K request in all three rounds: saving a conversation checkpoint at 16,384 tokens failed because the front stage held 24,576 tokens for 1-8k or 32,042 for 1-16k. These are actual request failures, not start failures. The benchmark exits successfully despite them; the sweep's `Runs` count and `failed` list do not expose this. No 32K speed or first-token comparison is possible for those two variants. Fixing the checkpoint behavior is outside the permitted tool-only scope.

### Effective chunks

All three 64K-context reports for each mixed variant agree. Each hand-off line reads `Hand-off: <memory> MiB shared memory (8 window rows, <rows> prompt rows)`:

| Variant | Hand-off memory MiB | Prompt rows | results.json prefill_cap |
|---|---:|---:|---:|
| 2-auto | 640.8 | 8,192 | 8,192 |
| 2-auto32k | 2560.8 | 32,768 | 32,768 |
| 2-16k | 1280.8 | 16,384 | 16,384 |
| 2-auto32k-fl12 | 2560.8 | 32,768 | 32,768 |
| 1-auto | 2560.8 | 32,768 | 32,768 |
| 1-8k | 640.8 | 8,192 | 8,192 |
| 1-16k | 1280.8 | 16,384 | 16,384 |
| hip-1 | no hand-off | n/a | 32,768 |

## Interpretation and recommendation

- **1+2:** Larger chunks did not improve 16K or 32K reading here: 2-auto read 16K at 3,889 tok/s and 32K at 4,329, versus 2,898/2,860 for auto32k, 2,708/3,216 for fixed 16K and 2,961/2,886 for front-layers 12. Fixed 16K also reduced chat decode from 97.2 to 59.0 and agent decode from 106.8 to 73.3 tok/s. The ranges of auto32k and fl12 decode overlap auto's: no measurable decode difference by this spread rule. Recommend keeping `auto` for 1+2 on this hardware; do not generalize a default change from one machine.
- **1+1:** 8K improved 16K reading from 2,847.6 to 3,468.1 tok/s; 16K chunks reduced it to 2,692.6. Relative to hip-1, 1-8k read 16K faster (3,468.1 vs 2,939.7) and 4K faster (2,133.6 vs 1,867.5), but chat decode was slower (65.0 vs 82.5); agent decode ranges overlap, so no measurable difference. The 32K checkpoint failures block recommending 8K as a general default despite its 16K speed. Keep auto pending a fix and remeasurement.
- These are workload-specific measurements. Fixed chunk size also changed expert cache allocations, so the results do not isolate chunking from cache effects. Some ranges are wide; overlapping ranges mean no measurable difference.

## Safety and logs

The sweep performed its device-count, boot-ID, leftover-process and scoped kernel-error checks after each of 48 runs and did not stop; final process check found no benchmark server or engine. Both AMD cards and the NVIDIA card were present before the sweep. The checker did not retain successful per-run check transcripts; `out/handoff-0102/kernel-errors.txt` retains the overall kernel error query. The kernel reported AMD workqueue CPU-hog warnings at 15:25:50, 15:44:55 and 15:53:18; these are warnings under project policy, not safety stops. No `paused the GPU`, `non-finite logits`, or warning lines were found in the retained per-variant engine logs; these logs are reused across rounds, so only retained material was checked. The 32K checkpoint failures are preserved in each affected results file.

No setup or engine changes were made. Full local configs, per-run reports and JSON, and both summary files remain under `out/handoff-0102/`.
