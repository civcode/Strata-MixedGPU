# Report 0151 — pi benchmark recording and same-work replays

**Tier 2 — Done.** One 10-minute pi recording and all six replays completed in the requested order; all seven after-run checks were normal. No engine change. On this recorded work, mixed split reads prompts much faster but decodes more slowly than the 4070 alone: `c3r` −9.18% decode / +125.73% prompt, `g4` −4.52% / +128.92%. Both differences exceed both observed two-run spreads. This differs from report 0150's replay, where mixed decode was ahead; it is not evidence that the two workloads are equivalent. Two runs per variant are not confidence intervals.

## Recording and slice

The `session-0151` asset is in `.ai/DATA.md`. There were 49 chat requests, of which 48 completed with usage and one was cancelled when the 10-minute session stopped. Summed request server time was 407.4 s, below the 420 s cutoff, so all 49 were replayed. The 48 completed requests reported 2,233,068 prompt tokens, including 2,189,225 cached, and 31,945 generated. Their median context was 51,505.5 tokens; the largest context including the cancelled request was 68,800 according to server telemetry. The cancelled request had no usage. Across all 49, the proxy counted 15,199 reasoning, 90 content and 17,986 tool-call stream chunks; chunks are not necessarily tokens.

Pi worked on the benchmark project: 48 tool executions, consisting of 23 `bash`, 22 `write`, 2 `read` and 1 `edit` (counts from pi events). The live `/metrics` phase probe counted 14,501 thinking tokens in 157.6 s, 18,645 tool-call tokens in 151.8 s, and 27 answering tokens in 0.2 s. Phase-transition intervals are omitted, so those sampled counts need not equal proxy chunks or usage. The answering phase is too short for a meaningful rate. See `out/handoff-0151/pi-phases.md`.

Report 0150's `session-20261123` slice had 36 requests, 1,601,960 recorded prompt tokens, 297,167 new and 28,781 generated; its median / maximum context was 48,894 / 67,898 tokens. Its recorded chunk mix was 14,371 reasoning, 0 content and 12,493 tool-call chunks. Its work was not documented. The new recording has more requests and much more recorded cache reuse; the final cancelled request has no usage, so those totals are not directly complete or comparable.

**Cancelled request handling:** the original 49th request had no completion usage, 3,619 recorded output chunks and a 49,152-token maximum. The replay tool previously left that large maximum unchanged when usage was missing. `replay_session.py` now uses the sum of the three output chunk counts as an approximate maximum **only for a cancelled request with no completion usage**. All six replays used the same cap, not an exact recorded token count. Three targeted tests passed (`python3 -m pytest -q mixed_split/tests/test_replay_session.py`). The checkout venv has no pytest; system Python was used for these CPU-only tests.

## Replays

Engine decode is generated tokens divided by engine decode time. Prompt throughput is total new tokens read divided by prompt time; all six read 69,040 new and reused 2,232,828. Phase rates are `/metrics` samples; parenthesized values are phase seconds. Answering samples are tiny and not suitable for comparison. Every replay completed all 49 requests with no request errors and no mismatch among requests with recorded prompt usage. Wall includes recorded pauses and excludes server startup.

| Run | Wall s | Decode tok/s | Thinking tok/s (s) | Answering tok/s (s) | Tool calls tok/s (s) | Overall tok/s | Prompt tok/s | Drafts accepted | Generated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nv1 | 527.7 | 113.03 | 101.20 (84.3) | 119.23 (0.25) | 122.31 (114.5) | 113.37 | 555.0 | 73.67% | 25171 |
| c3r1 | 516.8 | 98.91 | 87.54 (103.8) | — | 105.77 (153.9) | 98.42 | 1250.2 | 69.47% | 27791 |
| g41 | 486.3 | 107.24 | 93.93 (93.6) | 99.42 (0.25) | 114.30 (135.1) | 105.96 | 1276.4 | 65.25% | 26975 |
| nv2 | 550.0 | 111.59 | 102.10 (105.2) | 97.97 (0.76) | 121.01 (115.1) | 111.93 | 550.4 | 72.49% | 27216 |
| c3r2 | 500.9 | 105.10 | 92.27 (93.8) | 113.41 (0.50) | 111.98 (145.9) | 104.28 | 1245.0 | 70.04% | 27874 |
| g42 | 493.8 | 107.22 | 93.72 (106.2) | — | 116.81 (128.0) | 106.34 | 1254.1 | 66.49% | 27659 |

Greedy replay still produced differing output lengths and phase mixes, and differs from the original live sampling. Rate comparisons are not comparisons of validated work completion.

