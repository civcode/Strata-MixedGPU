# Report 0153 — 1+2 c3 with the drafter on the 4070, and the shifted split

**Completed, with two findings against `c3d`/`c3ds`:**

1. With the drafter on the 4070, `c3d` and `c3ds` were **slower than `c3`** in the `session-0151` replays: decode −7.4% and −5.4%, prompt reading −6.5% and −5.5%. In both comparisons the two runs of each config do not overlap.
2. In the quick bench, **every prompt of 32K tokens or more failed** in both `c3d` and `c3ds` (`front link: a reply out of order`, then the engine exited and restarted). Prompts of 4K and 16K worked.

The CPU load the Human User saw (about 50%) is the 4070 process's 15 pool workers. They are busy only when the 4070 lacks experts of its own layers. That happens in `c3d`/`c3ds`, where the drafter takes 1,272 MiB of the 4070's memory (CPU load section).

Engines: report 0152's builds (`2b29d2187`, `out/handoff-0152/{hip,cuda}/strata`), used in place; no engine change. `HSA_ENABLE_SDMA=0` in every config and environment. The MTP drafter was used in every start. GPU time: about 61 minutes of the 95. This covers 6 token/trace starts, 6 replays, 3 quick benches and 3 short CPU starts; two of the CPU starts were lost to a PID bug in my sampler. All after-run checks were normal and the kernel excerpts empty. No GPU process was left running. Inputs: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj` and `session-0151` (`.ai/DATA.md`), with 0127's expert profile and 0145's nine token inputs.

## Starts (from the engine logs)

| Config | 4070 (front) | R9700 #1 | R9700 #2 | Drafter | VRAM free after load, MiB (4070 / #1 / #2) | Peak VRAM, MiB |
|---|---|---|---|---|---|---|
| `c3` | 0–14, 7,680 of 7,680 slots | 15–30, 8,192 of 8,192 | 31–47 + head, 8,704 of 8,704 | R9700 #2 | 1,005 / 11,682 / 7,848 | 15,089 / 21,144 / 24,930 |
| `c3d` | 0–14, **6,881 of 7,680** | 15–30, 8,192 of 8,192 | 31–47 + head, 8,704 of 8,704 | **4070** | 843 / 11,682 / 9,136 | 15,279 / 21,144 / 23,640 |
| `c3ds` | 0–14, **6,881 of 7,680** | **15–31**, 8,704 of 8,704 | **32–47** + head, 8,192 of 8,192 | **4070** | 843 / 10,430 / 10,386 | 15,279 / 22,395 / 22,390 |

The slot counts are "of the profiled pairs of the card's own layers". 512 experts per layer, so each card in `c3` holds every expert of its layers. Both `c3d` and `c3ds` logged:

- `front stage: the MTP drafter is here (1272 MiB)`
- `mixed split: the MTP drafter is on the front stage's card; none is loaded here`
- `front stage: window stream priority -2 (range 0..-5)`
- `mixed decode pipeline (STRATA_MIXED_C3=1): the front process 0-14 is a stage of its own before the 2 host stages`

`c3` logged the C3 line and no priority line. All starts ran with `kv_resident=0`, pipeline windows 2, gate theta 0.20 and 15 pool workers per process (HIP host on CPU 0, workers on 1–15; front on 16, workers on 17–31). `c3ds` placed its split without problems. The auto cache leaves the 4070 799 experts short with the drafter there.

## Tokens (task 2)

Method: report 0152's fixed method, through `.ai/runs/0153-tokens-runner.py` (probes only, no quick suite first) and the comparison in `.ai/runs/0152-tokens.py`:

- `STRATA_MIXED_PIN_HOST_SLOTS=1`, `--adapt-swaps 0`, `STRATA_ROUTE_TAIL_SKIP=0`, `STRATA_IQ_MT_MIN=1`;
- host 8,192 slots and front 7,680 slots in every start.

With the drafter there, the 7,680 front slots leave the 4070 **159 MiB** free (`LOW: requests may stall`). The front's prompt chunk is then 1,024 tokens instead of 2,048. So the token starts are not the replay layout: the 4070 holds all of its experts here.

