# Report 0101

**Tier 1 — Partial.** The one-AMD pipeline's prompt reading is back within 3% of serial on both prompts: **−1.6% at 1,421 tokens and +0.2% at 20,318 tokens**. Greedy correctness, forced undo, conversation restore and the two-AMD smoke passed. The decode condition did not: **126.6 vs 138.5 tok/s** on the 0100 suite (−8.6%). The change is **opt-in** so the 0100 default stays intact. Implementation: `9560d6586`, based on `4178afd2da`.

## Root cause and fix

The 0100 auto planner made each stage fund a separate loan. On one R9700, the first stage's 1,024-slot cache restricted both stages to a 1,024-token chunk although the last cache had 13,584 slots. A traced comparison on the same prompts confirmed the following HIP loans; the CUDA worker kept its own prompt buffers and split incoming rows into chunks of up to 2,048 tokens in the trace.

| Starting layout | HIP chunk ceiling | HIP slots lent, 1,421-token request | HIP slots lent, 20,318-token request |
| --- | ---: | ---: | ---: |
| Serial | 32,768 | 461 | 3,499 |
| 0100 pipeline | 1,024 | 827 + 616 | 827 + 616 |

The short prompt went from one HIP chunk to two; the long one from one to twenty. On the traced short request, refill took 101 ms in serial vs 278 ms in the 0100 pipeline. The same trace pair measured 1,324.1 vs 844.4 prompt tok/s short, 2,812.6 vs 1,553.1 long. Those traced values were not used in the final untraced comparisons.

All changes are guarded in `src/program/generate.cpp`:

- **Layout selection and ring sizing:** `STRATA_MIXED_SHARED_PREFILL=1` enables the shared loan only in the one-visible-AMD pipelined layout. File-mapped expert runs without a RAM complement or prefill head alias qualify. Ring sizing counts the HIP layers only. At 75% or more resident, each of the two rings defaults to 64 slots; explicit `STRATA_SPLIT_RING` still wins.
- **Planning and initial buffers:** Count both prefill layouts against the tail of the larger HIP cache, including two rings, not against the small first cache. Give each path a separate aligned slice; no scratch memory is shared between live stages. When the combined loan cannot fit, use individual loans.
- **Request relayout and restore:** When loan size changes, relayout both slices together. Only the large cache's borrowed slots are marked absent and refilled by the existing path. The smaller cache stays resident. No changes to the loop, sampling, cache protocol, CUDA hand-off or multi-card layout. Setup did not change.

## Final timings and allocation

Qwen3.8-Flash-Next IQ3_XXS, Radeon AI PRO R9700 (32 GB) and RTX 4070 Ti SUPER (16 GB), ROCm 10.1/CUDA 13.0. Three sequential starts per mode, rotating order, same setup-built mixed pair for serial and pipelined, and the option-OFF HIP build from 0099 with matching MMQ options. 32K context limit, penalties and caches off, no trace, `STRATA_IQ_MT_MIN=1`. The 0100 suite was unchanged (prose, Python, counting), followed by a fixed checkout-docs prompt of 20,318 tokens. Suite decode excludes that additional prompt and is total generated tokens / total decode time. Tok/s median [min–max].

| Mode | Prose prompt | Long prompt | Prose decode | Python decode | Counting decode | Suite decode |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| HIP-only, 1× R9700 | 903.3 [895.1–903.5] | 2707.6 [2702.7–2717.1] | 84.6 [84.5–85.0] | 117.9 [117.2–118.7] | 136.2 [135.8–136.7] | 115.0 [114.8–115.5] |
| Serial MixedGPU, RTX 4070 Ti SUPER + 1× R9700 | 1321.6 [1308.2–1325.9] | 2813.3 [2811.2–2814.7] | 102.5 [102.3–103.2] | 143.1 [143.0–145.0] | 160.7 [160.5–161.0] | 138.5 [138.2–138.8] |
| Shared-loan pipeline, same cards | 1300.7 [1297.8–1312.6] | 2819.4 [2805.0–2832.1] | 90.0 [89.4–90.2] | 134.0 [130.1–135.7] | 149.1 [148.5–149.7] | 126.6 [125.6–127.1] |

