# Report 0145 — 1+1 at 16 GB

**Tier 1 — Done; normal-policy token gate still fails.** Pinning the starting host slots was not enough with the normal adaptive cache. Freezing the expert residents alone brought all 18 probes within tolerance (nine serial, nine c3), even with route-tail skipping still enabled. The chain's main competitor after a miss is the **new real window**, not the doomed guess. Neither scheduling experiment improved time per token; neither is in the delivered code.

## Same-layout tokens

`--expert-cache N` was not ignored: on the native ranked path it buys **bytes for N maximum-size blobs**. The mixed host walks its filtered profile until the byte budget or free-room limit is reached. More smaller blobs can fit; on the front, the profile itself ends at 7,680. `STRATA_MIXED_PIN_HOST_SLOTS=1` adds an entry limit to this loop only for a mixed host with an explicit positive count. It does not override the memory limit. Auto sizing and the normal byte-budget rule are unchanged.

All token starts logged 7,680 front and 5,700 host slots, filled from the same ranked prefixes. The nine probes replay the same serial conversation inputs with `--think`, temperature zero and top-5 logprobs. Counts below are whole probes; a near tie is the 4070-drafter token in the R9700-drafter top five and at most 1.0 nat down at the first differing token. Exact means token IDs, not bit-identical logits.

| Host policy | Serial: exact / near / over | c3: exact / near / over |
|---|---:|---:|
| Same starting slots, normal adaptive swaps and tail skip | 5 / 3 / 1 | 0 / 7 / 2 |
| Fixed residents (`--adapt-swaps 0`), normal tail skip | 2 / 7 / 0 | 0 / 9 / 0 |
| Fixed residents (`--adapt-swaps 0`), tail skip off (`STRATA_ROUTE_TAIL_SKIP=0`) | 4 / 5 / 0 | 4 / 5 / 0 |

First differences over tolerance in the normal policy (agent turns numbered from 0, output tokens from 1):

| Mode, turn | Prompt IDs / reused | First different output | R9700 → 4070 token ID | Gap (nat) |
|---|---:|---:|---:|---:|
| Serial, 1 | 2,549 / 637 | 3 | 16561 → 369 | 2.968 |
| c3, 1 | 2,549 / 637 | 4 | 25 → 1092 | 1.376 |
| c3, 3 | 7,231 / 4,027 | 4 | 9859 → 8755 | 2.479 |

The first observable score difference in each is earlier: the **first verifier output**, before the chain for this request. For example, serial turn 1 starts with token 760 in both, but its logprob is −0.00226 versus −0.01686. In c3 turn 1, both traces start with T=1, then a confirmed T=4 accepting one draft before rollback; at turn 3 that T=4 accepts one versus two. The input IDs and reuse lengths match. This is not a differing drafted token simply being emitted without verification. The normal cache can swap different experts in as previous windows differ, and tail skipping depends on both misses and the other rows in the window. Freezing residents alone was sufficient on these probes (largest gaps 0.904 nat serial and 0.451 c3). With tail skipping also off the maxima were 0.746 and 0.842 nat. The control implicates cache history rather than starting slot count, but does not trace a particular swap or layer as the source, or prove bit-identical arithmetic.

## What the chain shares

The new timing puts CUDA events around staging the shared rows on the drafter stream. The overlap trace records host-monotonic intervals in the front process, from launch to the worker observing the window end or the stream publishing the last draft. `.ai/runs/0145-overlap.py` matches the windows in submission order to real/guessed launches and the chains to the preceding verdict. These are simultaneous **in-flight** intervals, not a division of GPU SM cycles.

- **MTP 4, normal c3:** the HIP rows → shared buffer took 0.063 ms, `MtpChain` link call 0.124 ms, and shared buffer → 4070 staging 0.031 ms **inside** the 5.678 ms CUDA stream span. The host saw the last output after 5.961 ms. Row transfer is not the 5.8 ms cost.
- Across the full MTP-4 trace, 511 chains averaged 5.838 ms wall: 3.085 ms concurrent with a real launch and 0.121 with a guessed one. After the 243 misses followed by a chain: **6.405 / 4.203 / 0.020 ms** (wall / real / guessed). After hits: 4.508 / 0 / 0.407. The host consumes the fresh chain's first outputs to size the real window; its remaining outputs run beside that window. DOOM_SKIP cannot normally recover this time: of 262 wrong-window records, 261 windows had already finished at the verdict.
- At MTP 2, the mean chain is shorter, but a fresh chain on a miss still requests seven outputs (`kVerifyNarrowT - 1`, not `mtp_max_t - 1`). After a miss: 6.814 / 5.673 / 0.092 ms. Hits use a shorter forced chain. The average over all 825 chains is 4.410 / 2.795 / 0.045 ms.

| MTP-4 traced trial (one start each) | After miss: chain / real overlap (ms) | GPU chain (ms) | Kept CUDA / HIP wait (ms) | Wall ms/window | Tokens/window | ms/token |
|---|---:|---:|---:|---:|---:|---:|
| Original scheduling | 6.442 / 4.188 | 5.853 | 6.565 / 5.151 | 22.766 | 2.278 | 9.995 |
| Wait for last chain output before launching real window after a rejected guess | 5.199 / 0.000 | 5.183 | 5.332 / 3.804 | 22.642 | 2.124 | 10.658 |
| After rejection, limit chain to real drafts + one bonus (`S_mtp` outputs) | 3.611 / 1.424 | 4.171 | 5.512 / 4.055 | 21.716 | 2.112 | 10.283 |

