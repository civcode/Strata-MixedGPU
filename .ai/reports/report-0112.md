# Report 0112

Cancelled by the Human User on 2026-12-17 at 23:38 and superseded by handoff 0113. The agent's own account of the
turn (two short rounds, an interrupted long round, the merge of `chat/park-stress-3`) was not pushed when the
handoff was cancelled; handoff 0113's first task adds it below this line.

**Partial — the interrupted long round's original after-run check cannot be recovered.** The tool call was aborted before SIGINT could be sent. On inspection no `park_stress`, server, engine or memory-hog process remained. There is no summary or persisted before-run state for that round: `park_stress.py` kept the state in memory. Cooperative cleanup and the required original before/after check cannot be verified. Under the project safety rule for an unrecoverable check, no further GPU rounds were started. This is a tool/check failure, not a confirmed hardware symptom.

The Human User instructed: “stop the running round cooperatively (SIGINT to park_stress; wait for its cleanup and after-run check) and keep its results as a partial round. Merge origin branch chat/park-stress-3 (commit 6d0c5f98b) into release/mixed-split-preview and push. Then run the four long rounds again from the start with the fixed tool, same options as before (--switches 5000 --leave-gib 3 --max-min 60 --cache-min-free-mib 1024): sdma-on-long-1..3 with the same --override, then sdma-off-long. Report the short rounds, the partial round and the long rounds. Budget stays 360 minutes.” The merge was fast-forwarded and pushed at `6d0c5f98b`. The instruction extends the SDMA-on exception; SDMA-on carries the known risk of driver corruption and a host crash.

## Results

The short rounds ran on merge `0e9d02a8d` using the handoff's 4 GiB available-memory target and default switch limit. Their summaries are copied below. The partial long round used the same code, with `--switches 5000 --leave-gib 3 --max-min 60 --cache-min-free-mib 1024`. Its row is calculated from the surviving request records, not a final summary; it is not directly comparable to completed rounds.

| Round | SDMA | Requests | Restores seen | Errors | Non-finite | GPU pauses (max ms) | Swap peak MiB | Min available MiB | Outcome | After-run |
|---|---|---:|---:|---:|---:|---|---:|---:|---|---|
| short control | off | 164 | 120 | 0 | 0 | 0 (0) | 566 | 3498 | clean | normal |
| short 1 | on | 164 | 120 | 0 | 0 | 0 (0) | 986 | 3566 | clean | normal |
| interrupted long 1 | on | 2153 | 512 of 2109 switches | 1597 | 0 | 0 (0), log scan | 2765 | 2682 | interrupted; no summary | unavailable |
| fixed-tool long 1–3 | on | — | — | — | — | — | — | — | not started | — |
| fixed-tool long control | off | — | — | — | — | — | — | — | not started | — |

For the partial round, restores mean switch records with cached tokens greater than half the prompt. All 1597 recorded errors were HTTP 400. Its initial sampled swap use was 2765 MiB, also the peak: these numbers do not show the substantial additional swap pressure of the original crash, which had about 8 GB swapped. The short rounds did restore, but their swap peaks were also far below that crash. These results do not settle whether SDMA-on is safe.

The completed short rounds' `kernel.log` files contain no scoped errors. No `workqueue ... hogged CPU` warning was found in the journal over their approximate 23:04–23:16 interval. For the interrupted round, the saved journal excerpt (`out/handoff-0112/partial-kernel.log`, from 23:16 onward) includes `kfd_process_wq_release [amdgpu] hogged CPU` at 23:34:20; no scoped error was found in that excerpt. This journal inspection is not a substitute for the missing original after-run check.

Before the GPU runs, earlier persistent journal boots and 16 GiB swap were present. The original tool's six stub tests passed; the merged fixed tool's eight stub tests passed. Both emitted unclosed-socket ResourceWarnings. No fixed-tool GPU round was run. Raw results remain in `out/handoff-0112/`; the interrupted round remains in `sdma-on-long-1` and must be preserved under another name before that output path is reused.
