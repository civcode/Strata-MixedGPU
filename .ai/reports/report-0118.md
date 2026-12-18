# Report 0118

**Completed with one failed request.** All nine configurations produced results and all nine after-run checks were normal. On this RTX 4070 Ti SUPER + 2 Radeon AI PRO R9700 machine, the shared memfd expert arena substantially improved the simulated-16-GB 1+1 prompt results; using `auto` rather than `auto:8192` improved the 32K–128K results further. The 16 GB R9700-alone run had one failed chat request and restarted its engine, so its chat result is incomplete and its server session was not uninterrupted. No non-finite logits were found.

Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` and generated `bench-suite` in `.ai/DATA.md`. All runs used MTP, SDMA off, 262,144 context and three quick-suite repetitions per case. The simulated 16 GB host uses `--vram-reserve-mib 17000`; the actual AMD cards have 32 GB. One server start per configuration, not alternating fresh starts: the within-run ranges are descriptive, not confidence intervals. The server reduced the one-AMD 16 GB variants' effective resident K/V to 4096; the two-AMD controls retained 32768. A real 16 GB installation may choose different settings.

## Results

Tok/s: median (min–max). Chat has nine responses, except `r9700-16GB` with eight; agent has 15 follow-up turns. Last column is `arena_mib / expert_slots / prefill_cap / kv_resident` from `machine.engine_info`; for split configurations these are host engine values, not the CUDA front's.

| Configuration | 4K | 16K | 32K | 64K | 128K | Chat | Agent | Engine info |
|---|---|---|---|---|---|---|---|---|
| r9700-16GB | 1392.9 (1357.2–1396.3) | 2761.1 (2746.9–2762.3) | 2735.7 (2735.2–2744.6) | 2791.3 (2784.2–2798.7) | 2753.7 (2746.7–2753.7) | 80.3 (78.0–104.1) | 91.3 (75.7–100.4) | 40925 / 5175 / 16384 / 4096 |
| 1+1-16GB-mmap | 1105.3 (959.3–1166.4) | 2011.4 (2004.5–2012.8) | 2006.9 (1994.4–2007.8) | 2056.8 (2046.2–2058.4) | 2004.8 (2001.9–2020.6) | 72.9 (54.6–95.8) | 87.2 (79.1–102.6) | 0 / 4925 / 8192 / 4096 |
| 1+1-16GB-arena | 1598.1 (1583.1–1599.5) | 2646.1 (2643.0–2658.6) | 2613.7 (1884.5–2617.3) | 2751.8 (2747.2–2761.9) | 2343.0 (2166.4–2684.6) | 92.9 (13.0–118.5) | 100.8 (90.9–110.4) | 40925 / 4926 / 8192 / 4096 |
| 1+1-16GB-arena-auto | 1597.1 (1588.6–1599.9) | 2630.0 (2629.3–2641.6) | 3148.3 (3133.4–3163.1) | 3178.0 (3174.6–3195.1) | 3098.2 (3096.9–3106.7) | 92.4 (87.7–123.4) | 97.9 (84.8–104.2) | 40925 / 4926 / 16384 / 4096 |
| 2xr9700-16GB-serial | 1718.9 (1674.8–1719.5) | 3116.1 (3104.7–3118.2) | 3385.0 (3335.1–3394.6) | 3844.8 (3824.5–3852.1) | 3991.2 (3990.0–4010.3) | 77.2 (73.6–107.3) | 88.0 (72.1–102.0) | 40925 / 13450 / 8192 / 32768 |
| 2xr9700-16GB | 1586.3 (1554.7–1587.8) | 2952.4 (2944.9–2953.3) | 3247.1 (3239.5–3254.2) | 3712.4 (3685.3–3724.9) | 3872.5 (3872.3–3899.4) | 78.7 (68.7–108.9) | 81.9 (64.1–97.5) | 40925 / 13030 / 8192 / 32768 |
| r9700 | 2013.4 (1971.2–2013.7) | 3066.4 (3030.5–3067.6) | 3058.8 (3038.9–3060.4) | 3129.1 (3121.3–3135.1) | 3088.2 (3087.3–3096.8) | 93.6 (84.9–134.3) | 97.0 (80.3–117.0) | 40925 / 14759 / 16384 / 32768 |
| 1+1-arena | 2378.5 (2348.4–2379.9) | 3418.9 (3414.0–3455.0) | 3373.6 (3370.3–3384.2) | 3592.1 (3591.3–3625.1) | 3489.3 (3478.6–3501.2) | 101.8 (98.3–147.0) | 102.9 (77.8–143.5) | 40925 / 13943 / 8192 / 32768 |
| 1+2-arena | 2623.9 (2590.1–2626.6) | 3868.9 (3864.0–3884.9) | 4362.0 (4340.0–4370.6) | 4940.7 (4897.9–4965.0) | 4873.0 (4865.7–4964.9) | 96.0 (31.5–136.9) | 104.2 (90.5–127.1) | 40925 / 16896 / 8192 / 32768 |

## Comparisons

Percentages are differences of medians for 4K / 16K / 32K / 64K / 128K. Where ranges overlap, no measurable difference is claimed by the handoff's criterion.

- 16 GB arena vs mmap: **+44.6 / +31.6 / +30.2 / +33.8 / +16.9%**; prompt ranges apart except 32K. 128K arena had substantial variability.
- 16 GB arena-auto vs arena: **−0.1 / −0.6 / +20.5 / +15.5 / +32.2%**; 4K ranges overlap; the other ranges are apart. Thus the 16K-cap variant was slightly slower at 16K but faster from 32K. Arena-auto vs AMD alone: **+14.7 / −4.7 / +15.1 / +13.9 / +12.5%**, all prompt ranges apart. Decode ranges overlap in these comparisons.
- Two R9700s with 16 GB reserved on each host device vs one limited R9700: serial **+23.4 / +12.9 / +23.7 / +37.7 / +44.9%**; default **+13.9 / +6.9 / +18.7 / +33.0 / +40.6%**. Prompt ranges are apart; decode ranges overlap. The two-device control has a 32K resident K/V window versus 4K for the one-device baseline, so it is not a pure card-count comparison.
- 32 GB 1+1 arena vs same-session R9700: **+18.1 / +11.5 / +10.3 / +14.8 / +13.0%**, prompt ranges apart; decode ranges overlap. Against report 0110's 1+1: **+12.9 / +4.5 / +3.0 / +2.4 / +2.9%**, prompt ranges apart. That baseline is from a previous day and these differences cannot be attributed solely to the arena.
- 32 GB 1+2 arena vs report 0110's 1+2: **+2.3 / +0.1 / +0.2 / +0.6 / −0.2%**, ranges overlap except 4K. Versus report 0110's 2x R9700: **−10.6 / −5.2 / −4.9 / −10.4 / −17.5%**, prompt ranges apart. Cross-day comparisons have the same limitation.

## Arena startup and safety

- `r9700-16GB`, `r9700`, `2xr9700-16GB-serial`, `2xr9700-16GB`: private **40925 MiB** arena; each logged `expert arena: cudaHostRegister PORTABLE ok`, with `MAP_HUGETLB unavailable`. `1+1-16GB-mmap`: host `arena_mib 0`, no shared arena registration.
- `1+1-16GB-arena`, `1+1-16GB-arena-auto`, `1+1-arena`: both engines logged `cudaHostRegister PORTABLE ok; MAP_SHARED file` for the same memfd; one logged `already filled by another engine; the read is skipped`. Each host reports **40925 MiB**.
- `1+2-arena`: same shared memfd and 40925 MiB host arena; one engine logged `cudaHostRegister PORTABLE ok; MAP_SHARED file`, the other `cudaHostRegister of the whole arena FAILED (invalid argument); 48 slices pinned (39 GiB); MAP_SHARED file`. The run completed, but whole-arena registration did not succeed on both engines.
- First run `r9700-16GB`: first chat request failed with engine exit −6; engine's 60-second no-progress watchdog reported a stall while parking the previous conversation, and the server restarted it at 10:55:20. A driver-pause warning of 27,314 ms occurred during an earlier request. The remaining requests completed. This is a failed run component, not a clean nine-request chat sample.
- All nine after-run checks were normal; nine saved scoped kernel logs are empty. Kernel workqueue CPU-hog warnings occurred at 11:09:45 (`amdgpu_amdkfd_restore_userptr_worker`), 11:33:08 (`svm_range_deferred_list_work`) and 11:38:21 (`delayed_fput`). No benchmark, engine or server remained. The memfds were closed after each run; no `/dev/shm` arena file was used.
- Dry-run configs checked host reserve, unchanged front reserve 300, arena options, MTP and SDMA. `test_after_run.py`: 13 passed. Raw configs, reports, per-run state, logs and summary are in `out/handoff-0118/`. No source code was changed.
