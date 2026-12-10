# Report 0100

**Tier 1 — Complete on the measured suite.** One RTX 4070 Ti SUPER + one Radeon AI PRO R9700 now overlap decode windows. On the short no-penalty suite, pipelined decode was **146.3 vs 138.4 tok/s** for one-stage MixedGPU serial (+5.7%), and **114.8 tok/s** for HIP-only. Pipelining was faster for Python and counting, **slower for prose**, and reduced prefill throughput on the longer prompt. It is not a universal speedup. The implementation is `88d853119`, based on `21808d6d78`.

## Layout and setup

- **c2b**, implemented in `src/program/generate.cpp` under `STRATA_MIXED_SPLIT`: with one visible HIP device, no explicit cut and pipelining with MTP requested, stage 0 holds `[front_lb, front_lb + 2)` and stage 1 is a full `GpuStage` on the same device. The test split was CUDA 0–14, HIP stage 0 15–16, HIP stage 1 17–47. There is no `split_same`: the stages have separate verifiers, sessions and caches.
- The first build exposed a startup-only helper-device preflight that rejected the primary GPU. The shared-device stage now skips that helper check; its ordinary allocations still check whether they fit. Stage 1 sizes its cache from free VRAM **after** stage 0's cache, reserving room for stage 0's pending verifiers, snapshots and owned prompt buffers. The existing prefill and decode paths use the generated cut. There is no change to the pipeline loop, sampling, cache operations or protocol, and no new assumption about how many cards the CUDA worker uses.
- Setup defaults to `--pipeline-windows 2` on one AMD card as on two, and preserves explicit `0`. No extra flag or config key is needed. The config converter preserves an explicit pipeline value. `--pipeline-windows 0` selects the single-stage 0099 path. The vanilla per-request serial fallback uses the two loaded stages if the pipeline is enabled at startup. Changing that placement per request or making penalties work inside the pipeline is outside this handoff.

## Hardware validation

ROCm 10.1, CUDA 13.0, IQ3_XXS, 32K context limit for the one-AMD tests. Setup rebuilt both engines with `--backend mixed_split --gpus 0` and the existing model files and copied pack/MTP from 0099. `check_launch.py` accepted the installed pair. Plain setup start, chat and SIGINT stop worked; the wrapper returned its usual status 1 after printing `stopped.` Direct server runs exited 0.

- **Pipeline:** The start line reported two verifiers per stage and two stages overlapping. The vanilla trace (`STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_TRACE`) showed 34 speculative front-stage intervals overlapping the previous last-stage window, median **5.94 ms** of overlap between logged launch/finish events. The trace recorded 22 undo events normally and 38 with `STRATA_PIPELINE_FORCE_MISS=1` (39 speculative front-stage launches). Trace runs were excluded from the speed table.
- **Correctness:** First greedy answer tokens matched HIP for the capital and planet prompts. For arithmetic, HIP chose `4` and pipelined MixedGPU chose `four`; `four` was HIP's second choice, 0.117 nat behind, including with forced misses. On the 96-token prose probe, the first differences vs HIP in the trace and forced-miss runs were at token 61, second choice, 0.086 nat behind. The normal suite runs either matched all 96 prose tokens or differed first by a second-choice token 0.080 nat behind. Forced and normal traces also differed from each other once at token 79, by 0.247 nat, a near-tie. No bit-exact equivalence claimed.
- **Restore and fallback:** A/A/B/A chat restored 444 tokens in 17.7 ms and answered `Ash` after reading 25 more tokens. An explicit presence penalty on an active two-stage host took the existing serial fallback and answered. Both runs stopped cooperatively.
- **Two AMD cards:** The copied daily config at its original 256K ceiling with its vision helper started with layers 15–30 and 31–47 on separate R9700s. It answered two text requests and stopped cleanly. The multi-card placement and pipe are unchanged. No deep context, image input, non-IQ3_XXS model, or multi-NVIDIA run was tested. The existing front worker still refuses a local split of its own.
- **Expert caches, one AMD:** Pipelined HIP stages held **1,024 (1.34 GiB)** and **13,584 (23.91 GiB)** slots; the CUDA front held **7,680 (10.71 GiB)**. The serial comparison held 14,903 HIP and the same 7,680 CUDA slots.

### Speed

Three sequential starts per mode, rotating order, same 32K settings and non-penalized greedy requests. Serial and pipelined MixedGPU used the same setup-built binaries, with `--pipeline-windows 0` or `2`. HIP-only used the 0099 option-OFF build with the same HIP MMQ options. No prompt or conversation cache, no tracing; `STRATA_IQ_MT_MIN=1`. Each measured suite used the same prose (1,421 prompt / 96 output tokens), Python (53 / 192) and counting (34 / 192) requests after the greedy probes. Tok/s median [min–max]; suite decode is total tokens divided by total engine decode time per run.

| Mode | Prose prompt | Prose decode | Python decode | Counting decode | Suite decode |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIP-only, 1× R9700 | 896.7 [896.5–897.7] | 84.6 [84.3–84.9] | 117.9 [117.6–118.3] | 135.7 [135.6–135.7] | 114.8 [114.7–115.1] |
| MixedGPU serial, RTX 4070 Ti SUPER + 1× R9700 | 1320.0 [1307.5–1325.6] | 102.6 [102.0–103.9] | 143.6 [141.9–144.0] | 161.3 [160.7–162.2] | 138.4 [137.7–139.5] |
| MixedGPU pipelined, same cards | 897.4 [890.7–914.0] | 91.9 [87.7–95.1] | 160.6 [158.4–162.1] | 193.5 [182.6–193.9] | 146.3 [145.1–150.7] |

Pipelined Python gained 12%; prose decode lost 10%. The first prose-only round also lost decode throughput (89.7 vs 103.5 tok/s, three-run medians). The split's auto prompt chunk was 1,024 tokens on one AMD card, limited by the small stage's cache loan. Use `--pipeline-windows 0` if prose or prompt throughput dominates. These short tests are not a live agent speed claim; neither c2a nor a change to vanilla's pipeline was needed to show the measured overlap and suite speedup.

### Serial-decode counts (read-only)

- Owner's `strata-*.log*`: **45** `repetition penalties (penalty_last_n)` notices; **0** `coupled draft sampling` notices. The engine logs once per reason per process, so these are notice counts, not request counts.
- Recorded pi session: **0 of 107** requests carried explicit repetition, presence or frequency penalties or penalty-window fields. This does not count effective server defaults.

## Checks and safety

`check_off_is_vanilla.py`: **6/6**; mixed CPU CTest **2/2**; setup and mixed Python tests **1012 passed, 1 skipped**. `git diff --check` passed. Engine changes are guarded; setup changes are in the marked block. Updated `docs/MIXED_SPLIT.md`, the divergence and design notes, and the README.

All GPU jobs ran sequentially with `HSA_ENABLE_SDMA=0`, within budget. No boot change, coredump, non-finite logits, new kernel stop signal or leftover server/engine. Baseline records included 15:01–15:02 driver initialization, 15:01:29 display timeout, 16:03 resume, 16:13–16:54 AMD restore workqueues and the 19:36 KFD release notice on December 10. New record signal: AMD restore worker at 20:12:25; a 311 ms driver pause was logged on the two-AMD run. Swap used fell from 878 to 820 MiB. Raw evidence and copied configs are in the local archive under `0100/`. Owner's run files, logs and recording were not edited.
