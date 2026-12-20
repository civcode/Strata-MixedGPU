# Report 0133

**Partial: the memory-pressure watchdog stopped the third NVIDIA pi startup; no GPU jobs were started after that stop.** The lookup check, both RAM preflights, all three prompt benches and two pi rounds ran. One pi session ended on its own after 31 seconds; it was not retried. The third round and the added 16- and 17-front-layer GPU runs were not run. The watchdog is a precautionary stop, not an abnormal after-run result: the interrupted run's check was normal, the kernel error excerpt was empty, the devices responded, and no benchmark process remained.

## Run conditions and stop

RTX 4070 Ti SUPER, two Radeon AI PRO R9700, Ryzen 9 9950X, 60.5 GiB RAM; model `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj` and `bench-suite` in `.ai/DATA.md`. The 0131 engines (commit `7e7826bd2`) and 0127 vision executables were used. All GPU jobs ran sequentially, detached in a separate transient user service through `bench_set.py`, with `HSA_ENABLE_SDMA=0` in the environment and every config, `--no-thp`, the PSI watchdog, and cooperative process-group stops. The service was passed the PATH containing pi. The watchdog is not protection against a sudden OOM.

The 12-token lookup quick check passed and its after-run check was normal. At ready, the CPU-vision RAM-arena preflights had MemAvailable **8.32 GiB** (NVIDIA) and **7.85 GiB** (1+1), above the 4 GiB stop limit. The third NVIDIA pi startup later reached memory PSI full avg10 35.65% for the watchdog's three consecutive samples; the watchdog sent SIGINT, the server stopped cooperatively, and the after-run check was normal. The scoped kernel logs for the completed and interrupted runs were empty. Swap peaked at 5,061 MiB during the second `lt12` pi run; this is a warning, not itself an error.

All ten started pi sessions are recorded below. Nine reached 15 minutes; `1+1-16GB-fair-1` exited 0 after 0.52 minutes, with only three requests and very short writing segments. The first-round phase-poll check passed, but that early run is not comparable to a full session. Phase and system reports over all available data, including the interrupted startup, are at `out/handoff-0133/phases.md` and `out/handoff-0133/systems.md`. No third-round or front-layer measurement is claimed.

## Effective settings

The server reports MTP, `lookup=3` (its lookup mechanism indicator), 262144 context and int8 KV throughout. Both fair configs report `spec=6`, `mtp_max=4`, prompt cap 16384; NVIDIA alone keeps 32768 resident KV and 5,499 expert slots, while 1+1 reduces the requested 32768 to **4096** KV cells and has 5,692 host slots plus 7,680 front slots. The 1+1 front uses layers 0–14; its peak sampled 4070 VRAM was 14,365 MiB, versus 15,871 MiB for NVIDIA alone. CPU vision was selected for both.

Maxperf `lt0` reports `spec=5`, `mtp_max=2`, resident KV 0, prompt cap 8192; host slots 16,896 (8,192 and 8,704), front 7,680, and GPU vision. `lt8` and `lt12` both report host `spec=8`, `mtp_max=2`, KV 0 and prompt cap 8192. **The host explicitly clamps a layer split's `--lookup-max-t 12` to 8**; the front log separately lists a 12-row window, so do not treat these as fully identical or as a validated 12-row host test. `lt0` means no explicit lookup-max argument, not lookup disabled. Configs are in `out/handoff-0133/configs/`; the added fl16/fl17 files differ from fair 1+1 only in `--front-layers`, but were not run.

## Prompt bench

Each column is one fresh server, with three fresh prompts per length and three suite runs. Values are median (min–max), tok/s; chat is nine responses and agent decode 15 follow-up turns. Ranges are within this one server start, not across fresh starts. The 16 GB condition is simulated by 17,000 MiB host reserve. All lengths completed; this is a speed test, not a correctness test.

