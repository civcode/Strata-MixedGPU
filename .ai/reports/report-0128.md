# Report 0128

**In progress; no valid results yet.** The first attempt was killed during model startup by systemd-oomd. A restart is running in a separate user service with a pressure guard; it has not yet established that the mitigation works.

## 20:18 memory-pressure incident

At 20:18:56 on 2026-12-18, `systemd-oomd` killed the tmux window’s systemd scope after the parent user service had memory pressure of 70.90%, above its 50% threshold for over 20 seconds. The selected scope used 43.1 GiB and nine processes were killed. The first NVIDIA benchmark was loading its roughly 47 GB expert arena; it had not reached a pi session. `setsid` detached the runner from the terminal but did not move it to a different cgroup, so the benchmark, the agent window and other processes in that scope were killed together. The kernel logged a memory-mapping failure at the same time. This was an involuntary, non-cooperative termination by the OS, not a clean benchmark stop.

The saved `after_run.py end` check for `nv-1` returned normal and its scoped kernel error log was empty. No benchmark process remained. The interrupted attempt is preserved under `out/handoff-0128/crashed-runs-2018/` and `crashed-runner-2018.log`; the stale running summary is not a completed result.

## Restart and limits

The Human User directed reuse of the five report 0109 setup configs and the report 0127 clone’s shipped `data/expert-profile.bin` for maxperf. No setup was rerun and no 0127 engine was rebuilt. The CUDA-only GPU vision helper was built separately in `out/handoff-0128/build-vision-cuda`, from 0127 sources with CUDA 13, sm_89 and 28 jobs; all HIP variants use 0127’s HIP vision helper.

The restart runs in the separate transient user service `strata-bench-0128-retry.service`, not the tmux window scope. Transparent huge pages are disabled for all 21 server/engine runs using `bench_set.py --no-thp`. A watchdog requests cooperative interruption if system-wide memory PSI full avg10 stays at or above 30% for three seconds. These are precautions, not a proven fix: THP-off may reduce compaction, and the watchdog is not guaranteed to beat a sudden OOM. The systemd-oomd policy remains enabled; isolating the service prevents a scope kill from killing the agent window, but does not prevent the service itself being killed. No other user units were protected or sacrificed.

The first service restart loaded the engine and stopped it cooperatively, but failed before starting pi because the systemd user service's PATH did not include `pi`. Its saved after-run check returned normal. That attempt is preserved under `out/handoff-0128/restart-missing-pi/`; the retry passes the invoking PATH to the separate service. On the retry, `nv-1` reached pi and was recording events and phase polls when checked; it had not yet completed.

The runner uses `bench_set.py`, checks each run, checks writing-phase polls before round two, and generates `phases.md` from available runs on normal completion or handled stop. Its process-group stop sends SIGINT and SIGTERM only, including to pi children. SDMA is disabled in configs and environment. The restart dry run passed. Progress is in `out/handoff-0128/runs/summary.md` and `out/handoff-0128/runner-restart.log`. Until the service finishes, 21 completed results, `finished`, the full phase report and performance conclusions are not established.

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

The prior report’s missing-profile statement was superseded by the Human User’s decision. No throughput, ranges, pause counts or comparison against the 10% bar are claimed until the runs finish.
