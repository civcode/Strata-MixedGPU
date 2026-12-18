# Report 0121

**Trial completed, but not ready for a fair overnight comparison.** Both scaled sessions finished and the capped run reached 40 requests. All three after-run checks were normal. The two scaled runs sent byte-identical requests and had identical prompt-token counts, but their generated-token counts differed on 45 of 52 requests. `max_tokens` is a ceiling, not a fixed output length; early stop and tool-call finishes changed the amount of decode work. The overnight benchmark must address or account for that difference before comparing session durations.

Test machine: RTX 4070 Ti SUPER + Radeon AI PRO R9700, Ryzen 9 9950X. Inputs: `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` and repository corpus in `.ai/DATA.md`. Server and driver code at `3e3c8a6c1`, with the existing 0109 engines. All three copied configs and process environments set `HSA_ENABLE_SDMA=0`; configs specify `drafting: mtp` and the engine launches contain `--mtp`. The session wrapper did not save `/v1/engine`, so its reported drafter was **not independently verified**. One fresh server start per configuration, not a repeated or alternating benchmark; this is a harness trial, not evidence of a performance gain.

## Results

Per-request medians are calculated from the driver's `requests.jsonl`, including probes and compaction; prompt and decode rates are the driver's engine timing fields. Session wall time excludes server startup. Last prompt is after compaction for the scaled runs.

| Run | Requests | Session wall | Last prompt tokens | Median request | Median prompt tok/s | Median decode tok/s | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| R9700 scaled | 52 | 110.6 s | 4,227 | 1.570 s | 1,269.7 | 99.3 | 0 |
| 1+1 scaled | 52 | 104.9 s | 4,227 | 1.300 s | 1,368.1 | 106.9 | 0 |
| 1+1 capped | 40 | 138.9 s | 66,571 | 2.580 s | 1,919.2 | 103.7 | 0 |

- Scaled totals: both 1,033,393 prompt and 900,784 cached tokens, five prunes, one compaction, one cut output and three probes. The AMD run generated 4,210 tokens; mixed generated 4,123. All 52 SHA-256 request hashes, prompt counts, and requested maximum-token budgets match. Actual completion lengths match on only seven requests. `agent_table.py` confirms the request sequences are identical and reports no request errors; no automatic equal-output-length check is provided in its summary. The driver's standalone selftest passed all its stub-server checks, including deterministic requests, pruning, compaction and replay.
- The mixed scaled and capped server logs each contain: `MixedGPU: one shared expert arena for the host and the front stage (a memory object of the server): the experts are in RAM once`.
- The capped run used full 262,144-token context and stopped intentionally at 40 requests, with four prunes, one probe, zero compactions and zero errors. It did **not** exercise full-context compaction or the remainder of a full session.

## Capped growth and duration

Each row groups five consecutive requests. Prompt ranges are actual prompt tokens; time is the median request wall time, including generation.

| Requests | Prompt range | Median request time |
|---|---:|---:|
| 1–5 | 10,314–37,276 | 3.79 s |
| 6–10 | 43,039–51,145 | 2.64 s |
| 11–15 | 49,259–68,873 | 2.55 s |
| 16–20 | 35,427–70,027 | 1.72 s |
| 21–25 | 37,723–55,021 | 1.95 s |
| 26–30 | 38,445–50,639 | 2.61 s |
| 31–35 | 41,255–59,227 | 2.94 s |
| 36–40 | 53,688–66,571 | 1.82 s |

Pruning makes prompt size non-monotonic; cached-token counts, variable generated lengths, and the 13.841 s driver pause also affect timing. A purely linear extrapolation from 40 requests, 66,571 last-prompt tokens, 138.9 s and a 241,172-token compaction trigger gives roughly **17 minutes for two cycles**, excluding startup and compaction overhead. This is not a reliable full-session estimate: the cap ended far below the trigger, net context growth after further pruning is unknown, and neither long-context timing nor compaction was measured. A cycle could take much longer or fail to reach the trigger before the driver's 90-minute cycle guard, which is checked at compaction. Do not schedule an overnight comparison based on that extrapolation alone.

## Safety and execution

- The handoff's `--bench "--scaled"` form was rejected by `argparse` before any GPU work. The dry run and actual run used equivalent `--bench=--scaled`; the capped run used `--bench='--max-requests 40'`. Both sets ran detached through `bench_set.py`, sequentially, with cooperative server shutdown. Dry-run copies verified the mixed runs omit `--mmap-experts` and use `--prefill auto:16384`.
- Scaled after-run checks were normal (2.2 and 2.7 minutes including startup and shutdown); capped was normal (3.0 minutes). No scoped kernel errors, failed requests, non-finite logits, or remaining benchmark/server/engine processes. The R9700 engine reported pauses of 202, 161, 133 and 103 ms during requests; mixed scaled 8,146 ms, capped 13,841 ms. These are warnings, not safety-stop symptoms.
- Before an overnight run, make generated decode work comparable or report its distribution and avoid treating wall-time differences as solely hardware effects; capture `/v1/engine` to verify MTP; verify that a full cycle actually reaches compaction and allow for pruning and driver pauses. Fresh-server probe replay and a long-context correctness comparison were not run.

Evidence: `out/handoff-0121/summary.md`, `capped/summary.md`, both `finished` files, per-run configs, server and engine logs, sessions and `scaled-table.md`/`capped-table.md`. No source code was changed.