| Metric | NVIDIA alone | 1+1, 15 front layers | maxperf lt0 | 1+1 vs NVIDIA |
|---|---:|---:|---:|---:|
| 4K | 663.9 (659.3–666.0) | 1587.3 (1513.7–1638.1) | 2535.0 (2468.2–2574.5) | +139.1%, apart |
| 16K | 2199.2 (2167.8–2209.6) | 2669.0 (2617.7–2680.0) | 3791.1 (3766.8–3884.6) | +21.4%, apart |
| 32K | 2215.1 (2202.0–2222.9) | 3183.7 (3107.9–3184.2) | 4631.1 (3657.9–4689.3) | +43.7%, apart |
| 64K | 2215.6 (2207.9–2222.7) | 3216.2 (3049.7–3218.1) | 5213.6 (5196.6–5290.1) | +45.2%, apart |
| 128K | 2166.0 (2162.9–2169.8) | 3115.3 (3105.6–3121.5) | 5312.3 (5310.1–5378.6) | +43.8%, apart |
| Chat decode | 94.1 (72.9–112.8) | 89.8 (78.8–124.6) | 90.6 (83.6–103.5) | −4.6%, overlap |
| Agent decode | 103.3 (85.9–116.9) | 96.0 (82.5–112.0) | 93.2 (86.2–109.6) | −7.1%, overlap |

## Pi agent work

Two fresh starts per variant only; values below are the two individual sessions, not three-run benchmark conclusions. Thinking / tool rates are from phase telemetry, excluding zero-token stalls. Effective 35/65 is `0.35 × thinking + 0.65 × tool` with each phase's stalled time included (a **time** mix, not token mix). Sessions follow different live trajectories. The 1+1 first session is too short for a meaningful rate; its 72 thinking and 83 tool tokens are shown only as an early-ended observation.

| Variant | Thinking tok/s, runs 1 / 2 | Tool tok/s, runs 1 / 2 | 35/65 effective, runs 1 / 2 |
|---|---:|---:|---:|
| nv-fair | 90.6 / 90.4 | 123.2 / 125.0 | 111.8 / 112.9 |
| 1+1-16GB-fair | 95.9* / 79.1 | 110.7* / 108.9 | 105.5* / 98.4 |
| maxperf-lt0 | 110.2 / 104.7 | 160.3 / 157.5 | 142.6 / 138.8 |
| maxperf-lt8 | 104.0 / 100.1 | 157.1 / 155.8 | 138.3 / 136.1 |
| maxperf-lt12 | 103.8 / 106.5 | 158.1 / 154.7 | 139.1 / 137.1 |

\* 31-second session, not a stable measurement. Two-run median (range), in thinking / tool / effective order: NVIDIA **90.5 (90.4–90.6) / 124.1 (123.2–125.0) / 112.4 (111.8–112.9)**; 1+1 **87.5 (79.1–95.9) / 109.8 (108.9–110.7) / 102.0 (98.4–105.5)**, including the unrepresentative early run; lt0 **107.5 (104.7–110.2) / 158.9 (157.5–160.3) / 140.7 (138.8–142.6)**; lt8 **102.1 (100.1–104.0) / 156.5 (155.8–157.1) / 137.2 (136.1–138.3)**; lt12 **105.2 (103.8–106.5) / 156.4 (154.7–158.1) / 138.1 (137.1–139.1)**. In the one full fair 1+1 session, thinking/tool/effective were about −12.9% / −12.3% / −12.4% against the two NVIDIA session medians; the incomplete session and missing third round preclude a run-spread conclusion. Lookup 8 and 12 effective medians were −2.5% and −1.8% versus lt0: lt8's two observed effective rates were below both lt0 rates, while lt12 overlapped. Two sessions are insufficient for a benchmark finding. `agent_table.py normalized` requires identical request sequences and synthetic-session `requests.jsonl`; live pi trajectories have neither, so normalized session time for the same work cannot validly be computed. The 35/65 rate is not a substitute for that measure.

### Added front-layer comparison

15 layers versus NVIDIA is in the two tables above; 16 and 17 were not run after the watchdog stop. Their prompt speed, pi rates, normalized time, energy, expert slots and VRAM use are unknown. No 16/17-vs-15 or 16/17-vs-NVIDIA conclusion is possible. The additional 150-minute budget was not used.

## Power and heat

`system_probe.py report` returned zero generated tokens for the current phase-history format, so its J/token fields are blank. The pi values below instead divide *whole-run* sampled GPU energy, including startup, idle cards and shutdown, by generated tokens in completed engine request lines; an in-flight reply may be omitted. This is a rough energy-per-completed-generated-token, not phase-only or per-card efficiency. CPU package energy was unavailable (no readable RAPL package counter), so GPUs+CPU cannot be reported. Prompt-only energy cannot be separated from warmup, chat, decode and startup with these probe files; J/prompt-token is not measured. The 31-second session is especially distorted by startup.

