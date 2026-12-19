# Report 0128

**Completed after restart.** Across three live pi sessions per variant, 1+1 was 6.9% faster than one R9700 while thinking (ranges overlap) and 8.2% faster while writing tool calls (ranges apart). Neither observed median reaches the 10% bar; answer-phase comparison was not measurable. The initial attempt was killed during model startup by systemd-oomd; the restarted 21 sessions completed with normal after-run checks.

## Results and limitations

All 21 sessions ran to their 15-minute limit, in the requested three-round order, with fresh server starts. Every after-run check was normal, all scoped kernel error logs were empty, and no benchmark process remained. Each first-round variant had writing-phase polls. No non-finite-logit line was found in the engine or server logs. The 21-run phase report completed successfully.

These are live agent trajectories, not identical requests or equivalent validated work. Rates are tokens per second while writing, excluding intervals without new tokens. Entries give the median and range of the three per-session values, with the number of sessions supplying a value; comparisons require all three. Ranges are observed run ranges, not confidence intervals. Answer segments were often absent or short, so answer rates are especially uncertain. Draft accepted and offered counts have separate medians and ranges; they are not a median of per-session acceptance ratios. Stalls are sampled within a phase and can miss pauses across phase boundaries. Logged pause counts and longest pauses are per run; zero means no matching engine warning.

The 16 GB condition is simulated by reserving 17,000 MiB on the AMD host, not a physical 16 GB card. The engine reduced its effective resident KV to 4,096 tokens in that condition, versus 32,768 in the other setup variants. Engine telemetry reported MTP for every run. Despite the configured `--spec 4`, it reported effective spec 12 for nv and 6 for the other setup variants; maxperf reported 5, as configured. These effective differences matter when interpreting the hardware comparisons.

The maxperf third session completed only 18 requests, versus 51 and 72 in its other sessions; its live work differed. Prompt bins describe **new** tokens read, not total context. No request in these runs read 16K or more new tokens, so long-read throughput is not established.

### Throughput, requests, drafts and stalls

| Variant | Thinking tok/s | Tool-call tok/s | Answer tok/s | Requests | Drafts accepted / offered | Stalled seconds (thinking / tool / answer) | Logged pauses: count; max ms |
|---|---|---|---|---|---|---|---|
| nv | 90.5 (87.7–91.6; n=3) | 121.2 (121.0–124.1; n=3) | 88.0 (87.8–93.0; n=3) | 50 (46–56; n=3) | 55697 (51844–56439; n=3) / 75073 (71616–75883; n=3) | 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=3) | 0 (0–0; n=3); 0 (0–0; n=3) |
| r9700 | 88.1 (86.5–92.6; n=3) | 122.5 (119.5–123.0; n=3) | — | 58 (57–61; n=3) | 62090 (58647–62585; n=3) / 81559 (78286–82730; n=3) | 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=3) / — | 1 (1–3; n=3); 354 (247–386; n=3) |
| 2xr9700 | 86.6 (82.1–90.2; n=3) | 139.1 (133.9–141.0; n=3) | 68.0 (68.0–68.0; n=1) | 68 (51–73; n=3) | 66818 (59753–68360; n=3) / 92747 (83958–95383; n=3) | 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=1) | 2 (0–4; n=3); 530 (0–1250; n=3) |
| 1+1 | 94.2 (92.0–96.1; n=3) | 132.6 (131.1–133.3; n=3) | 106.0 (96.0–116.0; n=2) | 50 (49–115; n=3) | 63104 (58688–63920; n=3) / 84374 (78524–84619; n=3) | 0.0 (0.0–2.8; n=3) / 0.0 (0.0–2.8; n=3) / 0.0 (0.0–0.0; n=2) | 1 (1–5; n=3); 5523 (607–10917; n=3) |
| 1+2 | 96.3 (92.1–96.3; n=3) | 148.3 (145.7–151.2; n=3) | 122.0 (100.0–144.0; n=2) | 76 (49–79; n=3) | 66282 (64544–71374; n=3) / 92294 (92156–100406; n=3) | 0.0 (0.0–1.3; n=3) / 0.0 (0.0–0.5; n=3) / 0.0 (0.0–0.0; n=2) | 1 (0–23; n=3); 2588 (0–5367; n=3) |
| 1+1-16GB | 85.0 (83.1–86.5; n=3) | 117.6 (117.5–118.2; n=3) | 90.0 (84.8–94.7; n=3) | 104 (51–110; n=3) | 52583 (52248–58361; n=3) / 70581 (70262–75546; n=3) | 0.0 (0.0–0.5; n=3) / 0.0 (0.0–0.8; n=3) / 0.0 (0.0–0.0; n=3) | 2 (0–7; n=3); 2516 (0–2562; n=3) |
| maxperf | 107.1 (105.2–115.4; n=3) | 157.0 (156.8–161.7; n=3) | 121.7 (92.0–151.4; n=2) | 51 (18–72; n=3) | 50105 (5033–52715; n=3) / 61418 (6433–63000; n=3) | 0.8 (0.0–1.2; n=3) / 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=2) | 3 (2–8; n=3); 4288 (1051–5998; n=3) |

