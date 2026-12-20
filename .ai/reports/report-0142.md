# Report 0142

**Tier 1 — Partial.** c3 runs on the RTX 4070 Ti SUPER + one Radeon AI PRO R9700. The trace proves that guessed target layers run only on the 4070. Prompt chunks stay at 16,384 tokens. The greedy parity gate against `--pipeline-windows 0` is not met on every agent turn, and forced misses were **8.5% slower** in untraced agent decode across three starts. The code is on `feat/pipelined-1plus1`, based on `db94b5987`; do not change defaults on this evidence.

## Why c3, not c2a

Three successive c2a builds started the 16 GB config and stopped normally at startup:

| Probe | First failure |
|---|---|
| Put the cut at `front_lb` | `NativeDense::load` found no GDN/QSA matrices for the empty range. |
| Skip the initial dense load (`632583755`) | The late trimmed-weight `reload` called the same loader for the empty range. |
| Skip the late dense load too (`12d085bfa`) | The empty first stage fell back to a **4,627-slot**, 10.04 GiB compulsory-miss cache. The stage with layers had −0.34 GiB of expert room at the reserve and refused to start. |

The next c2a changes would have been to give stage 0 no real cache in `generate.cpp` (and reserve from stage 1), then bypass the expert-tier and nonempty-range prerequisites in `Verifier::init`. `Prefill::init` also refuses an empty range; its planner and lender would still need to handle a no-cache relay. `session_init` actually gives this empty range one primary QSA state for this geometry, so there is no immediate null QSA state; it still allocates an unused session. The decode loop's local snapshot path would need to skip a zero-byte GDN snapshot and its copy/restore. Those later requirements are from source, not a fourth startup attempt. All probes were guarded and reverted by `c62a13348`.

c3 leaves the weight, expert-cache, session and prompt paths on their existing one-host layout. It is smaller in the number of subsystems that need a new invariant. Authorized by the revised handoff: “if we need to change the vanilla strata code to achieve more performance that's ok.” `9dfb39579` changes:

- `generate.cpp`: for one visible host card, no explicit local cut, `--pipeline-windows 2` and MTP, the existing loop sends stage 0 directly to the front worker through `PlRun`, `PlCommit` and `PlUndo`. There is no HIP stage-0 verifier or GDN snapshot. The sole HIP stage has an even and an odd verifier, one session and one expert cache. It waits on the existing hand-off flag for confirmed windows only. The MTP drafter stays on the HIP card; prompt reading and the serial fallback use the existing paths. `--pipeline-windows 1` keeps the old two-local-stage layout; the multi-card host path is unchanged. The forced-miss hook at launch includes prompt-lookup guesses.
- `verify.cpp::pl_finish`: check the pipelined input's existing hand-off error word before using the rows. No link protocol or config key changed. Changes are under `STRATA_MIXED_SPLIT` and recorded in `.ai/DIVERGENCE.md`.

HIP (ROCm 10.1/gfx1201) and CUDA (13.0/sm_89) builds passed. Mixed CPU CTest: **2/2**. `check_off_is_vanilla.py`: **11/11**. `git diff --check` passed. The first c3 trace attempt hit a remote commit/session mismatch after an incremental build raced an edit. It was interrupted cooperatively; the check was normal. Forcing a rebuild of both binaries from the unchanged, final source cleared it. The 1+2 regression quick suite passed on the same pair of builds, using the old local split at layer 31 (host slots 8,192 + 8,704; chunk 8,192). No separate image, long-session, or real multi-NVIDIA test.

## Tokens and overlap

Three greedy chat requests and six agent turns from the quick suite were replayed with identical prompt IDs, freezing the serial agent's replies in the later inputs. Top-5 logprobs were collected in separate passes after the speed suite. Gaps below are measured from the serial choice at the first differing token; `.ai/RC.md` permits at most 1.0 nat.

- Default traced c3: all three chat differences were near-ties (0.025–0.066 nat). Four of six agent turns were within the tolerance; turns 1 and 3 (zero-based) were **1.804** and **1.650** nat behind. Forced misses: two exact, six within tolerance, one agent turn at **1.245** nat.
- Exactness diagnostic: `STRATA_IQ_MT_MIN=1`, adaptation and prompt/conversation checkpoint caches off, same requested expert-cache budget. The engine still picked **6,191 vs 6,103** HIP slots. Two probes were exact, six had gaps up to 0.151 nat, and the initial agent turn first differed at token 27 by **1.205** nat. This narrows the failure but does not establish its cause or prove parity.
- Same-layout control: start c3 with the exactness settings, but use `STRATA_PIPELINE_SWITCH` to force serial decode (`pw=0`). Both this control and `pipe-exact` had 6,103 HIP slots. Against that control, **all nine** c3 probes passed the tolerance (one exact, largest gap 0.260 nat). The control itself differed from the `--pipeline-windows 0` start (three exact, six near-ties up to 0.556 nat). The loop passes this same-layout check; the differing-layout comparison above still fails.

| Trace, including the greedy replays | Guessed launches during previous HIP verify | Accepted / rolled back | HIP launches before a guess's verdict |
|---|---:|---:|---:|
| c3 | 472 of 472 | 153 / 319 | 0 |
| c3 forced miss | 487 of 487 | 0 / 487 | 0 |

