# Report 0110

**Complete.** Five benchmark sets ran sequentially on RTX 4070 Ti SUPER + two Radeon AI PRO R9700 cards, using IQ3_XXS, 262,144 context and the MTP drafter. Engines and setup configs are from handoff 0109; the three clones were fast-forwarded to `85eb461ce` without rebuilding (no engine source changes). The five effective configs are in `out/handoff-0110/configs/`; all set `HSA_ENABLE_SDMA=0` and `drafting: mtp`. Results, logs and safety summaries are in `out/handoff-0110/`. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` and generated `bench-suite` in `.ai/DATA.md`.

Each cell is tok/s, **median (min–max)**. Five fresh prompts per size; chat is 15 responses and agent decode 25 follow-up turns. These are repeated requests in one fresh server session per configuration, not alternating fresh server starts; ranges are descriptive, not confidence intervals. The suite measures speed, not answer correctness.

| Configuration | 4K | 16K | 32K | 64K | 128K | Chat decode | Agent decode | Drafter / failed requests |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2x R9700 | 2933.6 (2805.8–2935.1) | 4079.3 (4055.3–4083.8) | 4587.4 (4571.0–4616.8) | 5513.0 (5408.9–5576.6) | 5910.1 (5906.7–5966.0) | 92.4 (86.1–132.4) | 97.9 (71.7–110.7) | MTP draft layer / 0 |
| NVIDIA + 2x R9700 | 2564.8 (2531.8–2609.9) | 3863.3 (3860.8–3874.2) | 4354.1 (4275.7–4367.9) | 4912.3 (4899.4–4942.2) | 4883.7 (4879.1–4952.3) | 98.8 (77.3–138.5) | 104.4 (85.8–129.3) | MTP draft layer / 0 |
| R9700 GPU 0 | 2005.9 (1945.8–2010.5) | 3068.4 (3042.6–3072.2) | 3059.4 (3048.4–3066.3) | 3144.4 (3130.2–3152.5) | 3080.5 (3061.2–3103.5) | 95.8 (84.0–137.4) | 98.2 (83.0–108.9) | MTP draft layer / 0 |
| NVIDIA + R9700 GPU 0 | 2107.5 (1880.1–2130.2) | 3272.6 (3224.4–3284.9) | 3276.3 (3096.3–3284.0) | 3508.1 (3498.2–3523.0) | 3391.0 (3379.8–3420.6) | 100.7 (81.1–142.5) | 105.5 (86.4–122.3) | MTP draft layer / 0 |
| NVIDIA only | 657.0 (656.4–658.4) | 2187.4 (2183.3–2193.3) | 2206.8 (2193.4–2209.6) | 2205.3 (2201.0–2207.0) | 2149.5 (2146.9–2156.6) | 90.4 (72.6–111.9) | 106.3 (76.7–119.7) | MTP draft layer / 0 |

## Comparisons and limits

- Against 2x R9700, NVIDIA + 2x R9700 is slower at every prompt size: median differences −13%, −5%, −5%, −11%, −17% at 4K through 128K respectively; ranges do not overlap. Chat and agent decode ranges overlap: **no measurable difference** by the handoff's criterion.
- Against one R9700, NVIDIA + one R9700 is faster at 16K, 32K, 64K and 128K (median +7%, +7%, +12%, +10%; non-overlapping ranges). At 4K and for both decode measures ranges overlap: **no measurable difference**.
- Cross-comparison: NVIDIA + 2x R9700 has higher prompt rates than one R9700 at all five sizes; NVIDIA + one R9700 has lower prompt rates than 2x R9700 at all five sizes. Decode ranges overlap in both cross-comparisons.
- Both mixed configurations ran the HIP engine built with `STRATA_MMQ=OFF` and completed all 70 recorded requests each, with no `non-finite logits` found in the archived server or mixed-engine logs. This establishes successful completion of this speed workload, not general numerical correctness.

## Execution and safety

`bench_set.py` dry run succeeded and the five config copies were checked. Its after-run check reported normal after every benchmark: devices and boot unchanged, no remaining engines or servers, and no scoped kernel errors. Per-run durations including load were 5.5, 6.3, 8.4, 7.8 and 12.8 minutes (about 41 minutes total). GPU-pause warnings were present in engine logs; these are warnings, not safety stops. Full server logs were copied into `out/handoff-0110/server-logs/` because the benchmark initially writes them to a temporary directory; the copied engine logs contain both runs for their respective clone and may include prior-run lines.

The seven `test_after_run.py` unittest checks passed. A preliminary attempt to invoke pytest could not run because pytest is not installed; the documented unittest invocation passed. No source changes were made. Setup and engine configuration details, including PCIe link and CMake values, are in `.ai/reports/report-0109.md`.
