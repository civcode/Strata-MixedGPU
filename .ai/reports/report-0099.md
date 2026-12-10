# Report 0099

**Tier 1 — Complete.** MixedGPU installed from `release/mixed-split-preview` with one RTX 4070 Ti SUPER and AMD GPU 0 (Radeon AI PRO R9700). It answered, parked and restored a conversation, and stopped with SIGINT. The copied two-R9700 configuration also started, answered, and stopped. The implementation is `3cfcca56e`, based on handoff commit `70cff17f87`.

## Path taken

- **(a) Same-card split:** On the starting engine, layers 15–31 and 32–47 could share the first R9700 with `--split-device 0 --conversation-cache-mib 0`. A greedy chat answered “Hello”. The first attempt reached READY but the driver polled the wrong port; passing `--port` fixed the test. This path was rejected because vanilla does not support conversation parking on a same-card split.
- **(b) One local stage:** `src/program/generate.cpp` now recognizes one visible host GPU with no explicit cut (`auto` is accepted), omits pipeline options on both sides, and bounds verifier windows to the shared buffer. It rejects a multi-card plan that loses all its later cards rather than running without the seam. The host prefill path and verifier both start at `front_lb` and run through the output head. The existing first-stage run/commit wiring is shared by the single- and multi-stage paths; it has no downstream ready word on the sole stage. `src/prefill/prefill.cpp` uses the chunk path for a terminal stage with remote input, so it requests CUDA rows rather than taking the local layer-major path. Every engine change is guarded. No new scheduling, cache operations, or link messages.
- **Setup:** The marked hooks accept `--gpus 0` as `--gpu 0` and offer MixedGPU with one usable AMD card. Setup writes no local split or pipeline flags for one AMD card; it keeps the conversation cache available. Multi-card setup still writes `--pipeline-windows 2` unless explicitly set. The manual config converter also accepts a single-card selection. README, MixedGPU documentation and the divergence list were updated.
- **(c) Not needed for this batch:** One-card decode windows are serial; prompt chunk read-ahead is still available. The two-R9700 spot checks did not show a large decode gap on this workload. No new pipeline scheduling was attempted.

## Hardware validation

Linux, ROCm 10.1, CUDA 13.0; Qwen3.8-Flash-Next GSQ-RCO IQ3_XXS. New setup-built HIP and CUDA binaries passed `check_launch.py`. Setup used `--setup --backend mixed_split --gpus 0 --family qwen --model IQ3_XXS --gguf-dir … --context 32768 --vision no --yes --no-start` with existing shards and separate copies of the pack and MTP files. The saved config selected only GPU 0, with 15 layers on NVIDIA. Plain `./setup.sh` started it; the server answered “Hello”. After SIGINT, setup printed `stopped.` and returned its usual status 1; the front link ended cleanly and no process remained.

- **Greedy:** Across three fresh HIP/MixedGPU pairs, the first answer tokens for the capital and planet prompts matched (`Paris`, `Earth`). For “two plus two equals”, HIP chose `4` and MixedGPU `four`; `four` was second in HIP's top five, **0.117 nat** behind `4` in every pair. All pairs meet the RC equality/near-tie rule. One MixedGPU run also exercised manual `--layer-split auto --pipeline-windows 2`; it logged that the pipeline was off and answered correctly.
- **Restore:** A four-request A/A/B/A chat, retaining the actual earlier replies, parked conversation A, then restored **444 tokens** in 20.1 ms. The resumed request reused those 444 tokens, read 25 more, and correctly answered `Ash`. The engine and front ended cleanly.
- **Two AMD cards:** At 32K and again with the daily config at its original 256K ceiling and vision helper, GPU 0 ran layers 15–30 and GPU 1 layers 31–47. Both answered “Hello” and the longer text request, and shut down cleanly. The 256K-ceiling run used requests with repetition penalties off to exercise vanilla's two-stage decode pipeline. No image request or deep context was run.

### Speed

Three sequential, alternating starts per mode (HIP, MixedGPU, repeated), one R9700 in each mode, plus the 16 GB RTX 4070 Ti SUPER in MixedGPU. HIP used a separate `STRATA_MIXED_SPLIT=OFF` build with the same HIP MMQ options. Same 32K text settings, MTP and expert mmap, no prompt or conversation cache, no tracing. Engine timings for the same **1,421 prompt / 96 generated tokens** request after the short probes; median [min–max], tok/s.

| Mode | Prompt | Decode |
| --- | ---: | ---: |
| HIP-only, 1× R9700 | 898.5 [842.7–907.2] | 90.3 [90.2–90.4] |
| MixedGPU, RTX 4070 Ti SUPER + 1× R9700 | 1304.7 [1300.6–1317.3] | 116.1 [115.8–116.5] |

MixedGPU was **45% faster for prompt reading** and **29% faster for decode** here. Two R9700s plus the same NVIDIA card gave 1962.7 prompt / 116.6 decode tok/s at 32K (decode fell back to serial with request penalties), and 1923.6 / 114.8 at the 256K ceiling with penalties off and the pipeline enabled. These are spot checks with different settings, not long-context or matched pipeline benchmarks.

## Checks and safety

- `check_off_is_vanilla.py`: **6/6**. Mixed seam CTest: **2/2**. `pytest -q mixed_split/tests tools/test_setup_*.py`: **1012 passed, 1 skipped**. Manual config conversion passed for integer, one-item list, and two-card selections. `git diff --check` passed.
- Sequential GPU runs, within budget, with `HSA_ENABLE_SDMA=0`. An initial inventory-only NVIDIA query without that setting was discarded; inventory was repeated with it. An already-running server exited before the first test job; it was not stopped or modified by this batch.
- Boot unchanged; no coredumps, new kernel stop signals, or non-finite logits. Baseline records include the 15:01–15:02 driver initialization, a 15:01:29 display timeout, AMD resume at 16:03 and workqueue restore records at 16:13–16:54 on December 10. New non-stop worker records: KFD release at 19:36:29 (before the first test), `mmput_async_fn` at 19:47:24. Swap used: 791 → 896 MiB. No test server or engine remained.
- Raw logs, copied run configs, request results and driver are in the local archive under `0099/`; no original run files or model files were changed. The previous local branch tip is retained as `backup/mixed-split-preview-before-0099` after syncing to the remote's rewritten history. Pre-existing untracked run files were left alone.