### Phase comparisons

| Comparison | Thinking | Tool call | Answer |
|---|---|---|---|
| 1+1 / r9700 | +6.9% (overlap) | +8.2% (apart) | — (missing phase sample) |
| 1+2 / 2xr9700 | +11.2% (apart) | +6.6% (apart) | — (missing phase sample) |
| 1+1-16GB / 1+1 | -9.8% (apart) | -11.3% (apart) | — (missing phase sample) |
| maxperf / 1+2 | +11.2% (apart) | +5.9% (apart) | — (missing phase sample) |
| 2xr9700 / r9700 | -1.7% (overlap) | +13.6% (apart) | — (missing phase sample) |
| nv / r9700 | +2.7% (overlap) | -1.1% (overlap) | — (missing phase sample) |

### Prompt throughput by new tokens read

| Variant | <1K | 1–4K | 4–16K | 16–64K | 64–128K | 128K+ |
|---|---|---|---|---|---|---|
| nv | 140.1 (137.2–151.5; n=3); requests 122 | 524.7 (489.5–530.5; n=3); requests 19 | 979.4 (941.4–1104.1; n=3); requests 11 | —; requests 0 | —; requests 0 | —; requests 0 |
| r9700 | 299.3 (174.8–337.5; n=3); requests 139 | 1659.7 (1639.8–1741.7; n=3); requests 21 | 2191.2 (2136.7–2391.2; n=3); requests 16 | —; requests 0 | —; requests 0 | —; requests 0 |
| 2xr9700 | 233.0 (232.0–390.4; n=3); requests 153 | 2071.9 (2024.9–2177.4; n=3); requests 26 | 2687.8 (2578.9–2808.9; n=3); requests 13 | —; requests 0 | —; requests 0 | —; requests 0 |
| 1+1 | 180.4 (165.2–181.0; n=3); requests 188 | 1847.6 (1675.0–1929.2; n=3); requests 12 | 2391.9 (2315.3–2522.3; n=3); requests 14 | —; requests 0 | —; requests 0 | —; requests 0 |
| 1+2 | 229.3 (204.8–237.1; n=3); requests 170 | 1824.1 (1652.7–1973.2; n=3); requests 20 | 2390.3 (2331.0–2733.2; n=3); requests 14 | —; requests 0 | —; requests 0 | —; requests 0 |
| 1+1-16GB | 160.4 (154.9–164.2; n=3); requests 230 | 1195.4 (1184.5–1227.3; n=3); requests 24 | 1894.0 (1803.6–1896.1; n=3); requests 11 | —; requests 0 | —; requests 0 | —; requests 0 |
| maxperf | 209.5 (201.0–1258.5; n=3); requests 113 | 2170.5 (1958.6–2281.5; n=3); requests 13 | 2690.7 (2526.5–2840.2; n=3); requests 15 | —; requests 0 | —; requests 0 | —; requests 0 |


## 20:18 memory-pressure incident