| Comparison | Exact | Within (max gap, nat) | Over |
|---|---:|---:|---:|
| **Control** `c3` repeat against `c3` | 4 | 5 (0.564) | 0 |
| `c3d` against `c3` | 2 | 7 (0.831) | 0 |
| `c3d` forced misses against `c3` forced misses | 2 | 6 (0.824) | **1** (3.036, agent turn 5, token 3) |
| `c3d` against the `c3` repeat | 3 | 4 | **2** (1.464, 1.525) |
| `c3d` against a second `c3d` start | 5 | 4 (0.954) | 0 |
| `c3` forced misses against `c3` | 5 | 4 | 0 |

**The first logprob difference is at the first output token:** in 7 of 9 probes for the control and 8 of 9 for `c3d` (also with forced misses). That is before any drafter chain. The over cases follow from it. Example, agent turn 5, first token:

- the `c3` start chose 40 (−0.66 against 760's −0.80);
- the other starts chose 760, which held a first-token logprob of −0.13 (`c3` forced misses), −0.02, −0.03 and −0.01 (the three `c3d` starts).

The two branches then differ at token 3 by up to 3 nats.

The three `c3d` starts agree with each other more closely than with `c3`, also in request 7. So `c3d`'s prompt state differs systematically at the first output. One untested candidate is the front's 1,024-token prompt chunks in these low-VRAM token starts; the prompt kernels change path at 1,024 tokens.

**My judgment:** not clearly worse than the control, because no first difference comes after the drafter's first chain. I therefore ran the replays. By the bare count `c3d` has more probes over (1–2 against 0). If Chat AI reads the rule by count, the replays below are provisional. Output: `out/handoff-0153/tokens.txt`.

## Trace (task 3)

Each trace is one of the token starts above: nine greedy requests with `STRATA_PIPELINE_DEBUG=1 STRATA_PIPELINE_TRACE`, and all 7,680 experts on the 4070. All values are medians in ms, from `.ai/runs/0152-tokens.py trace|path` (`out/handoff-0153/trace-analysis.txt`).

| | `c3` | `c3` repeat | `c3d` | `c3d` (second start) |
|---|---:|---:|---:|---:|
| Last-stage launch → next last-stage launch | 9.22 | 9.14 | 9.12 | 9.16 |
| R9700 #2 window, fresh / speculative | 7.06 / 7.18 | 7.04 / 7.36 | 7.13 / 6.79 | 7.14 / 6.82 |
| Verdict → next last-stage launch | 0.36 | 0.03 | 0.10 | 0.10 |
| Last stage of A → its verdict | 8.89 | 8.95 | 8.77 | 8.79 |
| R9700 #1, fresh window launch → done | 8.85 | 8.84 | 9.52 | 9.44 |

- With the drafter moved, the second R9700's speculative window time fell by about 0.4–0.5 ms.
- The launch spacing did not change (9.1–9.2 ms).
- A fresh window on the first R9700 now takes about 0.6 ms longer: it waits on the 4070, which now also drafts.

The verdict-to-launch median swings between the two `c3` starts, 0.36 against 0.03 ms. The distribution is bimodal, so that row separates nothing.

## Replays of `session-0151` (task 4)

Order: `c3`, `c3d`, `c3ds`, `c3ds`, `c3d`, `c3`. All 49 requests ran with no request errors and no prompt mismatches; each replay read 69,040 new prompt tokens. Wall times include the recording's pauses. Phase values are tok/s with seconds in brackets, from `/metrics`.

| Run | Wall s | Decode tok/s | Thinking | Tool calls | Overall | Prompt tok/s | Accepted | Generated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c31 | 393.2 | 142.00 | 121.94 (68.0) | 154.78 (80.1) | 139.7 | 1,710.0 | 80.79% | 24,394 |
| c3d1 | 416.3 | 132.13 | 115.55 (84.2) | 146.07 (83.5) | 130.75 | 1,594.7 | 78.53% | 25,371 |
| c3ds1 | 427.6 | 136.66 | 114.98 (72.1) | 149.51 (104.6) | 135.42 | 1,569.0 | 78.62% | 27,516 |
| c3ds2 | 415.0 | 135.74 | 112.02 (70.6) | 150.19 (96.5) | 134.07 | 1,617.7 | 78.38% | 25,909 |
| c3d2 | 419.8 | 134.55 | 111.37 (69.3) | 147.66 (102.6) | 133.02 | 1,555.8 | 77.51% | 26,147 |
| c32 | 387.9 | 145.83 | 123.62 (55.2) | 158.56 (88.6) | 145.14 | 1,660.6 | 82.12% | 24,167 |

There was no answering phase.

| Config | Decode values; mean | Spread | Prompt values; mean | Spread |
|---|---|---:|---|---:|
| `c3` | 142.00, 145.83; 143.92 | 2.66% | 1,710.0, 1,660.6; 1,685.3 | 2.93% |
| `c3d` | 132.13, 134.55; 133.34 | 1.81% | 1,594.7, 1,555.8; 1,575.2 | 2.47% |
| `c3ds` | 136.66, 135.74; 136.20 | 0.68% | 1,569.0, 1,617.7; 1,593.3 | 3.06% |

| Comparison | Decode | Prompt |
|---|---:|---:|
| `c3d` / `c3` | **−7.35%**, ranges apart | **−6.53%**, ranges apart |
| `c3ds` / `c3` | **−5.36%**, ranges apart | **−5.46%**, ranges apart |
| `c3ds` / `c3d` | +2.14%, ranges apart | +1.15%, ranges overlap |

Against report 0152 (another day; `m` 143.11 / 1,694.7, `2x` 133.00 / 1,511.9, decode / prompt):

| Config | Against `m`, decode / prompt | Against `2x`, decode / prompt |
|---|---:|---:|
| `c3` | +0.6% / −0.6% | +8.2% / +11.5% |
| `c3d` | −6.8% / −7.1% | +0.3% / +4.2% |
| `c3ds` | −4.8% / −6.0% | +2.4% / +5.4% |

Pipeline and gate counts (warm-ups included). The gate counts are the chains that drafted on / stopped.

| Run | Windows | Speculative | On path | Rolled back | Below theta | Gate drafted on / stopped |
|---|---:|---:|---:|---:|---:|---:|
| c31 | 13,421 | 12,096 | 8,195 | 3,901 | 1,266 | — |
| c3d1 | 13,920 | 12,407 | 7,685 | 4,722 | 1,455 | 5,735 / 442 |
| c3ds1 | 14,747 | 13,129 | 8,599 | 4,530 | 1,561 | 5,426 / 665 |
| c3ds2 | 14,002 | 12,524 | 8,035 | 4,489 | 1,422 | 5,332 / 579 |
| c3d2 | 14,174 | 12,619 | 8,108 | 4,511 | 1,494 | 5,393 / 612 |
| c32 | 13,135 | 11,912 | 8,329 | 3,583 | 1,164 | — |

Power and utilisation while decoding, as W / % (system probe aligned to the `/metrics` phases):

| Run | 4070 | R9700 #1 | R9700 #2 | Driver pauses (n / max ms) |
|---|---|---|---|---|
| c31 | 124.7 / 37.7 | 170.7 / 79.4 | 249.3 / 82.3 | 15 / 2,560 |
| c3d1 | 146.1 / 54.7 | 172.9 / 79.3 | 130.9 / 54.5 | 6 / 3,088 |
| c3ds1 | 146.1 / 53.2 | 184.1 / 80.9 | 130.2 / 53.4 | 12 / 5,306 |
| c3ds2 | 146.3 / 52.4 | 185.5 / 81.1 | 128.0 / 53.0 | 6 / 2,832 |
| c3d2 | 145.9 / 53.9 | 173.1 / 78.5 | 132.5 / 54.5 | 8 / 1,903 |
| c32 | 125.6 / 38.4 | 177.1 / 80.5 | 251.0 / 82.0 | 8 / 2,555 |

Relieving the second R9700 worked: it fell from 82% to 54% busy and from 250 W to 130 W. But the 4070 became the limit, at 54% against 38%, and fewer guesses held: 77.5–78.6% accepted against 80.8–82.1%.

Shifting layer 31 to the first R9700 (`c3ds`) gave back 2% decode against `c3d`.

No non-finite logits, window or chain failures, CPU hog warnings or penalty fallbacks occurred in the replays. Minimum MemAvailable was 46.7 GB; swap peaked at 580–656 MiB.

## Quick bench (task 5)

One start per config: `--long 64k,128k --think`, 3 runs. Prompt figures are tok/s, median (range).

| Config | 4K | 16K | 32K | 64K | 128K | Chat decode | Agent decode |
|---|---|---|---|---|---|---|---|
| `c3` | 2,390 (1,721–2,615) | 3,784 (3,703–3,904) | 4,471 (4,354–4,547) | 5,146 (4,976–5,158) | 5,177 (4,816–5,217) | 134.5 (108.3–152.9) | 126.6 (91.0–142.4) |
| `c3d` | 2,737 (2,606–2,796) | 4,044 (3,969–4,055) | **failed 3/3** | **failed 3/3** | **failed 3/3** | 111.2 (77.4–134.5) | 120.0 (85.1–137.1) |
| `c3ds` | 2,415 (2,398–2,803) | 4,053 (3,851–4,079) | **failed 3/3** | **failed 3/3** | **failed 3/3** | 112.1 (82.9–135.7) | 116.9 (105.1–153.8) |

Medians against `c3`:

- `c3d`: 4K +14.5% (ranges overlap), 16K +6.9% (ranges apart), chat −17.3%, agent −5.2% (both overlap).
- `c3ds`: 4K +1.0%, 16K +7.1%, chat −16.7%, agent −7.7%.

`c3` against report 0152's single-start values (another day):

| Reference | 64K | 128K |
|---|---:|---:|
| `2x` | −6.0% | −10.6% |
| `m` | −1.0% | −3.4% |
| `c3` (0152) | −0.4% | −3.5% |

`c3d` and `c3ds` have no 64K/128K values.

**The long-prompt failure.** The first 32K prompt in each start failed with `mixed split: the front stage: front link: a reply out of order` right after the front's log line `the drafter's prompt K/V: batched through the prompt path (E-9)`. The host then ended and the server restarted it (`exit code 1`). On the fresh engine the next 32K, 64K or 128K prompt failed the same way: 9 failed requests per start, 5 out-of-order lines per log.

The threshold lies between 16K (worked) and 32K. The replays never read more than about 5K new tokens at once, so they did not hit it. The after-run checks were normal, so this is a bug, not a safety stop.

From reading the code only (unconfirmed static analysis): the error is the seq check in `RemoteFrontStage::call` (`mixed_split/src/front_link.cpp`). An earlier link call whose reply came late, or two threads calling the link at once during a multi-chunk prompt with `MtpPrefill`, would produce it. I made no engine change. Logs: `out/handoff-0153/quick-c3d/`, `quick-c3ds/`.

## CPU load (the Human User's addition)

The data comes from the system probe of every start (32 logical CPUs, sampled every 0.25 s, RAPL package power). The script is `.ai/runs/0153-cpu.py` and the tables are in `out/handoff-0153/cpu.md`.

- In replays, "decoding" means inside a `/metrics` phase; "prompt" means a GPU is at work outside one; "idle" is the rest.
- The quick benches have no phase samples, so they are split only into busy and idle.

Column groups follow the pinning in the logs:

- CPU 0: HIP host thread;
- CPUs 1–15: HIP pool;
- CPU 16: front host thread;
- CPUs 17–31: front pool.

The per-CPU values are averages in %. Replays, decoding:

| Run | Whole machine % | Package W | CPU 0 | CPUs 1–15 | CPU 16 | CPUs 17–31 |
|---|---:|---:|---:|---:|---:|---:|
| 0153 `c3` (both) | 6.5 | 49.3–49.4 | 99.3–99.5 | 3.5–3.7 | 38.0–38.2 | 1.1–1.2 |
| 0153 `c3d` (both) | 48.4–48.7 | 101.8–102.0 | 99.3–99.4 | 6.0–6.1 | 44.5–44.7 | **87.6–88.0** |
| 0153 `c3ds` (both) | 48.2–48.9 | 101.8–102.4 | 99.3 | 6.0–6.2 | 44.4–44.8 | **86.9–88.5** |
| 0152 `2x` (both) | 5.2–5.3 | 46.6–47.3 | 99.3–99.4 | 3.3–3.5 | 3.5–5.2 | 0.5–1.0 |
| 0152 `m`, `c3`, `c3g` | 6.3–6.5 | 47.2–49.4 | 99.5–99.6 | 3.1–3.5 | 35.2–38.6 | 1.1–1.5 |

Prompt reading and idle gaps:

- Prompt reading: `c3`/`m` 5.5% and 42 W (front pool 1.3%); `c3d`/`c3ds` 21–22% and 63–64 W (front pool 33–35%).
- Idle gaps: 1.7–2.0% and 22–23 W in every config, with the front pool below 1%.

Quick benches over busy time: `c3` 6.4%, `c3d` 12.7%, `c3ds` 13.3% (front pool 14.5–16.1%; these are mostly prompt reading). In the token starts, where the drafter was on the 4070 but the 4070 held all 7,680 experts, the front pool was at 1.4%.

1. **Which threads.** One short `c3d` start (20 replay requests without pauses) was sampled with `pidstat -t -u -w -p <host>,<front>,<server>,<vision> 1`. Tools: `.ai/runs/0153-threads.sh` and `0153-threads.py`; data in `out/handoff-0153/replay-cpu-c3d/` and `threads-cpu-c3d.md`. While decoding (62 s, whole machine 47%):

   | Threads | CPU summed (%, 100 = one CPU) | Voluntary switches/s per thread |
   |---|---:|---:|
   | Front `strata-pool-*` (15) | 1,193 | 7.9 |
   | Host `strata-host` | 92 | 153 |
   | Front `strata-host` | 44 | 270 |
   | Front `strata-lookahead` | 22 | 1,276 |
   | Host other `strata` threads (19) | 9 | — |
   | Front other `strata` threads (19) | 2 | — |
   | Server (`python`) | 0.7 | — |

   - Prompt reading: the front pool's figure falls to 644%.
   - Vision encoder: under 0.5% in every phase.
   - The replay client runs in the bench process and was not sampled; the whole-machine figure leaves no room for more than about 1%.
   - The HIP pool workers stay under 0.5% each.

2. **CPU experts per card.** Not measured. In pipelined decode the decode-timing line prints its CPU-expert counters as 0.00: that loop does not fill them. The front stage logs no counter of its own.

   From the slot counts:
   - in `c3`, `m` and `2x` every card holds all experts of its layers;
   - in `c3d` and `c3ds` the 4070 lacks 799 of its 7,680 (10.4%, the lowest-ranked in the profile; their share of routed tokens is not known);
   - no R9700 lacks any expert in any config: `c3ds`'s first R9700 holds 8,704 of 8,704 for layers 15–31.

3. **Spinning.** The 15 front workers average about 80% each while decoding, yet each switches voluntarily only about 8 times a second. A worker that slept after its 20 ms spin (`kSpinBeforeSleep`) would switch at least once per sleep. Windows come every 12–14 ms, so the workers never reach the sleep: between jobs they spin.

   How much of the 80% is spin and how much is expert work cannot be separated with this data. `perf` is not permitted here (`perf_event_paranoid` 4), and the miss counter is missing.

   With no CPU experts on the 4070 (the token starts), the pool is idle (1.4%). So the pool is engaged per layer only when the 4070 has misses. Once engaged, it stays awake for the whole decode.

4. **Conclusion.**
   - **What the 50% is.** It is `c3d`/`c3ds` only: the front's 15 pool workers kept awake by the 4070's CPU experts. Those exist because the drafter (1,272 MiB) leaves room for only 6,881 of 7,680 slots. The other configs run 5–6.5% while decoding, mostly the HIP host thread at 99% of CPU 0 and the front host thread at about 40%. I did not see 50% in any config without the drafter on the 4070.
   - **Whether it costs tok/s.** The CPU experts likely do: `c3d` lost 7.4% decode and the 4070 went from 38% to 54% busy. The traced `c3d` with all experts on the 4070 kept `c3`'s launch spacing. The spin's own cost is not measured; it doubles package power (49 W to 102 W) and may take boost clock from the host threads.
   - **Tests, no engine change:**
     - (a) `c3d` with `--front-arg --expert-cache 7680`. It fits, with 159 MiB free and the LOW warning. If decode returns to `c3`'s level and the CPU to about 6%, the misses were the cost.
     - (b) `c3d` as now with `STRATA_POOL_SPIN_US=0`, the pool's existing test knob (the front inherits it). If the CPU falls and tok/s stays, the spin costs nothing.
     - (c) Later, an engine change for a later handoff: the front's CPU-expert count per window in pipelined decode.

## Files

- Configs: `out/handoff-0153/configs/`.
- Per-start outputs: `out/handoff-0153/{tok-*,replay-*,quick-*}/`.
- Summaries: `summary.txt`, `replay-summary.md` (`replay_session.py summary`), `sys.md` (`system_probe.py report`), `quick-summary.md`, `cpu.md`, `threads-cpu-c3d.md`, `tokens.txt`, `trace-analysis.txt`.
- Scripts: `.ai/runs/0153-*.py`, `0153-threads.sh`; the driver is `out/handoff-0153/drive.sh`.
- `replay-cpu-c3d-nopids/` and `replay-cpu-c3d-hostonly/` are the two CPU starts my sampler mis-attached. Their engine data is valid, but they have no per-thread data.
