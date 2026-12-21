# Report 0152 — 1+2 with the 4070 as a decode stage

**Partial: token tolerance was not met consistently.** Both engines built, the trace showed different windows in flight on the 4070 and first R9700, and all eight replays ran. `c3` showed no measurable decode or prompt gain over the existing `m` pipeline. Both beat `2x` on this recording; `c3` was +9.60% decode and +13.49% prompt. `c3g` (guess gate **and** theta 0.4) lost decode speed versus both mixed variants. The comparison does not isolate the gate from theta and does not support changing the default.

## Historical serial fallback (task 0)

This message is in the **engine** log, not the kernel log. It is emitted at most once per reason per process, so line counts are not request counts. Evidence: `out/handoff-0152/task0-serial-scan.txt` (including archived logs).

| Report | Repetition-penalty warning lines per 1+2 start | Which decode numbers were serial? |
|---|---|---|
| 0077 | 0 in each of `example-mixed`, `pipe-checks`, `pipe-features`, `m-pipe-0/1/2`, and `t-pipe-0`; 0 in each `m-serial-0/1/2` (pipeline off) | The three Mixed Serial measurements and the explicit 20-token penalty test (fallback stated in 0077; not independently counted in the archived server logs). The Mixed Pipelined throughput measurements show no penalty fallback. Task 3 predates pipelined decode. |
| 0094 | 1 each in `baseline1/2/3`, `timers`, `timers-first40`, `cpu`, `perf`, `perf-inherit`, `amd`, `nvidia`, `split33-timers`; 0 each in `check15-0093`, `check15-prof`, `cpu-smoke` | The replay's reasoning-off compactions were serial, including the baseline answering rate of 106.49 tok/s (see 0094 H5); the whole replay is mixed, not all serial. The first warning follows 37–41 logged request completions depending on warm-ups; it does not mark the next requests as serial. The live recording is not classified from the replay logs. |
| 0106 | 1 in every start: `m-base`, `m-fl10`, `m-fl12`, `m-mmq`, `m-mmqdirect` (three starts each) and `m-trace` (one); first warning before the first completion. Also 1/start in `v-auto`/`v-user`, 0 in `v-serial` (pipeline off). | All reported mixed chat and agent quick-suite decode rates are serial fallback, not pipeline decode. |
| 0119 | 1 in `1+2`, 1 in `2xr9700`, before the first completion in both | Both thinking-off quick-suite results are serial fallback (1+2 chat 96.1 / agent 104.1 tok/s). |
| 0128 | 0 in each `1+2-1/2/3` and `maxperf-1/2/3` | No penalty fallback shown in the live pi results. |
| 0131 | 0 in `old-1/2`, `new-1/2` | No penalty fallback shown in these concurrent pi tests. |
| 0133 | 1 each in quick `maxperf-lt0` and lookup-check `maxperf-lt12`; 0 in all six pi starts (`lt0/8/12`, rounds 1 and 2) | The quick and lookup checks were serial fallback. No penalty fallback shown in the reported 15-minute pi rates. |

I did not find a matching log for the published 63-request, 146.2 tok/s run in `docs/TEST_SETUP.md` among these starts, so these checks do not independently classify that number.

## Build and configuration

Fresh CUDA 13.0 sm_89 and HIP ROCm core-10.1 gfx1201 Release/Ninja builds at `2b29d2187`, mixed split on (link protocol 6), HIP prefill MMQ on / decode MMQ off. Both built with warnings only. Mixed CPU CTest 2/2 on each backend; `check_off_is_vanilla.py` 13/13. No engine fixes or divergence changes. Server/bench tools from `2197db5af`. Build logs in `out/handoff-0152/`.

Replay configs copy 0133 `maxperf-lt0`: 262,144 context, int8 KV (`kv_resident=0` reported), MTP (`spec=5`, `mtp_max=2`, `spec_min_p=0.5`, window 16,384), mmap experts (`arena_mib=0`), prefill cap 8,192, two pipeline windows, parallel 1, decode timing on. Effective layers (inclusive) and expert slots held across both starts:

| Config | 4070 | R9700 #1 (HIP CUDA0) | R9700 #2 (HIP CUDA1, MTP in every start) |
|---|---|---|---|
| `2x` | idle | 0–23 / 12,288 | 24–47 / 12,288 |
| `m`, `c3`, `c3g` | 0–14 / 7,680 | 15–30 / 8,192 | 31–47 / 8,704 |

Both `c3` and `c3g` logged `mixed decode pipeline (STRATA_MIXED_C3=1)`. Theta was 0.20 except `c3g` (0.40, debug and chain gate on). No front drafter or priority override. Every HIP start reported 15 pool workers. The mixed front used 15 workers on the host's SMT siblings and the sibling host core (this build's default, not 0133's `last` core).