| Run | GPU energy kJ | Completed generated tokens | Approx. J/token | Pause lines / longest ms |
|---|---:|---:|---:|---:|
| nv-fair-1 / -2 | 197.07 / 200.91 | 87946 / 90862 | 2.24 / 2.21 | 0 / 0; 0 / 0 |
| 1+1-fair-1 / -2 | 7.03 / 276.28 | 383 / 76526 | 18.36 / 3.61 | 2 / 1103; 13 / 5763 |
| lt0-1 / -2 | 492.52 / 482.38 | 113985 / 110006 | 4.32 / 4.39 | 6 / 7320; 12 / 5917 |
| lt8-1 / -2 | 487.87 / 497.00 | 111229 / 113275 | 4.39 / 4.39 | 9 / 6213; 8 / 6405 |
| lt12-1 / -2 | 485.32 / 479.50 | 109912 / 111702 | 4.42 / 4.29 | 21 / 4077; 13 / 15757 |

Pause counts are logged driver-paused-time lines, not necessarily single continuous stalls. No non-finite logits or `window never finished` line was found in the started pi or prompt engine logs. Prompt runs had pause count / longest ms: NVIDIA 0 / 0, 1+1 8 / 3545, lt0 26 / 5641. The lookup check and preflights also passed their after-run checks. The two R9700s in the six maxperf pi runs averaged 78.3–83.9°C versus 86.9–90.7°C junction; their busy-clock averages were 3099.6–3132.4 versus 3060.8–3080.7 MHz: the hotter card had the lower busy average in each run, but workloads and power differ, so this does not establish thermal throttling. Peak instantaneous power readings sometimes exceed the configured cap; the sensor's averaging and sampling need not match the cap window.

The following per-run sensor table includes startup and shutdown. Card labels A and B are the first and second R9700; N is the 4070. Temperatures are AMD junction / NVIDIA core; clock is minimum observed when utilisation was at least 50%; held is NVIDIA's reported clock-limit reasons, percent of all sampled times. Fan is percent. `—` means not available or no busy sample. All values are averages / peaks except clock and held.