Ordering removes the overlap but delays submission; shortening reduces wall per window but also tokens per window. Neither beat the reference on the per-token measure. Kept only the slot limit and instrumentation, **not** a scheduling or priority change. Variation across single traces is not proof of a regression.

## Quick benchmark

Release-style auto sizing (no slot pin), 15 of 48 layers on the RTX 4070 Ti SUPER, remaining layers on one R9700 with a 16,550 MiB reserve, front reserve 300 MiB. IQ3_XXS, shared arena, INT8 KV, effective context 262,144 and resident KV 4,096 (the server rewrote the config's 32,768), `auto:16384` prefill, CJK MTP. The reference uses serial windows and MTP 4 on the R9700. The c3 modes use `--pipeline-windows 2` and `STRATA_MTP_STAGE0=1`; the engine INFO confirms MTP max 4 or 2. Quick `--runs 1 --long --think`, fresh start per entry, three rounds in serial / c3-4 / c3-2 order. Tok/s: median [min–max] of start medians.

| Mode | 4K prompt | 16K prompt | 32K prompt | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| Serial | 1661.5 [1631.8–1662.1] | 2666.2 [2640.8–2679.8] | 3166.9 [3164.3–3173.3] | 95.7 [95.3–96.9] | 103.2 [91.3–111.9] |
| c3, MTP 4 | 1761.0 [1760.1–1764.2] | 2747.2 [2727.8–2753.3] | 3197.8 [3187.9–3220.7] | 98.3 [92.5–100.3] | 93.0 [88.8–94.0] |
| vs serial | +6.0% apart | +3.0% apart | +1.0% apart | +2.7% overlap | −9.9% overlap |
| c3, MTP 2 | 1758.5 [1751.3–1774.2] | 2754.2 [2729.1–2755.6] | 3223.0 [3219.4–3224.1] | 93.1 [86.5–94.5] | 92.7 [85.5–101.9] |
| vs serial | +5.8% apart | +3.3% apart | +1.8% apart | −2.7% apart | −10.2% overlap |

Both c3 modes read prompts faster than serial with all ranges apart. Neither demonstrates a decode gain. MTP 2 has a lower chat median than MTP 4 (their ranges overlap), and its entire chat range is below serial's.

## Traced split timing

Quick chat and agent follow-ups, window-weighted as in 0144. Times are ms; concurrent spans do not add. Link times are per call. Guess counts are over the whole trace including replays.

| Mode | CUDA kept / undone | Chain or draft | HIP graph / wait | Run / commit / undo link | Decode wall/window | Tokens/window | ms/token | Correct / launched guesses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Serial R9700, MTP 4 | 4.421 / — | 2.510 draft | 14.929 / 4.292 | .146 / .076 / — | 23.640 | 2.336 | 10.119 | — |
| c3 4070, MTP 4 | 6.159 / 5.267 | 5.678 | 14.626 / 4.755 | .049 / .024 / .535 | 22.327 | 2.098 | 10.642 | 142 / 401 (35.4%) |
| c3 4070, MTP 2 | 5.623 / 4.311 | 4.244 | 12.770 / 3.409 | .064 / .045 / .172 | 17.399 | 1.629 | 10.679 | 423 / 735 (57.6%) |

MTP 2 link: HIP rows .053 ms, MtpChain .139 ms, front row staging .024 ms, host launch-to-last-output 4.300 ms. Its higher success rate does not mean more tokens per window.

## Validation and run conditions

Both mixed engines built (Release, CUDA sm_89 and HIP gfx1201). Mixed CPU CTest: 2/2. `check_off_is_vanilla.py`: 13/13. Branch `feat/pipelined-1plus1`, release handoff merged at `171c6bcb7`, slot cap `012602f81`, timing `8a1ee942a`.

| Main benchmark mode | R9700 / 4070 expert slots | Peak R9700 / 4070 MiB (three quick starts plus final trace) |
|---|---:|---:|
| Serial | 5,947 / 7,680 | 16,127 / 14,365 |
| c3, MTP 4 | 6,427 / 7,658 | 16,044 / 15,581 |
| c3, MTP 2 | 6,427 / 7,658 | 16,048 / 15,581 |

27 GPU starts, 35.3 minutes of a 75-minute budget. All ran detached in transient user services, with `HSA_ENABLE_SDMA=0` in the environment and effective config, `bench_set.py --no-thp`, the system probe and cooperative PSI-full watchdog (40% for 10 s). No watchdog trips; all after-run checks normal. No non-finite events, window or chain failures, or engines left running. Lowest MemAvailable 2,243 MiB; peak swap use 1,559 MiB. Driver pauses (count / longest ms): `pipe-fd-fixed-trace` 2/1,742; `serial-fd-fixed-trace` 1/423; `pipe-fd-static-trace` 1/273; `serial-auto-r3` 1/332; `pipe4-r3` 1/307; `pipe2` 1/115; `pipe2-r3` 2/136. Other starts had none.

Outputs: `out/handoff-0145/` (effective configs, build and engine logs, token IDs and logprobs, system probes, traces and bench results). Assets as in 0144: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite`. No pi sessions or 1+2 tests.
