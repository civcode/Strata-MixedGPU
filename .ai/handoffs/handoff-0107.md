# Handoff 0107

## Tier
2

## Objective
Test the Human User's hypothesis on the AMD side: does llama.cpp's MMQ prompt path make the two R9700s read prompts
faster than Strata's own kernels? Measure it with the config setup actually writes (262K, `--kv-resident 32768`), and
reproduce the Human User's 2x R9700 32K figure (5,497 tok/s) in the same session as the reference.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (the sweep tool sets it in every variant and refuses another value).

## Context
- **Correction to reports 0102-0106:** their source config (`out/handoff-0102/source-2.json`) was written for a smaller
  context and had no `--kv-resident`; `--max-context 262144` raised it to 262K with all of the K/V in VRAM. Setup
  never writes that on this PC: from 64K up it streams the K/V when the RAM holds it (`setup.py`
  `kv_streaming_wanted`, `--kv-resident 32768`). Those reports' absolute numbers are therefore below what setup's
  configs give. `chunk_sweep.py` now refuses such variants unless `--allow-resident-kv` is passed.
- The Human User's run (2026-12-17, `tools/strata_bench.py --long --runs 10`, thinking off, 2x R9700, HIP-only, the
  engine setup built from `main` `9d80eefa`): 4K/16K/32K prompt 3,231 / 4,732 / 5,497, chat decode 94.5, agent about
  78. Its config's args: `--pack iq3_xxs --native ... --ple-gguf ... --expert-profile ... --expert-cache auto
  --prefill auto --spec 4 --spec-min-p 0.5 --mtp rt --max-context 262144 --kv int8 --kv-resident 32768 --vision
  --vram-reserve-mib 700 --adapt-every 1 --adapt-swaps 80 --adapt-decay 0.97`, `"gpu": [0, 1]`, backend hip. The
  `--adapt-*` options came from a calibration on the NVIDIA card alone (`tools/calibrate.py`); they tune decode only.
- **What vanilla 0.2.15 already does (Chat AI, from the source, not measured):** setup builds the HIP-only engine with
  `-DSTRATA_MMQ=OFF` (`setup.py`, HIP build: `ON` only for the mixed split). On gfx12 with IQ3_XXS the prompt's
  experts run on Strata's fused int8 kernels by default (`STRATA_PF_FUSED`, `docs/AMD_HIP.md`); `STRATA_PF_FUSED=0`
  keeps MMQ (in an MMQ build). The mixed split's HIP engine (`build-0103-hip`) has `STRATA_MMQ=ON`.
- `chunk_sweep.py` (Chat AI, not run): the `--variant` item `exe: PATH` sets one variant's host engine; do not pass a
  global `--host-exe`, it would override them.

## Tasks
1. Find the config that started the Human User's 2x R9700 run (the args above; the working directory's HIP-only
   config at 262K) and copy it to `out/handoff-0107/source-hip.json`. Record the installed engine's (`"exe"`) build
   folder and its CMake cache values of `STRATA_MMQ`, `STRATA_PREFILL_MMQ` and `STRATA_MIXED_SPLIT`.
2. Build two HIP engines from this commit with setup's HIP-only options (`setup.py`, the HIP `cmake_build` call; ROCm
   as in `.ai/PROJECT.md`), `-DSTRATA_MIXED_SPLIT=OFF`, into `build-0107-hip-nommq/` (`-DSTRATA_MMQ=OFF`) and
   `build-0107-hip-mmq/` (`-DSTRATA_MMQ=ON`). Record the CMake options.
3. **The sweep**, 3 rounds, 6 variants (18 runs):

   ```sh
   N=build-0107-hip-nommq/strata; M=build-0107-hip-mmq/strata
   python3 mixed_split/tools/chunk_sweep.py --two out/handoff-0107/source-hip.json --out out/handoff-0107/sweep \
     --only h-ref,h-nommq,h-mmq,h-mmq-pf0,h-nommq-pf0,h-noadapt \
     --variant "h-ref=hip-2:" \
     --variant "h-nommq=hip-2:exe: $N" \
     --variant "h-mmq=hip-2:exe: $M" \
     --variant "h-mmq-pf0=hip-2:exe: $M,env:STRATA_PF_FUSED 0" \
     --variant "h-nommq-pf0=hip-2:exe: $N,env:STRATA_PF_FUSED 0" \
     --variant "h-noadapt=hip-2:exe: $N,del --adapt-every,del --adapt-swaps,del --adapt-decay"
   ```

   No `--max-context`, no `--host-exe`. `h-ref` is the source as it is, on its installed engine. If the tool does not
   accept a HIP-only source for `hip-2`, fix that (ordinary fix) and say what changed. Dry-run first and check each
   config: `--kv-resident 32768` present, the right `"exe"`, the env.
4. For each variant, quote the start-up lines that say how the prompt's experts run (fused, MMQ, FP16) and the KV
   streaming line. If no line says it and `rocprofv3` is installed, run one 4K prompt of `h-mmq` and `h-mmq-pf0` under
   `rocprofv3 --kernel-trace --stats` and list the five kernels with the most time (at most 15 minutes in all); else
   say that it could not be shown.
5. A variant that does not start, or an engine that refuses `STRATA_PF_FUSED=0`, is a result: keep the log, name the
   reason, and go on.

## Constraints
- Change only `mixed_split/tools/chunk_sweep.py` (ordinary fixes). No engine source changes; installed engines,
  `engine/`, `engine-front/` and `build-0103-*` stay as they are. Copies of configs only; outputs in
  `out/handoff-0107/`. One GPU job at a time.

## Hardware Test Budget
100 minutes (18 sweep runs, the optional kernel trace; the builds do not count). Agreed by the Human User.

## Completion Criteria
- `out/handoff-0107/sweep/summary.md` with both tables for every variant that started.
- The installed engine's CMake values (task 1) and the start-up lines (task 4).

## Reporting
- Both sweep tables, copied into the report.
- Does `h-ref` reproduce about 5,497 at 32K? If not, what differs.
- MMQ: `h-mmq-pf0` against `h-mmq` (the expert kernels alone), `h-mmq` against `h-nommq` (the build alone), and
  `h-nommq-pf0` (the path without either). Ranges decide; overlapping ranges are "no measurable difference".
- `h-noadapt` against `h-nommq`: does the calibration's `--adapt-*` change agent decode on 2x R9700?
