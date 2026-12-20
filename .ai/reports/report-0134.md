# Report 0134

**The corrected reserve did not increase resident KV: all three hosts kept 4,096 tokens.** At 17 front layers, prompt medians were higher at most lengths, but live pi writing was substantially slower than at 15 layers. At 16 layers, pi rates overlapped 15 layers. These are measurements on the test machine, not a general layer-selection rule.

## Setup and safety

The selected R9700 reported **32,624 MiB** total. `(32624 − 16068)` rounded down to a multiple of ten gives host `--vram-reserve-mib 16550`; the CUDA front reserve remained 300 MiB. The three configs in `out/handoff-0134/configs/` differ from `out/handoff-0133/configs/1+1-16GB-fair.json` only in host reserve (17000 → 16550) and `--front-layers` (15, 16, 17). Model assets were `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, and `bench-suite` in `.ai/DATA.md`. The 0131 HIP/CUDA engines and 0127 vision executables ran on the RTX 4070 Ti SUPER + one R9700 (second R9700 idle), Ryzen 9 9950X, 60.5 GiB RAM. The 16 GB condition is a reserve simulation, not a physical 16 GB AMD card.

All 15 GPU runs (three startup checks, three prompt suites, nine pi sessions) used separate fresh starts through `bench_set.py`, a separate transient user service, `--no-thp`, the memory-pressure watchdog, `HSA_ENABLE_SDMA=0` in configs and environment, MTP and cooperative stops. Every after-run check was normal, all scoped kernel error excerpts were empty, and no benchmark process remained. All pi sessions reached the 15-minute limit; the first-round writing-poll counts were 3339, 3346 and 3361. CPU power counters were readable. Peak swap during the runs was 2664 MiB. No watchdog stop occurred.

**A live-agent limitation:** in `fl15-2`, pi launched a root-wide filesystem search and remained in that tool for about seven minutes. The agent cooperatively terminated the search; pi resumed. At 12:02 a second root search matching the same command was also sent SIGTERM; its parent was not recorded. This intervention changes the live trajectory, and `fl15-2` has much less active work and inflated energy per generated token; do not compare whole-session wall time as identical work. The GPU driver pause lines are not necessarily continuous stalls, and the 45.8 s maximum below does not establish a verify-window wait.

Per the Human User's added instruction: “when the benchmarks are finished, delete every pi-agent folder under out/handoff-0134/ (find out/handoff-0134 -type d -name pi-agent -prune -exec rm -rf {} +). The results next to them stay.” Nine copied `pi-agent` directories were deleted after all GPU runs; adjacent results were kept, and a subsequent search found zero remaining. The pulled project rule now permits that targeted cleanup.

## Start checks

The ready-time VRAM readings include the engines and any other use; `MemAvailable` is from `/proc/meminfo` at ready. All were above the 4 GiB stop threshold. Host telemetry reported MTP, `spec=6`, `mtp_max=4`, `lookup=3`, prompt cap 16384, int8 KV and context 262144 for all; vision was configured on CPU. Front slots come from the front engine startup, host slots/KV from `engine.json`. The host reduced the requested 32768 resident KV to 4096 in every run.

| Front layers | Host resident KV | Host expert slots | Front expert slots | Host VRAM MiB | 4070 VRAM MiB | MemAvailable GiB |
|---|---:|---:|---:|---:|---:|---:|
| 15 | 4096 | 5947 | 7680 | 16145.1 | 14271 | 6.95 |
| 16 | 4096 | 5941 | 8192 | 16144.9 | 15113 | 6.90 |
| 17 | 4096 | 5888 | 8489 | 16142.8 | 15537 | 6.93 |

## Prompt bench

One server start per config, three fresh prompts per length; median (min–max), tok/s. Chat is nine responses and agent decode 15 follow-up turns. Ranges are within one server start, not across fresh starts. The percentages compare medians to fl15; “apart” means nonoverlapping observed ranges. All lengths completed; this is speed, not correctness.

| Metric | fl15 | fl16 | fl17 | fl16 vs 15 | fl17 vs 15 |
|---|---:|---:|---:|---:|---:|
| 4K | 1655.3 (1589.7–1659.0) | 1621.3 (1317.1–1690.8) | 1721.9 (1543.2–1736.7) | −2.1%, overlap | +4.0%, overlap |
| 16K | 2661.2 (2660.4–2667.1) | 2656.5 (2445.6–2663.2) | 2739.6 (2730.6–2759.3) | −0.2%, overlap | +2.9%, apart |
| 32K | 3140.4 (3130.3–3150.7) | 3224.3 (3184.3–3243.3) | 3292.0 (1953.2–3331.8) | +2.7%, apart | +4.8%, overlap |
| 64K | 3118.9 (3090.5–3209.9) | 3253.2 (3136.6–3279.8) | 3332.8 (3246.5–3365.5) | +4.3%, overlap | +6.9%, apart |
| 128K | 3074.1 (3032.3–3093.7) | 3104.0 (3063.9–3183.3) | 3209.8 (3197.5–3239.5) | +1.0%, overlap | +4.4%, apart |
| Chat decode | 86.8 (77.6–120.4) | 84.8 (47.4–115.1) | 70.1 (58.2–89.0) | −2.3%, overlap | −19.2%, overlap |
| Agent decode | 104.1 (46.8–119.1) | 97.0 (28.5–119.4) | 82.3 (70.1–99.4) | −6.8%, overlap | −20.9%, overlap |

## Live pi

Three sequential alternating rounds, fresh server each. Thinking and tool-call values are median (min–max) of the three per-session rates while writing; effective uses each session's rates **including sampled stalls**, `0.35 × thinking + 0.65 × tool`, a time mix. A value inside the observed run spread is not a measurable difference. Pi produces different requests and work; this is not an identical-work comparison. `fl15-2` is affected by the interrupted search described above.

| Config | Thinking tok/s | Tool-call tok/s | Effective 35/65 tok/s | vs fl15 effective |
|---|---:|---:|---:|---:|
| fl15 | 84.4 (83.0–85.9) | 113.6 (112.5–115.3) | 103.8 (102.7–103.9) | — |
| fl16 | 83.9 (81.9–84.1) | 113.1 (112.8–113.6) | 102.6 (101.7–103.3) | −1.2%, ranges overlap |
| fl17 | 70.0 (66.2–71.1) | 89.7 (86.5–89.9) | 82.6 (79.2–83.2) | −20.4%, ranges apart |

Against fl15, fl16 thinking/tool medians are −0.6% / −0.4%, both ranges overlap. Fl17 is −17.1% / −21.0%, both ranges apart. The `fl15-2` idle tool interval is not a writing-phase stall and is not included in the 35/65 rate. The phase report includes request and sampled-stall details in `out/handoff-0134/phases.md`.

## Earlier-night reference

Report 0133 used host reserve 17000, with the same 15-front-layer fair config; NVIDIA alone used the 4070. These are **another night's** runs, not same-session controlled comparisons. Prompt suite medians for 4K/16K/32K/64K/128K, then chat/agent decode tok/s:

| Config | Prompt 4K / 16K / 32K / 64K / 128K | Chat / agent decode | Pi thinking / tool / effective |
|---|---|---|---|
| 0133 1+1, 17000 | 1587.3 / 2669.0 / 3183.7 / 3216.2 / 3115.3 | 89.8 / 96.0 | 87.5 / 109.8 / 102.0* |
| 0133 NVIDIA alone | 663.9 / 2199.2 / 2215.1 / 2215.6 / 2166.0 | 94.1 / 103.3 | 90.5 / 124.1 / 112.4 |
| 0134 fl15, 16550 | 1655.3 / 2661.2 / 3140.4 / 3118.9 / 3074.1 | 86.8 / 104.1 | 84.4 / 113.6 / 103.8 |
| 0134 fl16, 16550 | 1621.3 / 2656.5 / 3224.3 / 3253.2 / 3104.0 | 84.8 / 97.0 | 83.9 / 113.1 / 102.6 |
| 0134 fl17, 16550 | 1721.9 / 2739.6 / 3292.0 / 3332.8 / 3209.8 | 70.1 / 82.3 | 70.0 / 89.7 / 82.6 |

*0133's two-run 1+1 median includes one 31-second early-ended pi session; it is not representative. 0133 NVIDIA had two sessions. See report 0133 for its ranges and the limitations of cross-night comparisons.

## Power, RAM and run events

System-probe totals include startup, shutdown and the idle second R9700. Pi J/token is total sampled energy divided by completed generated tokens reported in server history; it is not decoding-only energy. The tool does not calculate J/token for quick/start suites, whose prompt and decode phases are mixed; those fields are unavailable rather than extrapolated. CPU means package power, not whole-host power. Sensor averages include inactive intervals; W peaks are instantaneous readings and can exceed the nominal power cap because sampling and cap windows differ.

| Run | GPU / GPU+CPU J/token | CPU package W / CPU % avg | RAM MiB avg / peak | Swap MiB peak | Pause count / max ms | Non-finite / window failure |
|---|---:|---:|---:|---:|---:|---:|
| pi-first/fl15-1 | 3.274 / 4.321 | 97.3 / 46.7 | 56235.5 / 57070 | 1235 | 27 / 3070 | 0 / 0 |
| pi-first/fl16-1 | 3.401 / 4.472 | 95.7 / 46.3 | 55834.2 / 57338 | 2091 | 8 / 6020 | 0 / 0 |
| pi-first/fl17-1 | 3.582 / 4.871 | 94.8 / 46.7 | 56215.1 / 57394 | 1223 | 27 / 8339 | 0 / 0 |
| pi-rest/fl15-2 | 4.024 / 5.545 | 61.8 / 22.6 | 55698.8 / 56975 | 2422 | 5 / 45839 | 0 / 0 |
| pi-rest/fl15-3 | 3.422 / 4.517 | 97.1 / 46.6 | 56242.5 / 57093 | 1196 | 1 / 796 | 0 / 0 |
| pi-rest/fl16-2 | 3.395 / 4.492 | 96.8 / 46.3 | 56457.9 / 57178 | 1216 | 3 / 1555 | 0 / 0 |
| pi-rest/fl16-3 | 3.317 / 4.378 | 94.3 / 45.3 | 56201.9 / 57146 | 1194 | 22 / 5592 | 0 / 0 |
| pi-rest/fl17-2 | 3.921 / 5.286 | 92.6 / 46.7 | 56335.5 / 57178 | 1208 | 22 / 5393 | 0 / 0 |
| pi-rest/fl17-3 | 3.639 / 4.897 | 92.2 / 46.9 | 55245.5 / 56252 | 2664 | 9 / 3016 | 0 / 0 |
| quick/fl15 | — / — | 54.2 / 10.4 | 56459.1 / 58610 | 1979 | 11 / 3589 | 0 / 0 |
| quick/fl16 | — / — | 54.5 / 10.4 | 56159.6 / 58935 | 2373 | 14 / 8352 | 0 / 0 |
| quick/fl17 | — / — | 57.2 / 12.2 | 56462.2 / 59595 | 2648 | 8 / 19767 | 0 / 0 |
| start/fl15 | — / — | 66.6 / 17.0 | 49994.9 / 57263 | 1196 | 2 / 871 | 0 / 0 |
| start/fl16 | — / — | 66.2 / 16.5 | 50304.8 / 57302 | 1196 | 3 / 2957 | 0 / 0 |
| start/fl17 | — / — | 67.6 / 18.5 | 50699.2 / 57248 | 1196 | 1 / 2787 | 0 / 0 |

Per-card readings below: A is the active R9700, B the idle R9700, N the 4070. Temperatures are AMD junction and NVIDIA core. Clock is the lowest sample with GPU utilisation ≥50%; fan is percent. Values are average / peak except minimum clock. `—` means unavailable or no busy sample.

| Run | Card | Power W avg / peak | Temp °C avg / peak | Busy clock MHz min | Fan % avg / peak |
|---|---|---:|---:|---:|---:|
| pi-first/fl15-1 | A | 222.5 / 340.0 | 85.0 / 93.0 | 2006.0 | 46.1 / 51.8 |
| pi-first/fl15-1 | B | 13.0 / 19.0 | 33.0 / 34.0 | — | 24.7 / 24.7 |
| pi-first/fl15-1 | N | 68.4 / 215.1 | 43.1 / 67.0 | 2640.0 | 29.2 / 31.0 |
| pi-first/fl16-1 | A | 219.8 / 467.0 | 85.1 / 100.0 | 1968.0 | 45.3 / 49.8 |
| pi-first/fl16-1 | B | 13.0 / 19.0 | 33.0 / 34.0 | — | 24.7 / 24.7 |
| pi-first/fl16-1 | N | 70.6 / 228.9 | 43.0 / 65.0 | 2640.0 | 28.7 / 31.0 |
| pi-first/fl17-1 | A | 185.0 / 402.0 | 81.6 / 96.0 | 1591.0 | 38.9 / 43.9 |
| pi-first/fl17-1 | B | 12.9 / 18.0 | 31.1 / 32.0 | — | 24.7 / 24.7 |
| pi-first/fl17-1 | N | 65.6 / 235.7 | 40.3 / 63.0 | 2640.0 | 28.5 / 31.0 |
| pi-rest/fl15-2 | A | 111.1 / 398.0 | 62.7 / 95.0 | 1746.0 | 33.1 / 49.8 |
| pi-rest/fl15-2 | B | 12.9 / 19.0 | 29.6 / 31.0 | — | 24.7 / 24.7 |
| pi-rest/fl15-2 | N | 37.6 / 215.0 | 41.2 / 75.0 | 2640.0 | 10.9 / 50.0 |
| pi-rest/fl15-3 | A | 222.9 / 356.0 | 86.1 / 101.0 | 1902.0 | 46.6 / 51.8 |
| pi-rest/fl15-3 | B | 13.0 / 18.0 | 33.8 / 34.0 | — | 24.7 / 24.7 |
| pi-rest/fl15-3 | N | 68.4 / 224.8 | 42.8 / 65.0 | 2640.0 | 28.8 / 31.0 |
| pi-rest/fl16-2 | A | 215.7 / 354.0 | 84.7 / 91.0 | 1991.0 | 44.8 / 49.8 |
| pi-rest/fl16-2 | B | 13.0 / 20.0 | 32.2 / 33.0 | — | 24.7 / 24.7 |
| pi-rest/fl16-2 | N | 71.1 / 154.8 | 43.1 / 64.0 | 2640.0 | 28.4 / 31.0 |
| pi-rest/fl16-3 | A | 212.2 / 407.0 | 84.6 / 95.0 | 1506.0 | 45.4 / 51.0 |
| pi-rest/fl16-3 | B | 13.1 / 20.0 | 34.0 / 35.0 | — | 24.7 / 24.7 |
| pi-rest/fl16-3 | N | 70.4 / 228.4 | 45.1 / 73.0 | 2640.0 | 25.4 / 56.0 |
| pi-rest/fl17-2 | A | 186.9 / 342.0 | 82.1 / 95.0 | 1958.0 | 41.1 / 46.7 |
| pi-rest/fl17-2 | B | 13.0 / 19.0 | 33.0 / 34.0 | — | 24.7 / 24.7 |
| pi-rest/fl17-2 | N | 66.7 / 245.4 | 42.3 / 66.0 | 2640.0 | 28.8 / 31.0 |
| pi-rest/fl17-3 | A | 187.1 / 351.0 | 82.5 / 95.0 | 1696.0 | 40.8 / 45.9 |
| pi-rest/fl17-3 | B | 13.1 / 18.0 | 34.0 / 34.0 | — | 24.7 / 24.7 |
| pi-rest/fl17-3 | N | 66.6 / 239.4 | 42.7 / 68.0 | 2640.0 | 28.7 / 32.0 |
| quick/fl15 | A | 198.2 / 477.0 | 80.1 / 98.0 | 1685.0 | 48.2 / 56.9 |
| quick/fl15 | B | 13.0 / 18.0 | 32.3 / 33.0 | — | 24.7 / 24.7 |
| quick/fl15 | N | 100.2 / 230.6 | 50.4 / 68.0 | 2640.0 | 30.8 / 41.0 |
| quick/fl16 | A | 192.2 / 480.0 | 78.9 / 99.0 | 1731.0 | 49.1 / 56.9 |
| quick/fl16 | B | 13.1 / 18.0 | 33.0 / 33.0 | — | 24.7 / 24.7 |
| quick/fl16 | N | 104.3 / 231.3 | 50.9 / 69.0 | 2640.0 | 31.6 / 42.0 |
| quick/fl17 | A | 190.9 / 479.0 | 78.5 / 99.0 | 1718.0 | 48.7 / 55.7 |
| quick/fl17 | B | 13.1 / 17.0 | 33.0 / 33.0 | — | 24.7 / 24.7 |
| quick/fl17 | N | 108.0 / 245.9 | 51.0 / 68.0 | 2640.0 | 35.6 / 45.0 |
| start/fl15 | A | 105.3 / 358.0 | 58.1 / 90.0 | 1974.0 | 28.0 / 34.9 |
| start/fl15 | B | 13.0 / 17.0 | 32.0 / 32.0 | — | 24.7 / 24.7 |
| start/fl15 | N | 62.9 / 223.3 | 47.3 / 67.0 | 2760.0 | 13.2 / 36.0 |
| start/fl16 | A | 102.8 / 310.0 | 61.4 / 90.0 | 1988.0 | 28.8 / 34.9 |
| start/fl16 | B | 13.1 / 16.0 | 32.0 / 32.0 | — | 24.7 / 24.7 |
| start/fl16 | N | 64.6 / 227.7 | 45.5 / 67.0 | 2775.0 | 19.9 / 32.0 |
| start/fl17 | A | 102.9 / 380.0 | 64.0 / 95.0 | 2175.0 | 28.6 / 34.9 |
| start/fl17 | B | 13.0 / 17.0 | 32.0 / 32.0 | — | 24.7 / 24.7 |
| start/fl17 | N | 66.8 / 243.6 | 45.9 / 66.0 | 2640.0 | 19.1 / 33.0 |

Evidence: `out/handoff-0134/runner.log`, `ready.jsonl`, `start/`, `quick/`, `pi-first/`, `pi-rest/`, `phases.md`, `systems.md`, `first-round-check.json` and scoped kernel logs. `system_probe.py` unit tests passed (5 tests); pytest was unavailable in the checkout venv, so `unittest` was used. Full pi logs and working folders remain in `out/`; only copied `pi-agent` folders were deleted.