## Token probes

Nine identical greedy inputs from 0145: three chats and six agent turns, with top-5 logprobs. All used `STRATA_MIXED_PIN_HOST_SLOTS=1`, `--adapt-swaps 0`, `STRATA_ROUTE_TAIL_SKIP=0`. The follow-up also explicitly requested the observed 7,680 front / 8,192 primary host slots and set `STRATA_IQ_MT_MIN=1` to remove one window-width-dependent CPU expert path. RC criterion: first differing token in the baseline's top five and within 1.0 nat.

| Comparison | Exact | Within | Over |
|---|---:|---:|---:|
| Initial `c3` vs `m` | 6 | 2 | 1 (1.037 nat, agent turn 2 token 4) |
| Repeat `m` vs first `m` | 6 | 3 | 0 |
| Initial `c3` vs repeat `m` | 7 | 2 | 0 |
| Initial `c3` vs `m`, both forced misses | 9 | 0 | 0 |
| Fixed slots / CPU kernel `c3` vs `m`, ordinary | 6 | 3 (max 0.922 nat) | 0 |
| Fixed slots / CPU kernel `c3` vs `m`, forced misses | 3 | 4 | 2 (1.102, 1.091 nat) |
| Same fixed settings, no quick suite first, ordinary | 3 | 4 | 2 (1.065, 1.311 nat) |
| Same fixed settings, no quick suite first, forced misses | 8 | 1 (0.092 nat) | 0 |
| Separate nine-request utilisation trace pair | 5 | 3 | 1 (1.169 nat) |
| Fixed slots, theta 1.1 (`c3` vs `m`, no speculative launches or undos) | 6 | 3 (max 0.929 nat) | 0 |
| Identical `m` serial-decode starts (`pw=1` debug switch, same pipelined prompt path) | 9 | 0 | 0 |

The initial 1.037-nat case also occurred comparing ordinary `m` with forced-miss `m`. With fixed slots and forced misses, comparing `m` without vs with the quick suite first reproduced the very same two over-tolerance substitutions against the same `m` reference (1.102 and 1.091 nat). The original over-tolerance request and both fixed forced-miss cases had different logprobs at their first output, before any undo in the affected request. The first differing token IDs were 4, 3 and 1, respectively. So the overshoots are not specific to the extra stage or evidence of its undo failing. Initial `c3` with and without forced misses produced identical token IDs and emitted logprobs on all nine probes, despite 319 vs 443 undo events across the traced workloads (318 vs 443 reached the first R9700, exercising its restore as well as front undo). At theta 1.1, the first-output logprobs differed on all six agent probes even with no speculative launches anywhere in either start. In the identical serial-decode control, all token IDs matched but chat 2's first-output logprobs differed. No engine change was justified by these controls; the source of the first-output numerical variation has not been established. If pursued, the next diagnostic is to compare the prompt-end state and first verify window on an isolated divergent input before instrumenting undo.

**Ordering deviation:** I ran the full replays before resolving the over-tolerance token result, contrary to the handoff. The performance numbers are provisional, not a correctness-qualified release result.

## Decode overlap (trace)

Across 23 traced greedy requests, `c3` acknowledged 1,167 remote submissions, of which **488 (41.8%; 488/732 speculative, 0/435 fresh)** arrived between another window's launch and finish on R9700 #1. For example, in the first request window 1 launched on R9700 #1 at 15.472 ms; the 4070 accepted window 2 at 19.078 ms; R9700 #1 finished window 1 at 24.085 ms and launched window 2 at 24.103 ms; R9700 #2 launched window 1 at 24.111 ms. In `m`, there were 1,109 joint launches: the 4070 and R9700 #1 execute in order in each launch, with no different-window overlap between them. The trace proves overlap **in flight**; it does not measure simultaneous GPU kernel duration or separate the first R9700's wait on the ready word from its compute.

| Trace (median ms, from host events) | 4070 queued → #1 launch | #1 launch → finish | 4070 queued → #2 launch | #2 launch → finish |
|---|---:|---:|---:|---:|
| `c3`, fresh | 0.01 | 8.76 | 8.80 | 7.00 |
| `c3`, speculative | 4.55 | 5.52 | 10.44 | 7.27 |
| `m`, fresh | joint | 8.73 (joint) | 8.78 (from joint launch) | 7.02 |
| `m`, speculative | joint | 8.72 (joint) | 8.75 (from joint launch) | 6.58 |

For on-path guesses, verdict → next last-stage launch fell from 1.76 ms to 0.03 ms, but last-stage launch → verdict rose from 7.21 ms to 7.80 ms. The median last-stage launch spacing barely changed (8.94 → 8.81 ms; `m` repeat 8.96 ms). These are separate medians, not additive. See `traces/` (including per-window TSVs) and `trace-analysis.txt` under `out/handoff-0152/`.

