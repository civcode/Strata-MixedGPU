# Report 0139

**The pipelined configurations did decode the measured chat and agent requests speculatively.** Both pipeline traces were written; trace verdicts and undo counts agree with the per-request pipeline summaries. Two one-token calibration requests in each run still triggered the one-time repetition-penalty serial-fallback notice; these precede the chat and agent parts and have no pipeline trace. All measured chat and agent requests have pipeline summaries and trace blocks.

For this one traced quick check, 68–73% of launched speculative windows were wrong, depending on run and part. The traced host-side stage-0/stage-1 intervals overlapped by an average of 5.4–6.0 ms per speculative launch. **Stage 0 includes the CUDA front and HIP layers 15–16**, so this host-clock overlap is not an isolated measurement of the 4070's GPU overlap. Pipeline-mode 16K/32K prompt speed was about 40%/52% below serial; chat and agent decode were also lower in these single starts. These data describe the existing 0100 layout, not the proposed remote-stage pipeline; one start per config is not a three-start benchmark.

## Build and run conditions

Fresh clone `out/handoff-0139/mixed` at `339cc63bc`: CUDA 13.0 front (`sm_89`) and ROCm 10.1 HIP host (`gfx1201`, prefill MMQ on, MMQ off), Release, 28 build jobs. Both `strata` targets built; `mixed_split_tests` passed (1/1); `check_off_is_vanilla.py` passed (11/11 against the carried reference plus three backports). The latter tool created and removed its temporary reference worktree.

`ser`, `pl`, `ser-w4`, `pl-w4` copy 0138's configs, with this build's HIP and CUDA paths and this handoff's separate trace paths. All have `STRATA_SPLIT_TIMING=1`, `STRATA_DECODE_TIMING=1`, `STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_LOG=1`, and `STRATA_PIPELINE_TRACE`; only `pl` / `pl-w4` request `--pipeline-windows 2`. The `-w4` pool option reaches the front too. One fresh server per run, in that order, via `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe --no-thp`; `--long` added 32K only. All runs were instrumented. Thinking-mode and report 0138's thinking-off decode numbers are not directly comparable.

GPU jobs ran sequentially detached in a separate transient user service, with `HSA_ENABLE_SDMA=0` in service environment and each config, and the 40% PSI-full avg10 / 10-second cooperative watchdog. Each benchmark exited 0; all after-run checks were normal, scoped kernel-error logs empty, and no watchdog stop occurred. Shutdown was cooperative. The watchdog cannot guarantee protection from sudden OOM.