| Run | Card | Power W avg/peak | Util % avg/peak | Temp °C avg/peak | Clock MHz busy min | Fan % avg/peak | Held % |
|---|---|---:|---:|---:|---:|---:|---:|
| quick/1+1-16GB-fair | A | 199.8 / 476.0 | 70.6 / 100.0 | 75.5 / 98.0 | 1722.0 | 46.9 / 56.9 | — |
| quick/1+1-16GB-fair | B | 12.6 / 19.0 | 0.4 / 9.0 | 31.1 / 32.0 | — | 24.7 / 24.7 | — |
| quick/1+1-16GB-fair | N | 99.2 / 230.6 | 33.7 / 100.0 | 49.1 / 66.0 | 2640.0 | 33.5 / 67.0 | 0.6 |
| quick/maxperf-lt0 | A | 118.0 / 409.0 | 39.4 / 100.0 | 67.8 / 96.0 | 1694.0 | 35.7 / 52.9 | — |
| quick/maxperf-lt0 | B | 131.8 / 323.0 | 46.0 / 100.0 | 62.6 / 102.0 | 1649.0 | 37.5 / 46.7 | — |
| quick/maxperf-lt0 | N | 121.4 / 234.7 | 42.8 / 100.0 | 53.4 / 70.0 | 2640.0 | 33.3 / 48.0 | 6.2 |
| quick/nv-fair | A | 10.1 / 12.0 | 0.0 / 1.0 | 33.3 / 36.0 | — | 24.7 / 24.7 | — |
| quick/nv-fair | B | 12.0 / 13.0 | 0.0 / 0.0 | 31.9 / 35.0 | — | 24.7 / 24.7 | — |
| quick/nv-fair | N | 163.5 / 245.8 | 95.2 / 100.0 | 58.1 / 72.0 | 2595.0 | 60.6 / 100.0 | 17.5 |
| pi-first/1+1-16GB-fair-1 | A | 54.1 / 338.0 | 20.3 / 100.0 | 42.0 / 82.0 | 1965.0 | 25.4 / 28.6 | — |
| pi-first/1+1-16GB-fair-1 | B | 13.1 / 18.0 | 1.1 / 7.0 | 32.0 / 33.0 | — | 24.7 / 24.7 | — |
| pi-first/1+1-16GB-fair-1 | N | 50.4 / 229.7 | 8.1 / 100.0 | 43.8 / 66.0 | 2790.0 | 24.0 / 43.0 | 7.8 |
| pi-first/maxperf-lt0-1 | A | 175.6 / 346.0 | 80.1 / 100.0 | 78.3 / 91.0 | 1958.0 | 41.6 / 51.8 | — |
| pi-first/maxperf-lt0-1 | B | 226.6 / 349.0 | 77.0 / 100.0 | 87.0 / 104.0 | 1827.0 | 62.0 / 80.0 | — |
| pi-first/maxperf-lt0-1 | N | 116.8 / 216.0 | 34.8 / 100.0 | 54.0 / 69.0 | 2640.0 | 29.5 / 43.0 | 4.9 |
| pi-first/maxperf-lt12-1 | A | 176.0 / 357.0 | 80.8 / 100.0 | 83.1 / 98.0 | 1641.0 | 42.2 / 51.8 | — |
| pi-first/maxperf-lt12-1 | B | 227.8 / 346.0 | 77.4 / 100.0 | 89.5 / 104.0 | 641.0 | 65.1 / 77.6 | — |
| pi-first/maxperf-lt12-1 | N | 118.5 / 221.5 | 35.3 / 100.0 | 53.7 / 69.0 | 2775.0 | 32.5 / 45.0 | 0.7 |
| pi-first/maxperf-lt8-1 | A | 176.1 / 336.0 | 80.7 / 100.0 | 83.3 / 97.0 | 1705.0 | 42.4 / 51.8 | — |
| pi-first/maxperf-lt8-1 | B | 230.1 / 349.0 | 78.0 / 100.0 | 89.7 / 105.0 | 1666.0 | 66.0 / 80.0 | — |
| pi-first/maxperf-lt8-1 | N | 119.1 / 238.0 | 35.3 / 100.0 | 53.9 / 69.0 | 2640.0 | 33.8 / 43.0 | 0.4 |
| pi-first/nv-fair-1 | A | 12.0 / 21.0 | 1.0 / 23.0 | 40.4 / 60.0 | — | 24.7 / 36.9 | — |
| pi-first/nv-fair-1 | B | 13.2 / 22.0 | 0.9 / 10.0 | 36.8 / 54.0 | — | 24.9 / 45.9 | — |
| pi-first/nv-fair-1 | N | 186.6 / 233.8 | 94.6 / 100.0 | 62.3 / 69.0 | 2640.0 | 48.0 / 53.0 | 0.6 |
| pi-rest/1+1-16GB-fair-2 | A | 217.2 / 363.0 | 85.6 / 100.0 | 83.0 / 93.0 | 2034.0 | 44.6 / 51.8 | — |
| pi-rest/1+1-16GB-fair-2 | B | 13.1 / 18.0 | 1.0 / 13.0 | 33.4 / 34.0 | — | 24.7 / 24.7 | — |
| pi-rest/1+1-16GB-fair-2 | N | 67.3 / 226.1 | 19.1 / 100.0 | 43.1 / 61.0 | 2640.0 | 30.1 / 45.0 | 0.3 |
| pi-rest/maxperf-lt0-2 | A | 171.1 / 315.0 | 78.4 / 100.0 | 81.6 / 97.0 | 1780.0 | 41.6 / 51.0 | — |
| pi-rest/maxperf-lt0-2 | B | 223.1 / 332.0 | 76.0 / 100.0 | 86.9 / 104.0 | 1743.0 | 62.2 / 80.8 | — |
| pi-rest/maxperf-lt0-2 | N | 114.3 / 219.0 | 34.1 / 100.0 | 52.7 / 67.0 | 2640.0 | 31.2 / 43.0 | 2.6 |
| pi-rest/maxperf-lt12-2 | A | 174.0 / 329.0 | 79.2 / 100.0 | 82.9 / 95.0 | 1318.0 | 41.9 / 51.0 | — |
| pi-rest/maxperf-lt12-2 | B | 222.9 / 342.0 | 76.0 / 100.0 | 88.2 / 104.0 | 1574.0 | 64.9 / 78.8 | — |
| pi-rest/maxperf-lt12-2 | N | 117.1 / 218.6 | 34.7 / 100.0 | 53.9 / 68.0 | 2640.0 | 31.7 / 42.0 | 1.1 |
| pi-rest/maxperf-lt8-2 | A | 179.9 / 327.0 | 82.6 / 100.0 | 83.9 / 97.0 | 1662.0 | 43.2 / 52.9 | — |
| pi-rest/maxperf-lt8-2 | B | 234.0 / 357.0 | 79.4 / 100.0 | 90.7 / 104.0 | 1618.0 | 67.3 / 80.0 | — |
| pi-rest/maxperf-lt8-2 | N | 120.7 / 218.8 | 35.9 / 100.0 | 54.3 / 66.0 | 2775.0 | 32.6 / 42.0 | 0.3 |
| pi-rest/nv-fair-2 | A | 12.3 / 23.0 | 0.9 / 10.0 | 43.4 / 70.0 | — | 24.8 / 42.7 | — |
| pi-rest/nv-fair-2 | B | 13.4 / 24.0 | 0.9 / 12.0 | 35.7 / 56.0 | — | 28.2 / 73.7 | — |
| pi-rest/nv-fair-2 | N | 187.5 / 232.8 | 93.6 / 100.0 | 62.8 / 69.0 | 2700.0 | 48.4 / 54.0 | 0.8 |
| pi-rest/nv-fair-3 | A | 13.8 / 21.0 | 0.8 / 8.0 | 65.6 / 67.0 | — | 24.7 / 24.7 | — |
| pi-rest/nv-fair-3 | B | 15.1 / 20.0 | 0.6 / 4.0 | 46.2 / 48.0 | — | 54.0 / 56.9 | — |
| pi-rest/nv-fair-3 | N | 40.1 / 48.9 | 4.1 / 70.0 | 42.5 / 44.0 | 2820.0 | 24.3 / 30.0 | 2.9 |

