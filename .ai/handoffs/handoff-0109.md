# Handoff 0109

## Tier
2

## Objective
Publishable benchmarks of five card combinations, each with the config setup writes for it, all with the MTP drafter,
each with `./bench.sh --config <config>.json --runs 5 --long 64k,128k` (the Human User's choice, 2026-12-17).

| Name | Cards | Setup choice |
|---|---|---|
| `4070-ti-super` | RTX 4070 Ti SUPER alone | CUDA |
| `r9700-gpu0` | AMD card 0 alone | HIP, `--gpu 0` |
| `2xr9700` | both R9700s | HIP, `--gpus 0,1` |
| `4070-ti-super+1xr9700-gpu0` | NVIDIA + AMD card 0 | MixedGPU, answer 4 (or `--gpu 0`) |
| `4070-ti-super+2xr9700-gpu0` | NVIDIA + both R9700s | MixedGPU, answer 3 |

**First rule: `HSA_ENABLE_SDMA=0` in every run**, also for the CUDA-only and HIP-only benchmarks (export it in the
shell that starts `bench.sh`).

## Context
- **This is handoff 0108 again.** Report 0108 stopped before any run: setup's MTP check writes
  `mtp/tensors/verified.json` into `~/workspace/Strata-data/`, which the handoff forbade, and setup remembers its
  settings outside the clone. Both are settled now (`.ai/PROJECT.md`, 2026-12-17): Strata's own bookkeeping files may
  be written in the large-input location, no model, pack or drafter file may change, and setup in an agent clone
  runs with `STRATA_SETTINGS_FILE=<clone>/settings.json`. **An explicit instruction of the Human User in your session
  overrides the project file and this handoff** (`.ai/PROJECT.md`, "The Human User's word").
- Since `cfcbe1303` setup builds the MixedGPU HIP engine without llama.cpp's MMQ (`-DSTRATA_MMQ=OFF`, vanilla's), and
  writes `"drafting": "mtp"` for a MixedGPU config. **The MixedGPU engine has not run without MMQ yet**: the two
  MixedGPU benchmarks here are its first runs.
- Vanilla's Auto picks DFlash2 on a layer split and setup writes no `"drafting"` key for CUDA or HIP configs: add
  `"drafting": "mtp"` to those three configs yourself (a top-level key beside `"args"`). The benchmark report has a
  "Drafter:" line; it must say "MTP draft layer" in all five.
- `bench.sh --long 64k,128k` runs vanilla's suite (4K, 16K, agent, 32K) and then 64K and 128K prompts.
- All five at 262,144 context (`--context 262144`), so setup writes `--kv-resident 32768` where it streams the K/V.
- Report 0107's safety stop was a false positive: the process check matched its own shell. The after-run leftover
  check must exclude its own process tree (e.g. `pgrep -f` lists itself; compare against the engine and server
  executables, not a command-line substring).

## Tasks
1. Make the configs with setup, from this commit, in fresh clones under `out/handoff-0109/`: one for CUDA, one for
   HIP-only, one for MixedGPU (two setup runs; copy the config after each, since the second run rewrites it). For
   every setup run: `STRATA_SETTINGS_FILE=<clone>/settings.json`, `--setup --no-start --context 262144
   --data-dir ~/workspace/Strata-data --gguf-dir <the IQ3_XXS folder under ~/models/>`, the backend and card options
   of the table, and `ROCM_PATH=/opt/rocm/core-10.1` for HIP. Setup may write its bookkeeping files in
   `Strata-data` (such as the MTP check's `verified.json`). **If it would download, or change, add or delete a model,
   pack or drafter file, stop and report** instead. Record any file setup wrote outside its clone.
2. Copy the five configs to `out/handoff-0109/configs/<name>.json`; add `"drafting": "mtp"` where missing. Record
   for each: `"exe"`, `"gpu"`, `--kv-resident`, `--prefill`, `--pipeline-windows`, the front options, and the
   engines' CMake values of `STRATA_MMQ` and `STRATA_MIXED_SPLIT`. Name AMD card 0's PCI address and link.
3. Run the five benchmarks one after the other, each from the clone that owns its config, nothing else on the GPUs:

   ```sh
   export HSA_ENABLE_SDMA=0
   ./bench.sh --config <config>.json --runs 5 --long 64k,128k --out out/handoff-0109/results/<name>
   ```

   (`--out` an absolute path into this repository's `out/`.) Order: `2xr9700`, `4070-ti-super+2xr9700-gpu0`,
   `r9700-gpu0`, `4070-ti-super+1xr9700-gpu0`, `4070-ti-super`. After each, the after-run check (devices, leftovers,
   `journalctl -k -p err --since`).
4. A configuration that does not start, or a request that fails, is a result: keep the log, name the reason, go on.

## Constraints
- No source changes except ordinary fixes to `tools/strata_bench.py`'s marked MIXED_SPLIT hooks, if the report cannot
  be written; say what changed. The Human User's own configs, engines and checkouts stay as they are. Outputs in
  `out/handoff-0109/`. One GPU job at a time. One benchmark run per configuration, as the Human User asked; repeated
  starts are not required.

## Hardware Test Budget
150 minutes (five benchmark runs including model loading; the builds do not count). The 4070 Ti SUPER alone reads
long prompts slowly; if its 128K prompts would push past the budget, stop that run after its 64K results and say so.

## Completion Criteria
- Five results folders (`README.md`, `results.json`) under `out/handoff-0109/results/`, or the reason a configuration
  has none.
- The five configs and their recorded values (task 2).

## Reporting
- One table, a row per configuration: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat decode, agent decode (medians
  with min-max), the drafter line, failed requests.
- The two MixedGPU rows against `2xr9700` and `r9700-gpu0`: where they are faster or slower. Ranges decide;
  overlapping ranges are "no measurable difference".
- Whether the MixedGPU engine without MMQ ran correctly (no failed requests, no non-finite logits in the logs).
