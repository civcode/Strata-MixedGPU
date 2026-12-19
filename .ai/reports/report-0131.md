# Report 0131

**Three non-finite events occurred with the new engines; none occurred with the old engines.** All three happened in `new-1`, after a live conversation restore. In each case the server retried the request from token 0 and it completed; all 12 agents remained active until the 30-minute limit. These runs show that the three backported checkpoint fixes do **not** eliminate the observed class of non-finite events. They do not establish that the fixes caused them: only two live-workload runs per version were made, with different agent trajectories.

## Runs

On an RTX 4070 Ti SUPER + two Radeon AI PRO R9700, Ryzen 9 9950X and 60.5 GiB RAM, three independent pi agents worked concurrently against one server, which served requests in turn (`parallel: 1`). Each agent had a separate copy of the same project and prompt. Runs were ordered old-1, new-1, old-2, new-2. The maxperf config from 0128 used `--mmap-experts`; both versions set `STRATA_WINDOW_WAIT_MS=120000`. Apart from the host and front executable paths, the old and new configs were the same. `HSA_ENABLE_SDMA=0` was in every config and the service environment.

| Run | Non-finite events | Restored: total (live / checkpoint) | Parked | Longest driver pause | Engine / server errors |
|---|---:|---:|---:|---:|---|
| old-1 | 0 | 114 (102 / 12) | 116 | 8,877 ms | None found |
| new-1 | 3 | 127 (115 / 12) | 134 | 4,358 ms | Three non-finite events; server retried each |
| old-2 | 0 | 156 (147 / 9) | 158 | 4,317 ms | None found |
| new-2 | 0 | 144 (135 / 9) | 146 | 5,626 ms | None found |

Counts are explicit `conversation cache: restored`, `conversation cache: parked` and initial `non-finite logits (#879) in ...` engine lines, not the later recovery lines. Thus old had **0 / 270** non-finite events per logged restore; new had **3 / 271** (1.11%). This ratio describes these sessions, not a measured probability or evidence that every restore was independently at risk. There were 21 checkpoint restores per version, but all three observed events followed *live*, not checkpoint, restores. The longest pause is the engine's driver counter line, not necessarily a single continuous stall or a verify-window wait.

### New-1 failures and recovery

1. Restored **79,093** live tokens; non-finite in a prompt window at position **79,093**, row 0. The guard emitted no tokens and ended the engine request. Recovery dropped six checkpoints and two parked conversations; the retry read all **79,138** prompt tokens and generated 1,807 tokens.
2. Restored **86,836** live tokens; non-finite at **87,003**, row 0, after 167 of 172 new prompt tokens. Recovery dropped six checkpoints and one parked conversation; the retry read all **87,008** prompt tokens and generated 2,550 tokens.
3. Restored **99,497** live tokens; non-finite at **99,499**, row 2. Recovery dropped six checkpoints and two parked conversations; the retry read all **99,526** prompt tokens and generated 1,914 tokens.

Each recovery used the #3465 full batched prompt path, and the server logged that it was resending once. No other engine error or `[strata]` server error was found. The preceding restore and subsequent non-finite are observed ordering, not proof the restored data caused the event. In particular these were live restores, whereas the Human User's cited event followed a checkpoint restore.

## Agents and safety

Each row below applies separately to agents 1, 2 and 3. `pi-run.json` records no agent ending on its own; at the limit the runner stopped their process groups cooperatively. All 12 `pi-N.jsonl` files were inspected for assistant `message_end` replies with `stopReason` `error` or `aborted` or an `errorMessage`: none were recorded. Thus no recorded pi reply has an error message, and no agent stopped because of a Strata error. An in-progress reply at cooperative shutdown need not have a final `message_end` record.

| Run | Agent 1 | Agent 2 | Agent 3 | Whole run including start / stop | After-run check |
|---|---|---|---|---:|---|
| old-1 | 30 min, limit; no error/aborted reply | 30 min, limit; none | 30 min, limit; none | 30.3 min | normal |
| new-1 | 30 min, limit; no error/aborted reply | 30 min, limit; none | 30 min, limit; none | 30.3 min | normal |
| old-2 | 30 min, limit; no error/aborted reply | 30 min, limit; none | 30 min, limit; none | 30.7 min | normal |
| new-2 | 30 min, limit; no error/aborted reply | 30 min, limit; none | 30 min, limit; none | 30.5 min | normal |

The 0130-style separate user service used `--no-thp`, the memory-pressure watchdog, the pause probe and cooperative shutdown; no forced GPU-process termination was requested. The watchdog does not guarantee protection from a sudden OS OOM kill. All four scoped kernel error logs were empty; the after-run checks were normal and no benchmark, server, engine or sampler remained.

## Build and tests

Fresh clone `out/handoff-0131/mixed` was checked out at `7e7826bd2`. The CUDA front (`sm_89`) and HIP host (`gfx1201`) `strata` targets built with report 0130's direct CMake/Ninja options and 28 jobs. Old engines are report 0130's build at `fb45a859a`; the source differences are the three backports and their tests. Existing 0127 vision executables and data were reused.

The HIP build was then reconfigured with tests and standalone conversation tests enabled. `conversation_cache_test` passed. `conversation_copy_streams_test` initially failed to start because `libamdhip64.so.7` was not on the test process's library path; it passed on retry with `/opt/rocm/core-10.1/lib` on `LD_LIBRARY_PATH`. Both test attempts used SDMA off and had normal after-run checks. Build and test logs are under `out/handoff-0131/`.

Evidence: local `out/handoff-0131/runner.log`, `runs/summary.md`, four `runs/results/` directories with three pi JSONL files and `pi-run.json` each, `runs/run-state/` engine logs, config copies, probe files, check states and kernel logs. These local run directories are not included in the report commit.