`Q0` is submission to the CUDA worker; `L1`/`F1` delimit HIP verification. In both traces every guess was submitted to CUDA inside the preceding HIP verification interval. No guessed window was submitted to HIP before its verdict; the HIP launch counts were 618 and 570. In the split timing no wrong CUDA window was still running when its verdict arrived. No claim is made that the HIP MTP chain was idle.

## Quick bench and split timing

`--runs 1 --long --think` per start. Qwen3.8-Flash-Next IQ3_XXS, shared arena, 15 front layers, CUDA reserve 300 MiB, HIP reserve 16,550 MiB, CPU vision, 15 CPU workers per process, int8 KV. The runs used context 262,144, resident KV 4,096, MTP depth 4 and effective `spec=6`. Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite` in `.ai/DATA.md`. All 1+1 speed runs used the 16,384-token HIP chunk without `STRATA_MIXED_SHARED_PREFILL`. Slots were 7,680 CUDA and **5,947 serial / 5,856 c3** HIP. Peak active AMD / NVIDIA VRAM in MiB: traced serial **16,155 / 14,365**, c3 **16,071 / 14,549**, forced **16,071 / 14,549**; untraced **16,148 / 14,365**, **16,070 / 14,549**, **16,069 / 14,549**.

Tok/s, one prompt per length per start. Decode is median [min–max] of three chat replies or five agent follow-up turns. Compare only within the same tracing condition.

| Fresh start | 4K | 16K | 32K | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| Serial, traced | 1664.9 | 2664.1 | 3180.2 | 92.5 [86.3–100.8] | 91.3 [80.6–91.8] |
| c3, traced | 1661.2 | 2682.1 | 3165.4 | 97.0 [91.1–112.9] | 105.5 [92.2–131.9] |
| Forced miss, traced | 1667.3 | 2630.6 | 3163.1 | 93.9 [92.8–113.2] | 99.4 [94.0–107.3] |
| Serial, untraced | 1634.5 | 2674.7 | 3146.0 | 98.3 [97.1–101.1] | 103.2 [84.5–113.1] |
| c3, untraced | 1652.1 | 2589.9 | 3112.1 | 99.3 [93.8–102.1] | 102.5 [35.1–111.3] |
| Forced miss, untraced | 1655.6 | 2667.8 | 3168.8 | 94.5 [91.3–116.1] | 94.4 [81.4–114.7] |

The traced forced-miss medians were +1.5% chat / +8.9% agent; the first untraced pair was −3.9% / −8.5%. The disagreement warranted two more alternating untraced serial/forced pairs. Across three starts, median [range of start medians] was **93.9 [91.0–98.3] vs 96.1 [94.5–96.1]** for chat (overlap; no measurable difference), and **103.2 [100.3–105.8] vs 94.4 [90.6–98.2]** for agent (−8.5%, ranges apart). This fails the forced-miss agent gate. The one ordinary untraced c3 start does not establish a decode gain.

Window-weighted traced timing for the chat and follow-up decode requests (ms per indicated graph/window or link call; graph and wait counts include prompt-tail windows where the log combines them). Spans can overlap and should not be added.

| Mode | CUDA graph kept / undone | HIP graph | HIP wait for CUDA | Commit / undo link calls | Decode wall ms/window | Tokens/window |
|---|---:|---:|---:|---:|---:|---:|
| Serial | 4.36 / — | 14.65 | 4.23 | 0.09 / — | 24.06 | 2.19 |
| c3 | 4.48 / 4.45 | 16.29 | 3.27 | 0.78 / 0.06 | 22.31 | 2.28 |
| Forced miss | 4.37 / 4.34 | 15.67 | 4.30 | 0.97 / 0.06 | 23.22 | 2.32 |

Serial MTP cost 2.50 ms/window. The pipelined log rolls the chain into wall time; it does not isolate the chain's GPU time.

## Safety and evidence

All GPU jobs ran sequentially in transient user services, with `HSA_ENABLE_SDMA=0` in the environment and config, `bench_set.py --no-thp`, system probe, and the 40% PSI-full avg10 / 10-second cooperative watchdog. No watchdog trip or abnormal after-run check. No non-finite events or GPU window timeouts; the interrupted c3 attempt's session error is noted above. Total GPU job time was about 18 minutes, including the failed startups. No engine/helper remained. Minimum sampled MemAvailable was 3,703 MiB; swap peaked at 8,661 MiB during the third c2a startup, versus 1,104 MiB at most after switching to c3. For the six speed starts in table order, driver pause lines (count / longest ms) were 2 / 4,067; 0; 2 / 348; 0; 6 / 860; 0. Of the additional starts, `serial-r3` had 4 / 2,871, `pipe-exact` 4 / 2,932, `fallback-exact` 1 / 241, and `two-amd` 2 / 603. These are log counters, not necessarily distinct continuous pauses.

Archive: `out/handoff-0142/` (per-run configs, logs and safety checks, `traces/`, `timing-summary.txt`, and system probes). The base config was copied from report 0141, not edited in place. Runner and token/trace checks: `.ai/runs/0142-runner.py` and `.ai/runs/0142-analyze.py`. No pi sessions or pi-agent folders.
