# Report 0119

**Completed.** All 13 configurations returned results and passed their after-run checks. The new server hook created a shared arena in every mixed run. At simulated 16 GB no 1+1 result reached +20% against AMD alone. At 32 GB, 18 front layers reached +22.0% at 4K, with ranges apart; this single quick-suite result alone does not meet the full second-route condition, which also requires 16 GB and an agent session.

Test machine: RTX 4070 Ti SUPER + two Radeon AI PRO R9700, Ryzen 9 9950X. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt`, `bench-suite` in `.ai/DATA.md`. Server/tool code at `0424b96af`; existing 0109 HIP and CUDA mixed engines and HIP-only engine were used. All 13 engine-info responses reported MTP, SDMA was off in each config and environment, context 262144, thinking off. Each configuration had one server start, three suite repetitions, not alternating fresh starts; ranges are descriptive, not confidence intervals. The 16 GB runs simulate a smaller AMD card with a 17000 MiB reservation; their effective resident KV is 4096 vs 32768 at 32 GB. Real 16 GB hardware may choose differently. Speed suite only; no correctness or separate synthetic agent-session test.

## Results

Tok/s, median (minimum–maximum). Chat: nine responses; agent: 15 follow-up turns. Engine info is host `arena_mib / expert_slots / prefill_cap / kv_resident`.

| Run | 4K | 16K | 32K | 64K | 128K | Chat | Agent | arena / slots / cap / KV |
|---|---|---|---|---|---|---|---|---|
| r9700-16GB | 1449.5 (1438.9–1451.3) | 2787.2 (2774.4–2788.9) | 2764.2 (2761.8–2766.6) | 2806.8 (2802.7–2816.7) | 2770.5 (2770.4–2777.9) | 80.3 (74.9–101.9) | 89.9 (75.3–104.0) | 40925 / 5175 / 16384 / 4096 |
| 16GB-fl12 | 1566.2 (1542.0–1566.9) | 2648.3 (2647.2–2667.1) | 3062.4 (3057.1–3066.6) | 3108.3 (3099.0–3112.8) | 3016.3 (3016.0–3032.9) | 89.9 (85.7–119.5) | 94.5 (83.1–112.6) | 40925 / 5042 / 16384 / 4096 |
| 16GB-fl15 | 1595.7 (1585.7–1597.4) | 2625.8 (2625.2–2637.2) | 3133.3 (3117.5–3138.3) | 3173.2 (3171.3–3185.3) | 3085.6 (3085.0–3108.2) | 90.2 (85.3–123.6) | 95.0 (85.1–110.9) | 40925 / 4926 / 16384 / 4096 |
| 16GB-fl18 | 1653.6 (1589.2–1663.4) | 2563.0 (2540.8–2571.2) | 3200.7 (3046.8–3226.2) | 3241.2 (3224.4–3246.4) | 3138.3 (3134.3–3155.8) | 66.6 (60.8–84.3) | 81.1 (64.3–94.0) | 40925 / 4852 / 16384 / 4096 |
| 16GB-fl20 | 1585.1 (1570.0–1594.4) | 2310.8 (2308.7–2312.0) | 2965.9 (2930.1–2967.9) | 2909.3 (2907.5–2910.2) | 2748.0 (2745.3–2754.3) | 64.4 (57.6–83.1) | 77.8 (58.8–93.4) | 40925 / 4819 / 16384 / 4096 |
| r9700 | 2013.1 (1970.2–2018.2) | 3071.3 (3039.8–3072.4) | 3067.0 (3056.4–3067.8) | 3132.0 (3122.6–3139.9) | 3091.7 (3091.5–3098.8) | 93.8 (82.6–131.7) | 99.2 (66.4–125.5) | 40925 / 14759 / 16384 / 32768 |
| fl12 | 2342.6 (2289.0–2345.2) | 2960.5 (2959.3–2980.5) | 3481.5 (3478.5–3482.3) | 3539.7 (3523.6–3544.0) | 3430.9 (3427.2–3443.9) | 101.3 (94.4–143.1) | 104.9 (86.4–118.8) | 40925 / 14222 / 16384 / 32768 |
| fl15 | 2388.3 (2337.0–2393.7) | 2923.4 (2919.6–2948.2) | 3564.6 (3552.0–3567.8) | 3618.1 (3614.6–3633.7) | 3510.1 (3510.1–3531.7) | 103.4 (96.3–145.8) | 107.5 (96.8–125.9) | 40925 / 13943 / 16384 / 32768 |
| fl18 | 2456.5 (2397.3–2461.6) | 2816.1 (2805.2–2825.2) | 3633.1 (3608.7–3658.4) | 3648.8 (3633.4–3684.1) | 3517.9 (3498.9–3545.4) | 89.2 (74.9–128.9) | 99.0 (88.7–111.7) | 40925 / 13703 / 16384 / 32768 |
| fl20 | 2268.7 (2233.8–2280.0) | 2513.6 (2503.9–2534.0) | 3101.2 (3085.3–3109.6) | 3045.8 (3015.3–3048.0) | 2859.3 (2857.3–2864.3) | 88.9 (72.8–120.6) | 94.5 (86.7–107.0) | 40925 / 13608 / 16384 / 32768 |
| fl15-8k | 2381.2 (2351.8–2392.4) | 3400.3 (3399.1–3442.0) | 3353.4 (3348.8–3354.9) | 3587.8 (3579.2–3607.7) | 3471.7 (3470.7–3496.9) | 100.8 (92.8–142.1) | 97.2 (86.9–116.1) | 40925 / 13943 / 8192 / 32768 |
| 2xr9700 | 2959.1 (2827.7–2959.9) | 4103.5 (4080.5–4106.4) | 4617.3 (4614.1–4618.4) | 5558.3 (5438.0–5586.0) | 5924.6 (5908.1–5982.5) | 90.5 (82.6–130.2) | 95.2 (82.0–109.5) | 40925 / 24576 / 8192 / 32768 |
| 1+2 | 2624.2 (555.8–2640.3) | 3894.5 (3877.4–3912.7) | 4406.6 (4397.0–4418.2) | 4943.1 (4935.5–4983.5) | 5004.8 (4956.0–5007.9) | 96.1 (88.8–140.0) | 104.1 (76.8–137.8) | 40925 / 16896 / 8192 / 32768 |

## Comparisons

Percent difference of medians, in table order: 4K / 16K / 32K / 64K / 128K / chat / agent. `*` means ranges overlap; **†** means at least +20% and ranges apart. A single shared server start per variant limits the inference.

**Simulated 16 GB, against r9700-16GB:**
- 16GB-fl12: +8.1% / -5.0% / +10.8% / +10.7% / +8.9% / +12.0% * / +5.1% *
- 16GB-fl15: +10.1% / -5.8% / +13.4% / +13.1% / +11.4% / +12.3% * / +5.7% *
- 16GB-fl18: +14.1% / -8.0% / +15.8% / +15.5% / +13.3% / -17.1% * / -9.8% *
- 16GB-fl20: +9.4% / -17.1% / +7.3% / +3.7% / -0.8% / -19.8% * / -13.5% *

**32 GB, against r9700:**
- fl12: +16.4% / -3.6% / +13.5% / +13.0% / +11.0% / +8.0% * / +5.7% *
- fl15: +18.6% / -4.8% / +16.2% / +15.5% / +13.5% / +10.2% * / +8.4% *
- fl18: +22.0% **†** / -8.3% / +18.5% / +16.5% / +13.8% / -4.9% * / -0.2% *
- fl20: +12.7% / -18.2% / +1.1% / -2.8% / -7.5% / -5.2% * / -4.7% *
- fl15-8k: +18.3% / +10.7% / +9.3% / +14.6% / +12.3% / +7.5% * / -2.0% *

- 32 GB `fl15` 16K chunks vs `fl15-8k`: +0.3% * / -14.0% / +6.3% / +0.8% / +1.1% / +2.6% * / +10.6% *. The 16K prompt is 14% slower; 32K is 6.3% faster, ranges apart. Other overlapping ranges are marked.
- `1+2` vs `2xr9700`: -11.3% / -5.1% / -4.6% / -11.1% / -15.5% / +6.2% * / +9.3% *. The 4K mixed range includes a 555.8 tok/s outlier; see pauses below.
- `1+2` vs report 0118 `1+2-arena`: +0.0 / +0.7 / +1.0 / +0.0 / +2.7 / +0.1 / −0.1%. Prompt ranges overlap except 128K (apart); chat and agent ranges overlap. These are separate sessions, not an alternating comparison.

By median prompt speed, 18 front layers lead at 4K and 32K–128K at both memory settings; 12 leads at 16K. At both settings, 15 layers lead chat and agent decode medians, but decode ranges overlap, so there is no single established best across workloads. Both `fl20` configurations fit and ran, but were slower on most workloads.

## Shared arena

Every mixed run logged the same server line:

> [strata] MixedGPU: one shared expert arena for the host and the front stage (a memory object of the server): the experts are in RAM once

Both engines in every mixed run logged the same shared memfd and the following line appeared once:

> strata generate: shared expert arena: already filled by another engine; the read is skipped

Their registration lines, quoted below with the ephemeral proc path replaced by `<memfd>`, were:

> strata generate: expert arena: cudaHostRegister PORTABLE ok; MAP_SHARED file <memfd> (pack hash checked)
> strata generate: expert arena: mlock; cudaHostRegister of the whole arena FAILED (invalid argument); 48 slices pinned (39 GiB); MAP_SHARED file <memfd> (pack hash checked)

- Both engines logged the first line for `16GB-fl15` and `fl15-8k`.
- One logged each line for `16GB-fl12`, `16GB-fl18`, `16GB-fl20`, `fl12`, `fl15`, `fl18`, `fl20`, and `1+2`. The whole-arena failure fell back to slices; all completed. All mixed runs are valid shared-arena runs, not mmap fallback.

## Safety and run notes

All 13 scoped after-run checks normal; all scoped kernel error logs empty. No benchmark, server, or engine process remained. No failed requests, engine restarts, or non-finite logits in the logs. Pauses below are engine-reported, in milliseconds; “between” means between requests, otherwise during a request. CPU-hog warnings are kernel warning lines attributed by their timestamps between consecutive run starts (there can be a short gap between runs). Raw warning log: `out/handoff-0119/cpu-hog-warnings.log`.

| Run | Driver pauses (ms) | CPU-hog warning lines, time / worker |
|---|---|---|
| r9700-16GB | none | none |
| 16GB-fl12 | none | none |
| 16GB-fl15 | none | none |
| 16GB-fl18 | none | 12:23:47 svm_range_restore_work; 12:23:47 svm_range_restore_work |
| 16GB-fl20 | none | 12:29:13 svm_range_restore_work; 12:29:15 svm_range_restore_work; 12:29:19 svm_range_restore_work; 12:29:59 amdgpu_device_delay_enable_gfx_off; 12:35:05 svm_range_deferred_list_work |
| r9700 | none | 12:35:18 amdgpu_amdkfd_restore_userptr_worker; 12:35:19 amdgpu_amdkfd_restore_userptr_worker; 12:35:19 amdgpu_amdkfd_restore_userptr_worker; 12:35:20 amdgpu_amdkfd_restore_userptr_worker; 12:35:21 amdgpu_amdkfd_restore_userptr_worker; 12:37:51 amdgpu_device_delay_enable_gfx_off; 12:40:17 svm_range_deferred_list_work |
| fl12 | 556 between, 313 during, 682 during | 12:40:35 amdgpu_amdkfd_restore_userptr_worker; 12:40:35 svm_range_restore_work; 12:40:38 svm_range_restore_work |
| fl15 | 5051 between | 12:45:25 amdgpu_amdkfd_restore_userptr_worker; 12:45:26 svm_range_restore_work |
| fl18 | 6127 during | 12:54:44 svm_range_deferred_list_work |
| fl20 | 5570 between, 8214 during, 662 during, 4588 during | none |
| fl15-8k | 115 between | 13:00:51 svm_range_restore_work |
| 2xr9700 | 493 during | 13:05:34 amdgpu_amdkfd_restore_userptr_worker |
| 1+2 | 11747 during, 5810 during, 17003 during | 13:09:13 amdgpu_amdkfd_restore_userptr_worker |

Dry run checked all 13 config copies for host reservation, front-layer count, prefill cap, absence of host `--mmap-experts` and `--shared-expert-arena`, unchanged front-arg pairs, MTP and SDMA. The copied configs retain historical `args_written`, including the old mmap option; the operative `args` and engine launch do not. `out/handoff-0119/summary.md`, `finished`, per-run configs, results, server/engine logs, check states and scoped kernel logs are the local evidence. No code changes were needed.