| Config | Decode values; mean | Decode spread | Prompt values; mean | Prompt spread |
|---|---|---:|---|---:|
| nv | 113.03, 111.59; 112.31 | 1.28% | 555.0, 550.4; 552.7 | 0.83% |
| c3r | 98.91, 105.10; 102.01 | 6.07% | 1250.2, 1245.0; 1247.6 | 0.42% |
| g4 | 107.24, 107.22; 107.23 | 0.02% | 1276.4, 1254.1; 1265.25 | 1.76% |

Spread = (maximum − minimum) / mean. Comparisons are ratios of means; “outside both spreads” means the absolute percentage difference exceeds each config's full observed spread, not a significance test.

| Comparison | Decode | Outside both? | Prompt | Outside both? |
|---|---:|---|---:|---|
| c3r / nv | −9.18% | yes | +125.73% | yes |
| g4 / nv | −4.52% | yes | +128.92% | yes |
| g4 / c3r | +5.12% | no (c3r spread 6.07%) | +1.41% | no (g4 spread 1.76%) |

The observed g4 and c3r ranges are nevertheless disjoint on both metrics; the two rules differ because their means and spreads differ. The c3r decode spread is notably wider than the others.

## Starts and pipeline

Each nv start used the 4070 alone, with its MTP drafter, 5,499 expert slots and 32,768 resident KV cells. Each mixed start used 4070 front / R9700 host, 4,096 resident KV cells, 15 front layers and two pipeline windows. `c3r` placed the MTP drafter on the R9700 and logged 7,680 / 5,856 expert slots (4070 / R9700); `g4` placed it on the 4070 and logged 7,658 / 6,427, with window-stream priority −2. The second R9700 held no model. This held for every start.

Pipeline counts sum log lines including warm-ups:

| Run | Windows | Speculative | On path | Rolled back | Below theta | Gate drafted on for B | Gate stopped at A |
|---|---:|---:|---:|---:|---:|---:|---:|
| c3r1 | 10052 | 8166 | 3913 | 4253 | 1828 | — | — |
| g41 | 9963 | 6198 | 3122 | 3076 | 3382 | 5698 | 1082 |
| c3r2 | 9935 | 8032 | 3904 | 4128 | 1845 | — | — |
| g42 | 10217 | 6272 | 3213 | 3059 | 3572 | 5968 | 976 |

## System and safety

Power / utilisation while decoding is from probe samples aligned to `/metrics` generating intervals; peak VRAM is over the whole start. Idle R9700 peak VRAM was 57–58 MiB in every run.

| Run | 4070 decode W / % | Active R9700 decode W / % | Idle R9700 decode W / % | Peak VRAM 4070 / active R9700 MiB |
|---|---:|---:|---:|---:|
| nv1 | 190.6 / 99.8 | 11.4 / 1.0 | 12.9 / 0.9 | 15871 / 57 |
| c3r1 | 87.6 / 27.3 | 277.1 / 98.3 | 13.1 / 0.9 | 14549 / 16064 |
| g41 | 129.5 / 44.8 | 219.9 / 91.0 | 13.1 / 1.0 | 15581 / 16054 |
| nv2 | 191.0 / 99.7 | 12.1 / 1.0 | 12.9 / 0.9 | 15871 / 57 |
| c3r2 | 89.9 / 27.7 | 281.4 / 98.0 | 13.1 / 0.9 | 14549 / 16066 |
| g42 | 129.3 / 44.2 | 219.5 / 91.0 | 13.1 / 0.9 | 15581 / 16053 |

No non-finite, window or chain failure, or `hogged CPU` warning was found. Driver pause count / maximum ms: record 0 / 0, nv1 0 / 0, c3r1 0 / 0, g41 2 / 2396, nv2 0 / 0, c3r2 6 / 3754, g42 2 / 2936. Replay minimum MemAvailable was 5,012–5,072 MiB for mixed and 7,487–7,514 MiB for nv; peak swap 683–707 MiB. No PSI watchdog stop. All scoped kernel excerpts are empty.

## Conditions and evidence

- 0149 HIP / CUDA builds at `13ec5348b`, report 0150 configs; server and tools from `62f57b83d`, plus the replay cap fix above. Config copies and results are in `out/handoff-0151/`.
- Seven sequential transient user services, `bench_set.py --sysprobe --no-thp`, with `HSA_ENABLE_SDMA=0` in config and environment and the 40%-for-10s memory PSI cooperative-stop watchdog. Total approximately 64.1 minutes including startup and checks, below 70. `pi-agent` was deleted after the session; no second recording was necessary.
- `replay_session.py summary`: `out/handoff-0151/replay-summary.md`; detailed rates and pipeline counts: `summary.txt`; `system_probe.py report`: `sys.md`; run logs and probe samples: `pi-record/` and `replay-*/`. The runner is `.ai/runs/0151-runner.py`.
- Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `session-0151`, and for comparison `session-20261123` in `.ai/DATA.md`. The recording contains private prompts and code and remains outside the repository.
