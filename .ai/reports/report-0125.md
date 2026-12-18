# Report 0125

**Completed.** On two Radeon AI PRO R9700 cards, this basic same-session quick check measured v0.2.34 **7.5% / 4.1% / 3.1% faster at 32K / 64K / 128K prompt medians**, respectively, with within-run ranges apart. At 4K and 16K the ranges overlap; chat and agent decode ranges also overlap. One fresh start per release does not establish run-to-run spread. The actual draft-head vocabulary sizes differed between releases despite both using MTP and `draft_vocab: cjk`, so the decode comparison is not fully controlled.

## Results

Tok/s, median (minimum–maximum). Three fresh prompt requests per size, nine chat responses and 15 agent follow-up turns per release. Percentage is the difference of medians, v0.2.34 versus 0.2.15; “overlap” refers to the displayed within-run ranges, not statistical confidence intervals.

| Metric | 0.2.15 | 0.2.34 | Difference | Ranges |
|---|---:|---:|---:|---|
| 4K prompt | 2975.7 (2846.3–2978.4) | 2940.2 (2813.6–2940.4) | −1.2% | overlap |
| 16K prompt | 4122.8 (4070.7–4135.8) | 4070.0 (4050.9–4073.1) | −1.3% | overlap |
| 32K prompt | 4637.7 (4635.1–4640.3) | 4986.7 (4961.1–4988.1) | +7.5% | apart |
| 64K prompt | 5580.9 (5537.6–5613.5) | 5809.4 (5771.8–5844.5) | +4.1% | apart |
| 128K prompt | 5982.2 (5963.8–5989.1) | 6166.9 (6159.0–6186.0) | +3.1% | apart |
| Chat decode | 92.6 (79.9–132.3) | 105.6 (87.0–189.3) | +14.0% | overlap |
| Agent decode | 95.0 (67.0–110.8) | 96.5 (81.8–118.4) | +1.6% | overlap |

The 0.2.15 side is the 0109 HIP engine, vanilla 0.2.15 with the project's carried pinned-snapshot divergence, not a byte-identical upstream build. The 0.2.34 checkout is upstream tag `v0.2.34`, commit `eb6613fa60b2cf8ce565bd240950988ff67baf22`; engine-info versions were 0.1.61 and 0.1.84. Both used the same checkout's quick benchmark client, thinking off, temperature 0, and their own release's server. The workload is speed only; correctness was not tested.

## Setup and actual configuration

- Cloned v0.2.34 into `out/handoff-0125/v0234-hip`, read its setup help, and ran HIP source setup with a clone-local `STRATA_SETTINGS_FILE`, `ROCM_PATH=/opt/rocm/core-10.1`, GPUs 0,1, 262,144 context, IQ3_XXS, existing GGUFs and data, MTP and explicit `cjk` draft vocabulary. The setup installed build dependencies in its own virtual environment and built the HIP engine and vision helpers; no system package was installed.
- The first setup attempt stopped before downloading or changing anything because the entire data directory was read-only. For the successful attempt a temporary writable namespace overlay exposed the existing `models`, `packs`, `mtp` and `dflash2` subdirectories read-only at their normal paths. Setup's write-access probe ran only in the overlay. Its MTP verifier tries to rewrite `tensors/verified.json`, a bookkeeping stamp; read-only protection prevented that, and all 31 existing pinned tensor stamps already matched. Setup reported model files, existing pack and existing MTP runtime present. No model, pack or drafter payload was downloaded, added, changed or deleted. The existing shared data and model files were not written.
- The setup-generated 0.2.34 config did not specify `drafting`; the handoff's copied config `out/handoff-0125/2xr9700.json` sets `mtp`. `bench_set.py` added `HSA_ENABLE_SDMA=0` to both copies. Both `/metrics` engine records report `drafting: mtp`; both configs specify `draft_vocab: cjk` and the same existing MTP runtime.
- Engine startup nevertheless says the 0.2.15 draft head covers **106,299 tokens** (178.4 MiB), while 0.2.34 covers **50,150 tokens** (84.2 MiB). The cause was not investigated; this is a material caveat for decode comparisons. The 0.2.34 log also reports an FP16 weight cache of 1,706 MiB on one card and 0 MiB on the other; no corresponding startup line was found in the 0.2.15 log.
- Both configs used `--prefill auto`, `--spec 4`, `--spec-min-p 0.5`, `--kv int8`, `--kv-resident 32768`, `--vram-reserve-mib 700`, auto two-GPU layer split and vision. Both engines chose an 8,192-token prompt chunk, two prefill stages, layers 0–23 / 24–47, pipeline windows 2, 24,576 resident expert slots and a 40,925 MiB arena. Setup warned that v0.2.34 had no hipBLASLt tuning table for the installed version and would use plain hipBLAS for prompt dense products.

## Safety and evidence

All setup GPU probes and both benchmark runs used `HSA_ENABLE_SDMA=0`. Both setup after-run checks and both benchmark after-run checks were normal; scoped kernel error logs were empty. Neither benchmark reported failed requests or non-finite logits. The 0.2.34 engine logged a 622 ms driver pause between requests. No benchmark, server or engine remained. Handoff 0124 was not run.

Raw setup logs, clone, copied configuration, benchmark configs, results, server and engine logs, check states, `set/summary.md` and `set/finished` are in `out/handoff-0125/`. Inputs are `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, `mtp-rt` and `bench-suite` in `.ai/DATA.md`. No source code was changed.
