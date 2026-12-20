# Report 0140

**Shortening MTP from 4 to 2 reduced the observed wrong-guess share in both pipeline checks**, from 68–73% to 39–50% of speculative launches across chat and agent parts. It also reduced tokens per decode window. With 15 workers the pipeline remained slower than serial in this quick check: chat −10.9%, agent −9.9%. With four workers, chat was +1.6% and agent −2.6%. These are **one fresh traced server per variant**, with request-level variation and different generated outputs; they do not establish a stable speed gain or a change to the default.

## Setup and safety

Used report 0139's CUDA/HIP engines at `339cc63bc`; engine source is unchanged at handoff `f8c49c9c3`. The four configs copy 0139's `ser`, `pl`, `ser-w4`, `pl-w4`, changing `--mtp-max-t 4` to `2` and renaming trace paths. All retain `STRATA_SPLIT_TIMING=1`, `STRATA_DECODE_TIMING=1`, `STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_LOG=1`, and `STRATA_PIPELINE_TRACE`. `pl` names the existing 0100 two-stage layout; `-w4` limits both host and front pools to four workers. All four engine records confirmed **MTP, `mtp_max=2`, `spec=6`**, and both front and host startup records showed `mtp_max=2`.

Runs were `ser-m2`, `pl-m2`, `ser-w4-m2`, `pl-w4-m2`, each a fresh server through `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe --no-thp`. `--long` added 32K only. All GPU jobs ran sequentially detached in a separate transient user service, with `HSA_ENABLE_SDMA=0` in service environment and every config and the 40% PSI-full avg10 / 10-second cooperative watchdog. All benchmark exits were 0; after-run checks were normal, scoped kernel-error logs empty, and no watchdog stop occurred. Shutdown was cooperative. The watchdog does not guarantee protection from sudden OOM.

Both pipeline traces were written, and all measured chat and agent requests have pipeline summaries and trace blocks. As in 0139, two one-token calibration requests in each pipeline run decoded serially with a repetition-penalty notice; they precede the measured parts. No code change or rebuild was made.