A separate nine-request greedy trace pair, without the quick suite, saw 214/532 remote submissions overlap another in-flight window in `c3` vs no overlap between the first two cards in `m` (479 joint launches). Decoding utilisation of the 4070 / first R9700 was 21.7% / 65.8% in `m` and 14.1% / 73.9% in `c3`, from 4.50 and 4.25 seconds of aligned samples respectively. The short replies and coarse sampling make these indicative only; the longer untraced decode measurements below are more representative of this replay.

## Full replays

All eight ran in order shown, fresh starts, all 49 requests of `session-0151` (including its approximately capped cancelled request), no request errors or prompt mismatches. Each read 69,040 new and reused 2,232,828 prompt tokens. Wall includes recorded pauses, not startup. Phase rates are `/metrics` samples; parenthesized values are seconds. Generated lengths and phase mixes vary despite greedy sampling, so wall times are not equal-work completion times. Untraced starts only in these performance tables.

| Run | Wall s | Decode tok/s | Thinking tok/s (s) | Answering tok/s | Tool calls tok/s (s) | Overall tok/s | Prompt tok/s | Accepted | Generated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2x1 | 410.6 | 132.94 | 111.35 (64.3) | — | 144.44 (97.2) | 131.27 | 1519.8 | 81.38% | 24472 |
| m1 | 386.2 | 145.92 | 123.38 (58.7) | — | 159.05 (85.1) | 144.48 | 1758.3 | 82.08% | 24167 |
| c31 | 398.8 | 145.14 | 125.87 (68.0) | — | 157.92 (86.1) | 143.78 | 1740.2 | 82.39% | 25827 |
| c3g1 | 396.5 | 137.75 | 114.58 (64.3) | — | 154.06 (86.9) | 137.27 | 1739.2 | 81.16% | 24181 |
| c3g2 | 410.0 | 136.17 | 114.27 (81.6) | — | 153.43 (83.1) | 134.03 | 1720.8 | 80.49% | 25695 |
| c32 | 407.8 | 146.41 | 123.92 (67.5) | 155.3 (0.3 s) | 160.77 (94.4) | 145.41 | 1691.7 | 82.12% | 27216 |
| m2 | 394.2 | 140.30 | 120.66 (70.0) | — | 154.68 (77.8) | 138.57 | 1631.0 | 80.28% | 23986 |
| 2x2 | 418.4 | 133.07 | 116.03 (71.8) | — | 143.72 (96.9) | 131.94 | 1504.1 | 80.51% | 25532 |

| Config | Decode values; mean | Spread | Prompt values; mean | Spread |
|---|---|---:|---|---:|
| 2x | 132.94, 133.07; 133.00 | 0.10% | 1519.8, 1504.1; 1511.9 | 1.04% |
| m | 145.92, 140.30; 143.11 | 3.93% | 1758.3, 1631.0; 1694.7 | 7.51% |
| c3 | 145.14, 146.41; 145.77 | 0.87% | 1740.2, 1691.7; 1716.0 | 2.83% |
| c3g | 137.75, 136.17; 136.96 | 1.15% | 1739.2, 1720.8; 1730.0 | 1.06% |

| Comparison | Decode (outside both spreads?) | Prompt (outside both spreads?) |
|---|---:|---:|
| m / 2x | +7.60% (yes) | +12.08% (yes) |
| c3 / 2x | +9.60% (yes) | +13.49% (yes) |
| c3g / 2x | +2.97% (yes) | +14.42% (yes) |
| c3 / m | +1.86% (no) | +1.26% (no) |
| c3g / m | −4.30% (yes) | +2.09% (no) |
| c3g / c3 | −6.05% (yes) | +0.82% (no) |

Spread is `(max − min) / mean`; comparisons are ratios of means. Observed ranges are disjoint for the comparisons marked yes, and overlap for those marked no. Two starts do not establish population ranges.

Decode pipeline counts include warm-ups. No repetition-penalty fallback warnings in the full replay starts.

| Run | Windows | Speculative | On path | Rolled back | Below theta | Gate drafted on / stopped |
|---|---:|---:|---:|---:|---:|---:|
| 2x1 | 13388 | 12110 | 8190 | 3920 | 1222 | — |
| m1 | 13025 | 11834 | 8288 | 3546 | 1134 | — |
| c31 | 14248 | 12952 | 9147 | 3805 | 1240 | — |
| c3g1 | 13281 | 10734 | 7847 | 2887 | 2490 | 5092 / 285 |
| c3g2 | 14149 | 11364 | 8106 | 3258 | 2727 | 5634 / 351 |
| c32 | 14874 | 13525 | 9482 | 4043 | 1291 | — |
| m2 | 13248 | 11989 | 8055 | 3934 | 1200 | — |
| 2x2 | 13843 | 12481 | 8486 | 3995 | 1304 | — |

