# Report 0123

**Completed.** Three fresh 15-minute pi sessions reached the local R9700 server, worked on the task, and passed their after-run checks. Thinking throughput while writing differed by 0.8% across runs, and tool-call throughput by 2.6%. There was too little answer-phase data to compare three runs. No session built the requested application within 15 minutes; this is a throughput repeatability trial, not a correctness result or a comparison between GPU configurations.

## Setup and execution

- RTX 4070 Ti SUPER + two Radeon AI PRO R9700 machine; the benchmark server used one R9700, with the other GPUs not part of inference. Model: Qwen3.8-Flash-Next IQ3_XXS, MTP; all three saved `engine.json` files report `drafting: mtp`. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` in `.ai/DATA.md`; task and template are `.ai/runs/pi-sysgpu/prompt.md` and `project/`.
- pi version **1.10.0**. The copied settings specify medium thinking, but select `openai-codex/gpt-6.1-terra`, not the local model. To obey the requested R9700 test, pi was explicitly started with `--provider strata --model qwen3.8-flash-next-iq3_xxs`; thinking remained medium. `--no-extensions --no-session` was also used, so this is not identical to an interactive session with the user's extensions. The user's agent directory was copied, not edited. pi's package bootstrap messages appear in `pi.err` even with extension discovery disabled.
- The first attempted run reached the local server, but was stopped cooperatively after about 2.3 minutes when pi wrote diagnostics to `/tmp`. The user subsequently clarified: “pi writing scratch or diagnostic files to /tmp is fine and is not a safety issue; it is not a reason to stop” and that the restriction concerns the project and its build output. The interrupted run and its normal after-run check remain in `out/handoff-0123/`. The requested three-run retry was started fresh under `out/handoff-0123/retry/`, without a sandbox. Each project was independently copied from the template. The clarification overrides the earlier workspace-only interpretation for scratch files; shared `/tmp` can contain or affect other processes' files.
- All six configs from the attempted and retry sets used SDMA off; each of the three retry pi sessions reached the 15-minute limit and was stopped by the wrapper. The first retry was checked before the second went far: 85 tool starts, 37 `write` and 20 `edit` calls, and all three telemetry phases were present. All retry after-run checks were normal, no scoped kernel errors, no non-finite logits, and no benchmark, server or engine remained. Server and GPU processes were stopped cooperatively.

## What pi did

| Run | Completed request history | Largest full prompt | Drafts accepted / offered | Tool starts: bash / read / write / edit | Files in work tree | Build status |
|---|---:|---:|---:|---|---:|---|
| 1 | 55 | 122,868 | 55,846 / 75,875 | 26 / 2 / 37 / 20 | 37 | No application build attempted |
| 2 | 74 | 132,720 | 62,147 / 82,022 | 21 / 4 / 42 / 28 | 40 | No application build attempted |
| 3 | 63 | 127,228 | 61,698 / 82,165 | 19 / 4 / 44 / 22 | 51 excluding build dependencies | A separate dependency-fetch warm-up CMake configuration succeeded; no application build |

File counts include the original architecture file and, in run 3, captured diagnostic files, not just files created by `write`. pi tool executions reported errors 7 / 4 / 2 times respectively; the server request histories remained available, and these tool errors are distinct from after-run hardware checks. Outputs include headers and platform/GPU provider implementations. All sessions ended at the time limit, so no successful completed application is claimed.

## Interpretation

For thinking, within-run segment interquartile ranges were 84.2–94.3, 83.1–95.2, and 85.3–93.2 tok/s; the weighted writing rates were 89.6, 88.9, and 89.6 tok/s. For tool calls, the respective interquartile ranges were 113.4–123.8, 118.6–129.8, and 116.1–125.1 tok/s; weighted rates were 120.1, 123.2, and 120.7 tok/s. Segment percentiles use only segments at least two seconds long. Answer rates are 97.8 and 104.0 tok/s in runs 1 and 3, but each has only one sub-two-second segment and run 2 has none: the reported 6.3% is not a three-run comparison, and no within-run spread can be estimated.

The sampled generating-phase stalls are **0.0 s in each run**, with no observed no-token interval to measure as a longest stall. This is not proof of no GPU stalls: the engine separately logged 220 ms in run 1, 291 ms in run 2, and 140 / 249 / 144 / 283 ms in run 3 during requests. The sampler excludes cross-phase intervals and non-generating phases.

No request read 16K or more **new** prompt tokens in any run (largest new reads: 11,601 / 5,698 / 6,212), even though total prompts reached 123K–133K. Live reading captured only two usable intervals in run 1 and one in run 2; none in run 3. The 1–4K live medians, 1,473.3 tok/s in runs 1 and 2, are below the history-bin medians of 1,631.1 and 1,650.3 tok/s, but bins refer to different sample selection and there are too few live readings to establish agreement. No long-prompt reading conclusion is possible from this trial.

## Telemetry tables

The following are the unmodified `phase_probe.py report` tables; empty cells mean no usable sample. Rates are sampled server telemetry, not end-to-end agent productivity. The `runs apart` formula is max/min − 1 over available runs.

### thinking

|  | run-1 | run-2 | run-3 |
|---|---|---|---|
| tok/s while writing (as the telemetry script) | 89.6 | 88.9 | 89.6 |
| tok/s including stalls | 89.6 | 88.9 | 89.6 |
| stalled seconds (no new token) | 0.0 | 0.0 | 0.0 |
| segment median tok/s | 90.7 | 85.8 | 88.5 |
| segment 25th percentile | 84.2 | 83.1 | 85.3 |
| segment 75th percentile | 94.3 | 95.2 | 93.2 |
| segment spread (std / mean) | 0.087 | 0.094 | 0.074 |
| segments | 39 | 54 | 53 |
| segments of at least 2.0 s | 16 | 28 | 28 |
| tokens | 35412 | 25179 | 23256 |
| seconds | 395.1 | 283.1 | 259.6 |
| runs apart (max / min - 1) | 0.8% |  |  |

### tool call

|  | run-1 | run-2 | run-3 |
|---|---|---|---|
| tok/s while writing (as the telemetry script) | 120.1 | 123.2 | 120.7 |
| tok/s including stalls | 120.1 | 123.2 | 120.7 |
| stalled seconds (no new token) | 0.0 | 0.0 | 0.0 |
| segment median tok/s | 119.2 | 123.4 | 119.6 |
| segment 25th percentile | 113.4 | 118.6 | 116.1 |
| segment 75th percentile | 123.8 | 129.8 | 125.1 |
| segment spread (std / mean) | 0.073 | 0.067 | 0.052 |
| segments | 61 | 73 | 69 |
| segments of at least 2.0 s | 35 | 40 | 40 |
| tokens | 50913 | 64591 | 66078 |
| seconds | 423.9 | 524.1 | 547.7 |
| runs apart (max / min - 1) | 2.6% |  |  |

### answer

|  | run-1 | run-2 | run-3 |
|---|---|---|---|
| tok/s while writing (as the telemetry script) | 97.8 |  | 104.0 |
| tok/s including stalls | 97.8 |  | 104.0 |
| stalled seconds (no new token) | 0.0 |  | 0.0 |
| segment median tok/s |  |  |  |
| segment 25th percentile |  |  |  |
| segment 75th percentile |  |  |  |
| segment spread (std / mean) |  |  |  |
| segments | 1 |  | 1 |
| segments of at least 2.0 s | 0 |  | 0 |
| tokens | 49 |  | 26 |
| seconds | 0.5 |  | 0.2 |
| runs apart (max / min - 1) | 6.3% |  |  |

### reading and drafts

|  | run-1 | run-2 | run-3 |
|---|---|---|---|
| requests | 55 | 74 | 63 |
| requests reading at least 512 new tokens | 16 | 12 | 13 |
| median prompt tok/s | 1441.4 | 1708.7 | 1773.3 |
| largest prompt (tokens) | 122868 | 132720 | 127228 |
| drafts accepted / offered | 0.736 | 0.758 | 0.751 |

### prompt tok/s sampled live from /metrics (tokens read between the first and last position seen)

| tokens between positions | run-1 n | run-1 median tok/s | run-1 engine's running mean | run-2 n | run-2 median tok/s | run-2 engine's running mean | run-3 n | run-3 median tok/s | run-3 engine's running mean |
|---|---|---|---|---|---|---|---|---|---|
| <1K | 1 | 16.0 | 2519.5 | 0 |  |  | 0 |  |  |
| 1-4K | 1 | 1473.3 | 1825.7 | 1 | 1473.3 | 1816.1 | 0 |  |  |
| 4-16K | 0 |  |  | 0 |  |  | 0 |  |  |
| 16-64K | 0 |  |  | 0 |  |  | 0 |  |  |
| 64-128K | 0 |  |  | 0 |  |  | 0 |  |  |
| 128K+ | 0 |  |  | 0 |  |  | 0 |  |  |

### prompt tok/s by new tokens read (engine's prompt time)

| new tokens | run-1 n | run-1 median tok/s | run-1 range | run-2 n | run-2 median tok/s | run-2 range | run-3 n | run-3 median tok/s | run-3 range |
|---|---|---|---|---|---|---|---|---|---|
| <1K | 46 | 176.9 | 147.5 - 1355.1 | 64 | 180.7 | 164.8 - 1421.5 | 52 | 170.4 | 148.3 - 1533.9 |
| 1-4K | 4 | 1631.1 | 1351.1 - 1769.3 | 5 | 1650.3 | 1365.1 - 1828.3 | 7 | 1773.3 | 1456.1 - 1968.3 |
| 4-16K | 5 | 2519.7 | 1771.7 - 2671.8 | 5 | 1912.3 | 1762.6 - 2037.7 | 4 | 1999.8 | 1764.6 - 2075.9 |
| 16-64K | 0 |  |  | 0 |  |  | 0 |  |  |
| 64-128K | 0 |  |  | 0 |  |  | 0 |  |  |
| 128K+ | 0 |  |  | 0 |  |  | 0 |  |  |

Evidence: `out/handoff-0123/retry/summary.md`, `finished`, `phases.md`, and the three result folders contain the telemetry, copied settings, pi events, engine records and work products. The interrupted trial remains in `out/handoff-0123/`. No source code was changed.