Hardware: RTX 4070 Ti SUPER, two R9700s (one active), Ryzen 9 9950X, 60.5 GiB RAM. Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite` in `.ai/DATA.md`. Vision was on CPU, AMD host reserve 16550 MiB, NVIDIA reserve 300 MiB. All engines reported MTP, `spec=6`, `mtp_max=4`, `lookup=3`, and 4096 resident KV.

## Layout, placement and VRAM

| Run | Front layers / expert slots | HIP local stage layers / expert slots | MTP draft layer on R9700 | Prompt chunk cap | Peak VRAM MiB: active R9700 / idle R9700 / 4070 |
|---|---|---|---:|---:|---:|
| ser | 0–14 / 7680 | 15–47 / 5947 | 835 MiB | 16384 | 16149 / 58 / 14365 |
| pl | 0–14 / 7680 | 15–16 / 1024; 17–47 / 4774 | 837 MiB | 768 | 17499 / 57 / 14547 |
| ser-w4 | 0–14 / 7680 | 15–47 / 5947 | 835 MiB | 16384 | 16149 / 58 / 14365 |
| pl-w4 | 0–14 / 7680 | 15–16 / 1024; 17–47 / 4774 | 837 MiB | 768 | 17501 / 57 / 14547 |

VRAM values are sampled peaks including startup. Draft layer size excludes the additional 178.4 MiB subset head. Both HIP pipeline stages share the R9700. The host logged 768-token pipeline prompt chunks versus 16384 in serial mode.

| Run | HIP host main / pool logical CPUs | CUDA front main / pool logical CPUs |
|---|---|---|
| ser, pl | 0 / 1–15 (15) | 16 / 17–31 (15) |
| ser-w4, pl-w4 | 0 / 1–4 (4) | 16 / 17–20 (4) |

Thus the new pipelined front placement moved its main thread from report 0138's CPU 15 to CPU 16 as intended. Host and front pairs are SMT siblings and share physical cores.

## Decode timing by suite part

Chat is three replies; agent is all six turns including turn 0. Warmup and the 4K/16K/32K prompt probes are excluded. Values are window-count-weighted averages of rounded per-request engine lines; tokens/window is weighted the same way. Serial `rest` is adapt wait + adapt join + other. Serial verify is an elapsed category; draft and commit/emit are its reported categories, not isolated GPU kernel times.

| Run | Part | Decode windows | Tokens/window | Total ms/window | Verify | Drafter | Commit/emit | Rest |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| ser | chat | 133 | 2.255 | 22.759 | 18.340 | 2.748 | 0.111 | 1.554 |
| ser | agent | 136 | 2.191 | 23.445 | 19.278 | 2.493 | 0.081 | 1.592 |
| pl | chat | 140 | 2.141 | 25.287 | — | — | — | — |
| pl | agent | 114 | 2.131 | 25.985 | — | — | — | — |
| ser-w4 | chat | 132 | 2.270 | 24.380 | 19.421 | 2.526 | 0.090 | 2.343 |
| ser-w4 | agent | 125 | 2.690 | 25.695 | 21.396 | 2.813 | 0.100 | 1.384 |
| pl-w4 | chat | 138 | 2.173 | 24.423 | — | — | — | — |
| pl-w4 | agent | 147 | 2.042 | 24.593 | — | — | — | — |

For pipelined decode, the engine charges the whole pipeline-loop elapsed time to `verify` and prints zero draft and commit; those are **not separately measured zero costs**. A separate cumulative host-time-per-chain-launch line is logged, but it is not a request-part-specific GPU drafter duration. Snapshot time/window is likewise not recorded by this instrumentation.

The next table combines split-timing lines by their **own** event counts. Serial split intervals include windows beyond decode, such as prompt checkpoint work; pipeline intervals include kept and undone front windows and can include other work since the last timing report. Link is serial `run` or pipeline `PlRun` call round-trip, not standalone wire latency. GPU spans, link and ready wait overlap; do not sum them with one another or the preceding elapsed table. Pipeline HIP GPU event spans are not recorded by these `pl_launch` paths: zero-count output is unavailable, not zero GPU time.

| Run | Part | Split samples | Front GPU ms | Link run / PlRun ms | Ready wait ms | HIP stage 0 GPU ms | HIP stage 1 GPU ms |
|---|---|---:|---:|---:|---:|---:|---:|
| ser | chat | 136 | 4.140 | 0.104 | 4.046 | 14.230 | — |
| ser | agent | 142 | 4.432 | 0.084 | 4.361 | 14.929 | — |
| pl | chat | 217 | 4.138 | 0.096 | 4.043 | unavailable | unavailable |
| pl | agent | 186 | 4.514 | 0.057 | 4.435 | unavailable | unavailable |
| ser-w4 | chat | 135 | 4.123 | 0.054 | 4.087 | 15.351 | — |
| ser-w4 | agent | 131 | 4.693 | 0.060 | 4.647 | 16.722 | — |
| pl-w4 | chat | 210 | 4.082 | 0.055 | 4.028 | unavailable | unavailable |
| pl-w4 | agent | 234 | 4.326 | 0.057 | 4.289 | unavailable | unavailable |

In serial, HIP stage 0 is layers 15–47. In pipeline mode stage 0 includes the remote front plus HIP 15–16; stage 1 is HIP 17–47. As a **host-clock** proxy, the trace's stage-1 launch-to-observed-finish averaged 17.179 / 18.069 ms for `pl` chat / agent and 17.201 / 16.773 ms for `pl-w4`; this includes scheduling and observation delay and is not a GPU-event duration.

## Pipeline guesses and overlap

Counts sum the per-request pipeline summaries; trace `V` wrong-verdict and `U` undo counts agree. Percentages use completed decode windows as denominator, except the explicitly labelled wrong/spec column. `On path` is the summary's count, not inferred from subtracting undos; at request boundaries an on-path launch need not become another completed window.

| Run / part | Decode windows | Speculative launches (% of windows) | On path | Wrong guesses / undos (% of windows) | Wrong / speculative | Stage-0 / stage-1 trace overlap ms per speculative launch |
|---|---:|---:|---:|---:|---:|---:|
| pl / chat | 140 | 103 (73.6%) | 29 | 74 / 74 (52.9%) | 71.8% | 5.888 |
| pl / agent | 114 | 91 (79.8%) | 25 | 66 / 66 (57.9%) | 72.5% | 5.984 |
| pl-w4 / chat | 138 | 102 (73.9%) | 33 | 69 / 69 (50.0%) | 67.6% | 5.444 |
| pl-w4 / agent | 147 | 115 (78.2%) | 34 | 81 / 81 (55.1%) | 70.4% | 5.560 |

Overlap is the intersection of host trace `L0`–`F0` speculative stage-0 intervals and `L1`–`F1` stage-1 intervals, averaged over completed speculative intervals; every listed interval had nonzero overlap. The `L0`–`F0` interval contains both the remote 4070 work and the two-layer HIP stage, plus scheduling/polling delays. It does **not** prove that the 4070's GPU itself overlapped for that entire duration. Snapshot-copy time per window and independent HIP stage GPU times remain unmeasured; an instrumented follow-up is needed before using them as design estimates.

## Quick benchmark

Prompt values are tok/s from one request per length. Chat decode is the median of three replies; agent decode is the median of five follow-up turns. Delta is `(pl / ser − 1) × 100` within each CPU case. These rates are traced and instrumented; do not compare them as speed measurements to untraced runs.

| Metric | ser | pl | Δ | ser-w4 | pl-w4 | Δ |
|---|---:|---:|---:|---:|---:|---:|
| 4K prompt | 1668.9 | 1449.0 | −13.2% | 1370.5 | 1335.2 | −2.6% |
| 16K prompt | 2688.7 | 1620.4 | −39.7% | 2671.6 | 1616.3 | −39.5% |
| 32K prompt | 3174.9 | 1526.8 | −51.9% | 3073.5 | 1494.8 | −51.4% |
| Chat decode | 92.7 | 81.0 | −12.6% | 91.6 | 87.6 | −4.4% |
| Agent decode | 87.2 | 77.4 | −11.2% | 102.6 | 82.6 | −19.5% |

## Power, utilisation and events

System-probe averages cover startup and shutdown as well as workload. CPU utilisation is system-wide; CPU W is package power. A is the active R9700, B the idle R9700, N the 4070. Card entries are average utilisation %; average / peak W. Sampled power peaks can exceed the nominal cap because sampling and cap windows differ.

| Run | CPU % / W avg | A util %; W avg/peak | B util %; W avg/peak | N util %; W avg/peak | Min MemAvailable / peak swap MiB |
|---|---:|---:|---:|---:|---:|
| ser | 14.8 / 62.0 | 48.2; 120.2 / 423 | 1.1; 13.0 / 17 | 21.1; 73.9 / 228.4 | 4316 / 1080 |
| pl | 11.9 / 61.6 | 69.1; 160.2 / 409 | 1.2; 13.2 / 18 | 11.7; 71.4 / 145.7 | 5594 / 1114 |
| ser-w4 | 9.3 / 56.4 | 46.5; 119.9 / 443 | 1.1; 13.1 / 18 | 16.0; 74.9 / 226.4 | 4395 / 1114 |
| pl-w4 | 9.0 / 56.9 | 68.4; 161.4 / 409 | 1.2; 13.1 / 18 | 18.0; 68.0 / 124.6 | 5727 / 1153 |

| Run | Driver pause lines / longest ms | Non-finite events | Window failures |
|---|---:|---:|---:|
| ser | 4 / 1124 | 0 | 0 |
| pl | 5 / 1416 | 0 | 0 |
| ser-w4 | 6 / 2815 | 0 | 0 |
| pl-w4 | 0 / 0 | 0 | 0 |

Pause lines are driver counters, not necessarily single continuous stalls. Evidence: `out/handoff-0139/configs/`, `quick/` (engine logs, request histories, benchmark results, system probes, after-run states and scoped kernel logs), `traces/pl.trace`, `traces/pl-w4.trace`, `runner.log`, `systems.md`, `timing-summary.txt`, and build/test logs. Runner and aggregation: `.ai/runs/0139-runner.py` and `.ai/runs/0139-timing.py`.