At 20:18:56 on 2026-12-18, `systemd-oomd` killed the tmux window’s systemd scope after the parent user service had memory pressure of 70.90%, above its 50% threshold for over 20 seconds. The selected scope used 43.1 GiB and nine processes were killed. The first NVIDIA benchmark was loading its roughly 47 GB expert arena; it had not reached a pi session. `setsid` detached the runner from the terminal but did not move it to a different cgroup, so the benchmark, the agent window and other processes in that scope were killed together. The kernel logged a memory-mapping failure at the same time. This was an involuntary, non-cooperative termination by the OS, not a clean benchmark stop.

The saved `after_run.py end` check for `nv-1` returned normal and its scoped kernel error log was empty. No benchmark process remained. The interrupted attempt is preserved under `out/handoff-0128/crashed-runs-2018/` and `crashed-runner-2018.log`; the stale running summary is not a completed result.

## Restart and limits

The Human User directed reuse of the five report 0109 setup configs and the report 0127 clone’s shipped `data/expert-profile.bin` for maxperf. No setup was rerun and no 0127 engine was rebuilt. The CUDA-only GPU vision helper was built separately in `out/handoff-0128/build-vision-cuda`, from 0127 sources with CUDA 13, sm_89 and 28 jobs; all HIP variants use 0127’s HIP vision helper.

The restart ran in the separate transient user service `strata-bench-0128-retry.service`, not the tmux window scope. Transparent huge pages are disabled for all 21 server/engine runs using `bench_set.py --no-thp`. A watchdog requests cooperative interruption if system-wide memory PSI full avg10 stays at or above 30% for three seconds. These are precautions, not a proven fix: THP-off may reduce compaction, and the watchdog is not guaranteed to beat a sudden OOM. The systemd-oomd policy remains enabled; isolating the service prevents a scope kill from killing the agent window, but does not prevent the service itself being killed. No other user units were protected or sacrificed.

The first service restart loaded the engine and stopped it cooperatively, but failed before starting pi because the systemd user service's PATH did not include `pi`. Its saved after-run check returned normal. That attempt is preserved under `out/handoff-0128/restart-missing-pi/`; the retry passes the invoking PATH to the separate service. The retry completed all 21 sessions.

The runner used `bench_set.py`, checked each run, checked writing-phase polls before round two, and generated `phases.md` over all 21 runs. Its process-group stop sent SIGINT and SIGTERM only, including to pi children. SDMA was disabled in configs and environment. The restart dry run passed. The completed summary, marker, results and full report are in `out/handoff-0128/runs/summary.md`, `out/handoff-0128/runs/finished`, `out/handoff-0128/runs/results/` and `out/handoff-0128/phases.md`.

## Final requested options

Values shown are the source configs, before `bench_set` writes per-run paths and its watchdog setting. `—` means absent. `<0127>`, `<0128>`, `<DATA>`, and `<MODEL>` are the clone, this run, the data folder and the GGUF folder. The `args_written` key mirrors `args`; runtime cwd/log are replaced per run.