## Power, VRAM and safety

Power / utilisation while decoding: system-probe samples aligned to `/metrics` generation intervals. Peak VRAM is over the whole start. The big utilisation change from `m` to `c3` was **lower** utilisation on the first R9700; 4070 utilisation was essentially unchanged in the full replays.

| Run | 4070 W / % | R9700 #1 W / % | R9700 #2 W / % | Peak VRAM MiB (4070 / #1 / #2) | Driver pauses (count / max ms) |
|---|---:|---:|---:|---:|---:|
| 2x1 | 6.5 / 0.0 | 212.2 / 78.2 | 282.4 / 90.6 | 15 / 26949 / 29224 | 4 / 661 |
| m1 | 124.8 / 37.6 | 195.4 / 91.4 | 250.9 / 83.4 | 15089 / 21144 / 24930 | 7 / 685 |
| c31 | 124.0 / 37.2 | 178.6 / 81.3 | 255.4 / 83.6 | 15089 / 21144 / 24930 | 16 / 2328 |
| c3g1 | 111.7 / 34.4 | 157.4 / 75.4 | 185.7 / 74.1 | 15089 / 21144 / 24930 | 6 / 3376 |
| c3g2 | 112.8 / 35.1 | 157.8 / 75.4 | 178.4 / 71.1 | 15089 / 21145 / 24931 | 4 / 1909 |
| c32 | 125.6 / 38.1 | 178.6 / 80.9 | 257.0 / 84.1 | 15089 / 21144 / 24931 | 7 / 2937 |
| m2 | 123.2 / 38.1 | 191.8 / 91.3 | 248.9 / 83.3 | 15089 / 21144 / 24930 | 7 / 2881 |
| 2x2 | 6.9 / 0.0 | 216.8 / 79.2 | 279.6 / 89.7 | 15 / 26950 / 29225 | 7 / 367 |

No replay non-finite logits, window failures, chain failures or CPU hog warnings. Minimum MemAvailable 46,718–50,989 MiB, peak swap used 559–565 MiB, no memory watchdog stop. Sequential transient services (`bench_set.py --sysprobe --no-thp`), `HSA_ENABLE_SDMA=0` in configs and environment, cooperative shutdown and memory PSI ≥40% for 10 s watchdog. 27 starts including token controls, **71 min 44 s** including startup and checks (75-min limit). All after-run checks normal, scoped kernel excerpts empty, no GPU jobs left running. Token starts also had no non-finite, window, or chain failure; 116 reported driver pauses, longest 2,785 ms.

Evidence under `out/handoff-0152/`: effective configs, outputs and check logs per start; `tokens.txt`, `trace-analysis.txt`, `trace-power.txt`, `summary.txt`, `replay-summary.md` (`replay_session.py summary`) and `sys.md` (`system_probe.py report`). Inputs: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `session-0151` in `.ai/DATA.md`; same expert profile as 0133 (`out/handoff-0127/mixed/data/expert-profile.bin`), and the nine token inputs from 0145 as archived by 0149.

## Follow-up reference — one quick bench per config

Added after the handoff closed at the user's request: “on second thought, please add the results to the report”. These starts are separate from the handoff budget and the full-replay results above.

One fresh start each, in order `2x1`, `m`, `c3`, using the same engines and configs, `--runs 1 --long 64k,128k --think`, greedy sampling and MTP. Both long prompts were uncached: 64,080 and 128,015 input tokens. Parentheses are time to first token, not pure prompt time.

| Config | 64K prompt tok/s (TTFT) | 128K prompt tok/s (TTFT) | Short chat decode tok/s (median) | Agent follow-up decode tok/s (median) |
|---|---:|---:|---:|---:|
| `2x1` (two R9700s) | 5,477.2 (11.74 s) | 5,791.7 (22.17 s) | 100.6 | 109.9 |
| `m` | 5,199.1 (12.37 s) | 5,361.6 (23.94 s) | 113.8 | 123.4 |
| `c3` | 5,169.2 (12.44 s) | 5,366.3 (24.00 s) | 124.2 | 131.9 |

`2x1` read both long prompts fastest in this pass. `m` and `c3` were within 0.6% of each other at both lengths. The chat and agent tests used pipelined decode; each start logged one penalty fallback during setup, before the measured chat. These are single-start reference numbers, not repeat spreads. No failed benchmark requests or non-finite logits; all three after-run checks were normal. Raw results and logs: `out/handoff-0152/reference-quick/`.