Hardware: RTX 4070 Ti SUPER, two R9700s (one active), Ryzen 9 9950X, 60.5 GiB RAM. Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite` in `.ai/DATA.md`. CPU vision, AMD host reserve 16550 MiB, NVIDIA reserve 300 MiB. Both modes reported 4096 resident KV and 7680 front expert slots. Serial host had 5947 slots and 16384-token prompt chunks; pipeline host stages had 1024 + 4774 slots and 768-token chunks. The MTP draft layer remained on the R9700. The placement remained HIP host CPU 0 / workers 1–15 or 1–4, CUDA front CPU 16 / workers 17–31 or 17–20.

## Decode timing

`m4` is report 0139's same-mode result; `m2` is this turn. Chat is three replies; agent is all six turns including turn 0. Warmup and the prompt probes are excluded. Values are window-count-weighted averages of rounded per-request `STRATA_DECODE_TIMING` lines, with tokens/window weighted the same way. Pipeline total is the elapsed pipeline-loop time; its printed zero draft and commit fields do **not** measure zero work. Different output lengths and contents limit comparisons.

| Mode / part | m4 windows | m4 tokens/window | m4 ms/window | m2 windows | m2 tokens/window | m2 ms/window |
|---|---:|---:|---:|---:|---:|---:|
| serial / chat | 133 | 2.255 | 22.759 | 168 | 1.784 | 19.887 |
| serial / agent | 136 | 2.191 | 23.445 | 206 | 1.737 | 19.245 |
| pipeline / chat | 140 | 2.141 | 25.287 | 182 | 1.648 | 20.172 |
| pipeline / agent | 114 | 2.131 | 25.985 | 156 | 1.608 | 19.814 |
| serial w4 / chat | 132 | 2.270 | 24.380 | 178 | 1.685 | 19.861 |
| serial w4 / agent | 125 | 2.690 | 25.695 | 130 | 1.716 | 19.378 |
| pipeline w4 / chat | 138 | 2.173 | 24.423 | 184 | 1.630 | 20.212 |
| pipeline w4 / agent | 147 | 2.042 | 24.593 | 228 | 1.683 | 19.738 |

### Serial window components

Values are ms per window. Front GPU and R9700 GPU, link and ready wait are window-count-weighted split-timing spans, not independent pieces to add to total. Split reports include windows beyond decode, such as prompt checkpoint work; the split sample counts differ from the decode counts above. Drafter, commit/emit and rest are decode-timing categories; rest is adapt wait + adapt join + other. `m4` values are the same method from report 0139.

| Mode / part | Draft max | Split samples | Front GPU | R9700 GPU | Link run | Ready wait | Drafter | Commit/emit | Rest |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| serial / chat | 4 | 136 | 4.140 | 14.230 | 0.104 | 4.046 | 2.748 | 0.111 | 1.554 |
| serial / chat | 2 | 171 | 4.023 | 12.439 | 0.076 | 3.964 | 1.153 | 0.146 | 2.146 |
| serial / agent | 4 | 142 | 4.432 | 14.929 | 0.084 | 4.361 | 2.493 | 0.081 | 1.592 |
| serial / agent | 2 | 212 | 3.837 | 12.768 | 0.100 | 3.751 | 1.159 | 0.084 | 1.506 |
| serial w4 / chat | 4 | 135 | 4.123 | 15.351 | 0.054 | 4.087 | 2.526 | 0.090 | 2.343 |
| serial w4 / chat | 2 | 181 | 3.574 | 13.211 | 0.052 | 3.534 | 1.147 | 0.077 | 1.929 |
| serial w4 / agent | 4 | 131 | 4.693 | 16.722 | 0.060 | 4.647 | 2.813 | 0.100 | 1.384 |
| serial w4 / agent | 2 | 136 | 3.689 | 12.864 | 0.052 | 3.640 | 1.132 | 0.089 | 1.817 |

The ready wait can overlap front execution; link run is the reported call round trip, not a pure wire latency. R9700 GPU time overlaps other categories. Pipeline HIP GPU-event spans and snapshot time remain unavailable as in 0139.

## Pipeline guesses and overlap

`m4` is 0139; `m2` is this turn. Speculative counts and undo counts come from per-request engine summaries; **wrong guesses** are trace verdicts (`V` with outcome −1). An undo is not always a wrong guess: the engine also undoes a launched window at request end even when its guess is right. Thus three m2 rows have one more undo than wrong verdict. Percentages for launches, wrong guesses and undos use completed decode windows; the next column uses speculative launches. Trace `U` counts agree with the engine's undo totals.

| Mode / part | Max | Decode windows | Speculative launches (% of windows) | Wrong (% of windows) | Undos (% of windows) | Wrong / speculative | Stage-0 / stage-1 overlap ms per speculative launch |
|---|---:|---:|---:|---:|---:|---:|---:|
| pipeline / chat | 4 | 140 | 103 (73.6%) | 74 (52.9%) | 74 (52.9%) | 71.8% | 5.888 |
| pipeline / chat | 2 | 182 | 159 (87.4%) | 80 (44.0%) | 81 (44.5%) | 50.3% | 4.925 |
| pipeline / agent | 4 | 114 | 91 (79.8%) | 66 (57.9%) | 66 (57.9%) | 72.5% | 5.984 |
| pipeline / agent | 2 | 156 | 131 (84.0%) | 64 (41.0%) | 65 (41.7%) | 48.9% | 5.198 |
| pipeline w4 / chat | 4 | 138 | 102 (73.9%) | 69 (50.0%) | 69 (50.0%) | 67.6% | 5.444 |
| pipeline w4 / chat | 2 | 184 | 162 (88.0%) | 79 (42.9%) | 80 (43.5%) | 48.8% | 4.975 |
| pipeline w4 / agent | 4 | 147 | 115 (78.2%) | 81 (55.1%) | 81 (55.1%) | 70.4% | 5.560 |
| pipeline w4 / agent | 2 | 228 | 198 (86.8%) | 78 (34.2%) | 78 (34.2%) | 39.4% | 5.409 |

Overlap is the intersection of host trace `L0`–`F0` speculative stage-0 intervals and `L1`–`F1` stage-1 intervals, averaged over completed speculative intervals; every listed m2 speculative interval had nonzero overlap. Stage 0 includes the remote 4070 **and** HIP layers 15–16 plus scheduling and polling; this is not isolated GPU overlap. As in 0139, snapshot-copy time per window and independent HIP stage GPU times were not measured.

## Quick benchmark

Prompt values are tok/s from one request per length. Chat decode is the median of three replies; agent decode is the median of five follow-up turns. Each cell shows 0139 m4 → 0140 m2 and the percent change `(m2 / m4 − 1) × 100`. Both turns are traced and use `--think`; do not compare these as speed measurements to untraced runs.

| Metric | serial | pipeline | serial w4 | pipeline w4 |
|---|---:|---:|---:|---:|
| 4K prompt | 1668.9 → 1658.0 (−0.7%) | 1449.0 → 1425.6 (−1.6%) | 1370.5 → 1621.0 (+18.3%) | 1335.2 → 1441.9 (+8.0%) |
| 16K prompt | 2688.7 → 2549.5 (−5.2%) | 1620.4 → 1635.7 (+0.9%) | 2671.6 → 2672.8 (0.0%) | 1616.3 → 1635.6 (+1.2%) |
| 32K prompt | 3174.9 → 3172.0 (−0.1%) | 1526.8 → 1503.2 (−1.5%) | 3073.5 → 3102.9 (+1.0%) | 1494.8 → 1541.9 (+3.2%) |
| Chat decode | 92.7 → 88.1 (−5.0%) | 81.0 → 78.5 (−3.1%) | 91.6 → 82.9 (−9.5%) | 87.6 → 84.2 (−3.9%) |
| Agent decode | 87.2 → 87.9 (+0.8%) | 77.4 → 79.2 (+2.3%) | 102.6 → 88.7 (−13.5%) | 82.6 → 86.4 (+4.6%) |

For m2, pipeline vs serial `(pl / ser − 1) × 100`:

| Metric | 15 workers | 4 workers |
|---|---:|---:|
| 4K / 16K / 32K prompt | −14.0% / −35.8% / −52.6% | −11.0% / −38.8% / −50.3% |
| Chat / agent decode | −10.9% / −9.9% | +1.6% / −2.6% |

## Power, utilisation and events

System-probe averages cover startup and shutdown as well as workload. CPU utilisation is system-wide; CPU W is package power. A is the active R9700, B the idle R9700, N the 4070. Card entries are average utilisation %; average / peak W. Sampled peaks can exceed the nominal power cap because sampling and cap windows differ.

| Run | CPU % / W avg | A util %; W avg/peak | B util %; W avg/peak | N util %; W avg/peak | Min MemAvailable / peak swap MiB |
|---|---:|---:|---:|---:|---:|
| ser-m2 | 15.8 / 65.2 | 49.4; 121.8 / 382 | 1.1; 13.1 / 17 | 17.1; 72.3 / 223.4 | 4273 / 1136 |
| pl-m2 | 11.9 / 61.0 | 69.0; 159.4 / 364 | 1.1; 13.1 / 17 | 11.4; 71.0 / 120.6 | 5390 / 1136 |
| ser-w4-m2 | 9.4 / 57.3 | 49.8; 125.7 / 359 | 1.3; 13.1 / 18 | 22.3; 72.1 / 227.7 | 4265 / 1136 |
| pl-w4-m2 | 9.5 / 57.8 | 69.7; 165.7 / 345 | 1.1; 13.1 / 17 | 15.2; 71.9 / 142.9 | 5543 / 1145 |

| Run | Driver pause lines / longest ms | Non-finite events | Window failures |
|---|---:|---:|---:|
| ser-m2 | 5 / 1423 | 0 | 0 |
| pl-m2 | 1 / 904 | 0 | 0 |
| ser-w4-m2 | 0 / 0 | 0 | 0 |
| pl-w4-m2 | 0 / 0 | 0 | 0 |

Pause lines are driver counters, not necessarily single continuous stalls. Evidence: `out/handoff-0140/configs/`, `quick/` (engine logs, request histories, benchmark results, system probes, after-run states and scoped kernel logs), `traces/pl-m2.trace`, `traces/pl-w4-m2.trace`, `runner.log`, `systems.md` and `timing-summary.txt`. Runner and aggregation: `.ai/runs/0140-runner.py` and `.ai/runs/0140-timing.py`. Baseline evidence is report 0139 and `out/handoff-0139/`.