| Option | nv | r9700 | 2xr9700 | 1+1 | 1+2 | 1+1-16GB | maxperf |
|---|---|---|---|---|---|---|---|
| `--pack` | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs |
| `--native` | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf |
| `--ple-gguf` | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf |
| `--expert-profile` | <0127>/data/expert-profile.bin | <0127>/data/expert-profile.bin | <0127>/data/expert-profile.bin | <0127>/data/expert-profile.bin | <0127>/data/expert-profile.bin | <0127>/data/expert-profile.bin | <0127>/data/expert-profile.bin |
| `--expert-cache` | auto | auto | auto | auto | auto | auto | auto |
| `--prefill` | auto:16384 | auto:16384 | auto | auto:16384 | auto | auto:16384 | auto |
| `--spec` | 4 | 4 | 4 | 4 | 4 | 4 | 5 |
| `--spec-min-p` | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| `--mtp` | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt |
| `--max-context` | 262144 | 262144 | 262144 | 262144 | 262144 | 262144 | 262144 |
| `--kv` | int8 | int8 | int8 | int8 | int8 | int8 | int8 |
| `--kv-resident` | 32768 | 32768 | 32768 | 32768 | 32768 | 32768 | 0 |
| `--vision` | True | True | True | True | True | True | True |
| `--vram-reserve-mib` | — | 700 | 700 | 700 | 700 | 17000 | 500 |
| `--pipeline-windows` | — | — | — | 0 | 2 | 0 | 2 |
| `--front-exe` | — | — | — | <0127>/engine-front/strata | <0127>/engine-front/strata | <0127>/engine-front/strata | <0127>/engine-front/strata |
| `--front-layers` | — | — | — | 15 | 15 | 15 | 15 |
| `--front-arg` | — | — | — | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] |
| `--mmap-experts` | — | — | — | — | — | — | True |
| `--mtp-max-t` | — | — | — | — | — | — | 2 |
| `--mtp-window` | — | — | — | — | — | — | 16384 |
| `exe` | <0127>/engine-front/strata | <0127>/engine/strata | <0127>/engine/strata | <0127>/engine/strata | <0127>/engine/strata | <0127>/engine/strata | <0127>/engine/strata |
| `backend` | — | hip | hip | hip | hip | hip | hip |
| `gpu` | 0 | 0 | [0, 1] | 0 | [0, 1] | 0 | [0, 1] |
| `gpus_asked` | True | True | True | True | True | True | True |
| `layer_split` | — | — | auto | — | auto | — | auto |
| `drafting` | mtp | mtp | mtp | mtp | mtp | mtp | mtp |
| `draft_vocab` | cjk | cjk | cjk | cjk | cjk | cjk | cjk |
| `parallel` | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `lib_dirs` | ["/usr/local/cuda-13.0/bin", "/usr/local/cuda-13.0/lib64"] | ["/opt/rocm/core-10.1/lib"] | ["/opt/rocm/core-10.1/lib"] | ["/opt/rocm/core-10.1/lib"] | ["/opt/rocm/core-10.1/lib"] | ["/opt/rocm/core-10.1/lib"] | ["/opt/rocm/core-10.1/lib"] |
| `tokenizer` | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer |
| `model_name` | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs |
| `port` | 8080 | 8080 | 8080 | 8080 | 8080 | 8080 | 8081 |
| `vision` | {"exe": "<0128>/build-vision-cuda/bin/strata-vision", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} | {"exe": "<0127>/engine/strata-vision-hip", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} | {"exe": "<0127>/engine/strata-vision-hip", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} | {"exe": "<0127>/engine/strata-vision-hip", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} | {"exe": "<0127>/engine/strata-vision-hip", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} | {"exe": "<0127>/engine/strata-vision-hip", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} | {"exe": "<0127>/engine/strata-vision-hip", "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf", "gpu": true, "max_tokens": 1024, "cpu_exe": "<0127>/engine/strata-vision"} |
| `env` | {"HSA_ENABLE_SDMA": "0"} | {"HSA_ENABLE_SDMA": "0"} | {"HSA_ENABLE_SDMA": "0"} | {"HSA_ENABLE_SDMA": "0"} | {"HSA_ENABLE_SDMA": "0"} | {"HSA_ENABLE_SDMA": "0"} | {"STRATA_MTP_STAGE0": "0", "HSA_ENABLE_SDMA": "0", "HIP_FORCE_DEV_KERNARG": "0"} |

Plain 0109 setup used `auto:8192` prefill and `--mmap-experts` on 1+1, and mmap on 1+2; the other three used `auto` and did not request mmap. For the handoff’s required shared mixed arena, mmap was removed from the mixed setup configs (as in the 0127 setup), and prefill was set to `auto:16384` for nv, r9700, 1+1 and 1+1-16GB, and `auto` for the two-AMD variants. The simulated 16 GB variant has the 17,000 MiB host reserve. Setup’s 1+1 values were used for common options, including the 0127 profile, MTP and vision settings; CUDA and HIP vision executables differ by backend. Plain 0109 nv vision was CPU/300 tokens; all six aligned configs use GPU/1024. Maxperf intentionally keeps mmap, KV resident 0 and its listed speculation and environment differences.

The prior report’s missing-profile statement was superseded by the Human User’s decision.
