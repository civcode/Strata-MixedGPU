# Report 0138

**The requested speculative-decode measurement did not occur.** Both `pl` runs started the two-stage pipeline, but the quick suite's requests had repetition penalties. The engine logged `a request with repetition penalties (penalty_last_n) decodes serially`, and neither pipeline decode trace file was created. Thus speculative launches, wrong guesses, undos, snapshot time and front-versus-host overlap during **decode** are not measured; the results cannot decide whether to start step 1. The pipeline-mode prompt path did run. The split-timing lines labelled `pipelined windows` in these logs include prompt-path work and must not be interpreted as speculative decode.

The four instrumented quick runs completed with normal after-run checks. In these single runs, pipeline-mode 16K/32K prompt speed was 39%/50% lower with 15 workers and 44%/57% lower with four workers. Decode also ran serially in the pipeline layout, so the table below is a layout comparison, not a measurement of speculative overlap. One fresh start per configuration is a development check, not a three-start benchmark.

## Setup and safety

Used 0137's CUDA and HIP engines at `40c59847e`; source is unchanged at handoff `83e561380`. `ser` and `ser-w4` copy 0137's `1+1` and `1+1-w4`; `pl` and `pl-w4` change only `--pipeline-windows` from 0 to 2. All four configs add `STRATA_SPLIT_TIMING=1`, `STRATA_DECODE_TIMING=1`, `STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_LOG=1`, and a separate `STRATA_PIPELINE_TRACE` path. No untraced run is compared. The `-w4` host option reaches the front too.

Runs were ordered `ser`, `pl`, `ser-w4`, `pl-w4`, each with one fresh server and `bench_set.py --tool quick --bench "--runs 1 --long" --sysprobe --no-thp`. `--long` added 32K only. All GPU jobs ran sequentially detached in a separate transient user service, with `HSA_ENABLE_SDMA=0` in the environment and every config and the 40% PSI-full avg10 / 10-second cooperative watchdog. All benchmark exits were 0, after-run checks normal, scoped kernel-error logs empty, and no watchdog stop occurred. Shutdown was cooperative. The watchdog does not guarantee protection from sudden OOM.