## Source config options

All source keys and engine options, before bench_set replaces runtime cwd/log, sets `engine_silence_s=0` and writes per-run copies. Paths are abbreviated: `<DATA>` and `<MODEL>` are the manifest locations, `<0127>`, `<0128>`, `<0131>` are handoff folders, `<CUDA>` and `<ROCM>` are toolkit folders; `—` means absent. Repeated `--front-arg` values retain order. `lt0` has no explicit lookup flag. The fl16/fl17 configs are not measured.

| Option | nv-fair | 1+1-16GB-fair | maxperf-lt0 | maxperf-lt8 | maxperf-lt12 | 1+1-16GB-fair-fl16 | 1+1-16GB-fair-fl17 |
|---|---|---|---|---|---|---|---|
| `--expert-cache` | auto | auto | auto | auto | auto | auto | auto |
| `--expert-profile` | <0127>/mixed/data/expert-profile.bin | <0127>/mixed/data/expert-profile.bin | <0127>/mixed/data/expert-profile.bin | <0127>/mixed/data/expert-profile.bin | <0127>/mixed/data/expert-profile.bin | <0127>/mixed/data/expert-profile.bin | <0127>/mixed/data/expert-profile.bin |
| `--front-arg` | — | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] | ["--vram-reserve-mib", "300"] |
| `--front-exe` | — | <0131>/mixed/build-front-cuda/strata | <0131>/mixed/build-front-cuda/strata | <0131>/mixed/build-front-cuda/strata | <0131>/mixed/build-front-cuda/strata | <0131>/mixed/build-front-cuda/strata | <0131>/mixed/build-front-cuda/strata |
| `--front-layers` | — | 15 | 15 | 15 | 15 | 16 | 17 |
| `--kv` | int8 | int8 | int8 | int8 | int8 | int8 | int8 |
| `--kv-resident` | 32768 | 32768 | 0 | 0 | 0 | 32768 | 32768 |
| `--lookup-max-t` | 6 | 6 | — | 8 | 12 | 6 | 6 |
| `--max-context` | 262144 | 262144 | 262144 | 262144 | 262144 | 262144 | 262144 |
| `--mmap-experts` | — | — | true | true | true | — | — |
| `--mtp` | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt | <DATA>/mtp/rt |
| `--mtp-max-t` | 4 | 4 | 2 | 2 | 2 | 4 | 4 |
| `--mtp-window` | — | — | 16384 | 16384 | 16384 | — | — |
| `--native` | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf |
| `--pack` | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs | <DATA>/packs/iq3_xxs |
| `--pipeline-windows` | — | 0 | 2 | 2 | 2 | 0 | 0 |
| `--ple-gguf` | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf | <MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf |
| `--prefill` | auto | auto:16384 | auto | auto | auto | auto:16384 | auto:16384 |
| `--spec` | 4 | 4 | 5 | 5 | 5 | 4 | 4 |
| `--spec-min-p` | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| `--vision` | true | true | true | true | true | true | true |
| `--vram-reserve-mib` | 300 | 17000 | 500 | 500 | 500 | 17000 | 17000 |
| `backend` | — | hip | hip | hip | hip | hip | hip |
| `cwd` | — | — | <0127>/mixed | <0127>/mixed | <0127>/mixed | — | — |
| `draft_vocab` | cjk | cjk | cjk | cjk | cjk | cjk | cjk |
| `drafting` | mtp | mtp | mtp | mtp | mtp | mtp | mtp |
| `env` | {"HSA_ENABLE_SDMA": "0"} | {"HSA_ENABLE_SDMA": "0", "STRATA_WINDOW_WAIT_MS": "120000"} | {"HIP_FORCE_DEV_KERNARG": "0", "HSA_ENABLE_SDMA": "0", "STRATA_MTP_STAGE0": "0", "STRATA_WINDOW_WAIT_MS": "120000"} | {"HIP_FORCE_DEV_KERNARG": "0", "HSA_ENABLE_SDMA": "0", "STRATA_MTP_STAGE0": "0", "STRATA_WINDOW_WAIT_MS": "120000"} | {"HIP_FORCE_DEV_KERNARG": "0", "HSA_ENABLE_SDMA": "0", "STRATA_MTP_STAGE0": "0", "STRATA_WINDOW_WAIT_MS": "120000"} | {"HSA_ENABLE_SDMA": "0", "STRATA_WINDOW_WAIT_MS": "120000"} | {"HSA_ENABLE_SDMA": "0", "STRATA_WINDOW_WAIT_MS": "120000"} |
| `exe` | <0131>/mixed/build-front-cuda/strata | <0131>/mixed/build-hip/strata | <0131>/mixed/build-hip/strata | <0131>/mixed/build-hip/strata | <0131>/mixed/build-hip/strata | <0131>/mixed/build-hip/strata | <0131>/mixed/build-hip/strata |
| `gpu` | 0 | 0 | [0, 1] | [0, 1] | [0, 1] | 0 | 0 |
| `gpus_asked` | — | — | true | true | true | — | — |
| `layer_split` | — | — | auto | auto | auto | — | — |
| `lib_dirs` | ["<CUDA>/bin", "<CUDA>/lib64"] | ["<ROCM>/lib"] | ["<ROCM>/lib"] | ["<ROCM>/lib"] | ["<ROCM>/lib"] | ["<ROCM>/lib"] | ["<ROCM>/lib"] |
| `log` | — | — | <0127>/mixed/strata-iq3_xxs-mixed-maxperf.log | <0127>/mixed/strata-iq3_xxs-mixed-maxperf.log | <0127>/mixed/strata-iq3_xxs-mixed-maxperf.log | — | — |
| `model_name` | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs | qwen3.8-flash-next-iq3_xxs |
| `parallel` | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| `port` | — | — | 8081 | 8081 | 8081 | — | — |
| `tokenizer` | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer | <DATA>/packs/iq3_xxs/tokenizer |
| `vision` | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0128>/build-vision-cuda/bin/strata-vision", "gpu": false, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0127>/mixed/engine/strata-vision-hip", "gpu": false, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0127>/mixed/engine/strata-vision-hip", "gpu": true, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0127>/mixed/engine/strata-vision-hip", "gpu": true, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0127>/mixed/engine/strata-vision-hip", "gpu": true, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0127>/mixed/engine/strata-vision-hip", "gpu": false, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} | {"cpu_exe": "<0127>/mixed/engine/strata-vision", "exe": "<0127>/mixed/engine/strata-vision-hip", "gpu": false, "max_tokens": 1024, "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf", "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"} |

Evidence: `out/handoff-0133/runner.log`, `lookup-check/`, `preflight-*/`, `quick/`, `pi-first/`, `pi-rest/`, `pressure-stop.txt`, `phases.md` and `systems.md`. The user added the front-layer work after the turn started; it remains unmeasured because the watchdog stopped the original work.