Long-request decode medians: HIP 95.3 [90.5–105.0], serial 117.2 [117.2–118.8], pipeline 101.4 [100.2–106.6]. Startup cache and chunk ceilings were stable across the final three runs:

| Mode | CUDA front slots | HIP stage slots | HIP chunk ceiling | Maximum HIP loan |
| --- | ---: | ---: | ---: | ---: |
| HIP-only | — | 15,812 (25.70 GiB) | 32,768 | 5,823 |
| Serial MixedGPU | 7,680 (10.71 GiB) | 14,903 (25.85 GiB) | 32,768 | 5,496 |
| Shared-loan pipeline | 7,680 (10.71 GiB) | 1,024 (1.34 GiB) + 13,584 (23.91 GiB) | 8,192 in both stages | 0 + 2,892 (5.16 GiB) |

## Why the decode condition remains open

- On the same two-stage placement and loan, a diagnostic script used vanilla's `STRATA_PIPELINE_SWITCH` to toggle only the decode loop. Prose was **98.6 tok/s** with serial decode and **85.4 tok/s** with overlap (diagnostic, not used in the table). Prompt speed was effectively identical at ~1,284 tok/s and decode cache hits were 98.7% vs 98.5%. Only 12 of 34 logged speculative launches stayed on the guess. Thus the prose loss is not explained by the small cache or extra boundary alone; most of that gap was in the speculative path. Retuning vanilla's speculation is outside scope.
- A same-binary control recovered a **149.2 tok/s** suite median with the old independent loans and ring, vs **127.5** with the pooled loan and 96-slot rings. The final pool keeps the same expert slot counts. The old setup varied (128.9–150.9); the pooled variant did not reliably reach the old fast regime. The timing mechanism of the suite-wide loss was not isolated to one source line.
- A smaller ring alone improved prefill but left a gap on the long read. Owned buffers on both stages achieved 2,864.9 tok/s long but just 45.1 tok/s prose decode in the screen, at the cost of cache capacity. Direct device-memory decode hand-offs and different front-layer counts did not recover suite speed. Moving the first HIP stage to 1, 4 or 6 layers produced occasional fast runs (up to 153.3 tok/s), but the repeated 1- and 6-layer medians were 127.0 and 130.3 tok/s vs 137.8 serial. None of those changes was kept.

## Validation and safety

- Greedy `Paris` and `Earth` matched HIP. `four` was HIP's second choice behind `4` by 0.117 nat. On the 96-token prose probe the first difference was token 61, HIP's second choice by 0.086 nat. This held with `STRATA_PIPELINE_FORCE_MISS=1`, which recorded 35 undo events. The cached dialogue restored 444 tokens, read 25 more and answered `Ash`.
- Copied daily two-AMD config at its original 256K ceiling and with its vision helper: started, used 8,192 and 8,704 HIP cache slots and 7,680 CUDA slots with an 8,192-token HIP chunk, answered text and stopped. No image request, deep one-AMD soak or multi-NVIDIA run was tested.
- `check_launch.py` accepted the new setup-built pair. `check_off_is_vanilla.py`: **6/6**. Mixed CPU CTest **2/2**. Setup and mixed Python tests **1012 passed, 1 skipped**. `git diff --check` passed.
- All GPU jobs ran sequentially with `HSA_ENABLE_SDMA=0`, within budget. No boot change, coredump, new kernel stop signal, non-finite logits or leftover engine. Baseline records included the 15:01 driver initialization/display timeout, 16:03 resume, and earlier AMD restore-worker notices through 20:12. Engine record signals: 292 ms driver pause on the 21:14 forced-miss run and 167 ms on the following two-AMD run. Swap used fell from 819 to 800 MiB. Raw evidence and copies are in the local archive under `0101/`; original run files were left alone.