Hardware: RTX 4070 Ti SUPER, two R9700s (one active), Ryzen 9 9950X, 60.5 GiB RAM. Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite` in `.ai/DATA.md`. Vision was on CPU, AMD host reserve 16550 MiB, NVIDIA reserve 300 MiB. All engines reported MTP, `spec=6`, `mtp_max=4`, `lookup=3`, and 4096 resident KV.

## Layout, placement and memory

| Run | Front layers / expert slots | HIP local stage layers / expert slots | MTP draft layer on R9700 | Prompt chunk cap | Peak VRAM MiB: active R9700 / idle R9700 / 4070 |
|---|---|---|---:|---:|---:|
| ser | 0–14 / 7680 | 15–47 / 5947 | 835 MiB | 16384 | 16147 / 58 / 14365 |
| pl | 0–14 / 7680 | 15–16 / 1024; 17–47 / 4774 | 837 MiB | 768 | 17496 / 58 / 14547 |
| ser-w4 | 0–14 / 7680 | 15–47 / 5947 | 835 MiB | 16384 | 16148 / 58 / 14365 |
| pl-w4 | 0–14 / 7680 | 15–16 / 1024; 17–47 / 4774 | 837 MiB | 768 | 17494 / 57 / 14547 |

VRAM values are system-probe sampled peaks, including startup; the MTP line's size is the loaded draft layer, not the additional 178.4 MiB subset head. In pipeline mode both HIP stages are on the same R9700; startup logged two verifiers per stage and two 37.4 MiB GDN snapshots at the front. The reserved 166 MiB on the HIP device covers the second verifier and GDN snapshots. The engine logged 768-token prompt chunks and no prompt-buffer loan in both `pl` runs, versus 16384-token chunks in `ser`.

| Run | HIP host main / pool logical CPUs | CUDA front main / pool logical CPUs |
|---|---|---|
| ser | 0 / 1–15 (15) | 16 / 17–31 (15) |
| pl | 0 / 1–15 (15) | 15 / 17–31 (15) |
| ser-w4 | 0 / 1–4 (4) | 16 / 17–20 (4) |
| pl-w4 | 0 / 1–4 (4) | 15 / 17–20 (4) |

In `pl`, front main CPU 15 and front worker CPU 31 are SMT siblings; the engine explicitly warned that they share a physical core. The HIP host worker also uses logical CPU 15. This placement differs from `ser` and is a comparison limitation.

## Decode timing by suite part

Chat is the three short replies; agent is all six turns, including turn 0. Warmup and the 4K/16K/32K prompt probes are excluded. Values are window-count-weighted averages of the engine's rounded per-request `STRATA_DECODE_TIMING` lines, in milliseconds per decode window; tokens/window is weighted the same way. `Rest` is adapt wait + adapt join + the line's other time. Verify is the engine's elapsed category; draft and commit/emit are its categories, not independent GPU kernel measurements.

| Run | Part | Decode windows | Tokens/window | Total ms/window | Verify | Draft | Commit/emit | Rest |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| ser | chat | 129 | 2.325 | 24.384 | 19.160 | 2.577 | 0.113 | 2.541 |
| ser | agent | 111 | 2.380 | 25.022 | 20.521 | 2.755 | 0.118 | 1.622 |
| pl | chat | 127 | 2.361 | 28.040 | 21.804 | 2.335 | 0.467 | 3.433 |
| pl | agent | 103 | 2.370 | 28.500 | 23.325 | 2.590 | 0.504 | 2.077 |
| ser-w4 | chat | 126 | 2.378 | 26.116 | 21.178 | 2.600 | 0.106 | 2.236 |
| ser-w4 | agent | 100 | 2.268 | 26.057 | 21.587 | 2.604 | 0.135 | 1.727 |
| pl-w4 | chat | 127 | 2.361 | 27.300 | 21.793 | 2.375 | 0.473 | 2.659 |
| pl-w4 | agent | 109 | 2.355 | 27.795 | 22.988 | 2.658 | 0.506 | 1.646 |

The following split-timing values are also per-window averages, but **are not necessarily decode-only**. They are reported since the last timing report, and `ser` / `ser-w4` have more measured split windows than decode windows, including other windows such as prompt checkpoint work. The sample counts are included; do not combine this table's values by addition with the decode table. GPU spans overlap other measurements; in particular the ready-word wait and link time can overlap front execution. Link run is the reported link-call round trip, not a standalone wire-transfer latency.

| Run | Part | Split windows | Front GPU ms | Link run ms | Ready wait ms | HIP stage 0 GPU ms | HIP stage 1 GPU ms |
|---|---|---:|---:|---:|---:|---:|---:|
| ser | chat | 153 | 4.425 | 0.069 | 4.375 | 15.778 | — |
| ser | agent | 117 | 4.679 | 0.088 | 4.617 | 16.064 | — |
| pl | chat | 127 | 4.393 | 0.242 | 4.130 | 0.769 | 16.450 |
| pl | agent | 103 | 4.941 | 0.675 | 4.299 | 0.873 | 17.206 |
| ser-w4 | chat | 150 | 4.451 | 0.066 | 4.406 | 18.340 | — |
| ser-w4 | agent | 106 | 4.616 | 0.089 | 4.574 | 17.126 | — |
| pl-w4 | chat | 127 | 4.201 | 0.098 | 4.131 | 0.769 | 16.630 |
| pl-w4 | agent | 109 | 4.837 | 0.111 | 4.794 | 0.874 | 17.047 |

Front GPU, link, ready and local stage counts were equal within each row. For `pl` / `pl-w4`, stage 0 is HIP layers 15–16 and stage 1 is HIP layers 17–47; in serial, stage 0 is HIP layers 15–47. The pipeline layout's split timing describes serial decode plus any other windows in its reporting interval, not the proposed future remote-stage speculative decode.

## Pipeline-decode trace and snapshot limits

| Run / part | Speculative decode launches, wrong guesses, undos | Snapshot time/window | Front speculative overlap with R9700 |
|---|---|---|---|
| pl / chat and agent | Not measured: serial fallback; no decode trace | Not measured | Not measured |
| pl-w4 / chat and agent | Not measured: serial fallback; no decode trace | Not measured | Not measured |

No trace file exists at either configured path. The default quick workload was left unchanged as required; a future explicitly authorized workload without repetition penalties is needed to exercise decode speculation. The missing trace is not a zero-millisecond overlap or a measured zero guess-failure rate.

## Quick benchmark

Prompt values are tok/s from one request per length. Chat decode is the median of three replies; agent decode is the median of five follow-up turns. Delta is `(pl / ser − 1) × 100` within each CPU case. These rates are instrumented; do not compare them as a speed measurement to untraced reports.

| Metric | ser | pl | Δ | ser-w4 | pl-w4 | Δ |
|---|---:|---:|---:|---:|---:|---:|
| 4K prompt | 1389.0 | 1421.0 | +2.3% | 1654.0 | 1240.0 | −25.0% |
| 16K prompt | 2632.6 | 1610.6 | −38.8% | 2522.1 | 1411.2 | −44.0% |
| 32K prompt | 3105.4 | 1541.4 | −50.4% | 3072.5 | 1332.2 | −56.6% |
| Chat decode | 88.9 | 79.3 | −10.8% | 86.1 | 81.9 | −4.9% |
| Agent decode | 94.6 | 82.5 | −12.8% | 91.6 | 91.2 | −0.4% |

## Power, utilisation and events

System-probe averages cover startup and shutdown as well as workload. CPU utilisation is system-wide; CPU W is package power. A is the active R9700, B the idle R9700, N the 4070. Card entries are average utilisation %; average / peak W. Peak sampled power can exceed the nominal cap because sampling and cap windows differ.

| Run | CPU % / W avg | A util %; W avg/peak | B util %; W avg/peak | N util %; W avg/peak | Min MemAvailable / peak swap MiB |
|---|---:|---:|---:|---:|---:|
| ser | 15.2 / 64.3 | 47.9; 122.1 / 357 | 1.1; 13.1 / 17 | 17.7; 73.7 / 228.2 | 4156 / 1081 |
| pl | 12.2 / 62.5 | 69.3; 156.7 / 312 | 1.1; 12.9 / 18 | 8.9; 68.5 / 114.2 | 5497 / 1081 |
| ser-w4 | 9.3 / 56.7 | 48.9; 123.9 / 474 | 1.2; 13.1 / 18 | 20.6; 71.9 / 226.0 | 4366 / 1077 |
| pl-w4 | 9.0 / 59.4 | 71.7; 156.4 / 337 | 1.0; 13.1 / 17 | 13.1; 64.8 / 110.7 | 5353 / 1094 |

| Run | Driver pause lines / longest ms | Non-finite events | Window failures |
|---|---:|---:|---:|
| ser | 5 / 2111 | 0 | 0 |
| pl | 2 / 529 | 0 | 0 |
| ser-w4 | 5 / 2568 | 0 | 0 |
| pl-w4 | 1 / 891 | 0 | 0 |

Pause lines are driver counters, not necessarily single continuous stalls. Evidence: `out/handoff-0138/configs/`, `quick/` (engine logs, request histories, benchmark results, system probes, after-run states and scoped kernel logs), `runner.log`, `systems.md`, `timing-summary.txt` and empty `traces/`. The detached runner and timing aggregation are `.ai/runs/0138-runner.py` and `.ai/runs/0138-timing.py`.
