# Handoff 0106

## Tier
2

## Objective
Find where NVIDIA + 2x R9700 loses prompt speed against the two R9700s alone (about 20% at 16K and 32K), test three
ways to recover it, and measure the two R9700s alone at vanilla's own settings, so the published comparison is fair.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (the sweep tool sets it in every variant and refuses another value).

## Context
- Chat AI's estimate (not measured): with 8K chunks through three stages, a 32K prompt takes about 6 stage steps of
  ~1.2 s, so the slowest stage reads at ~6,600 tok/s; an R9700 stage of 16-17 layers should manage ~10,000. The
  RTX 4070 Ti SUPER with 15 layers is the likely slowest stage. The OCuLink link carries ~40 KB per token (~0.2 s per
  32K prompt) and no experts (the front stage holds all 7,680), so it is not the main cause.
- The CUDA front-stage engine is built without llama.cpp's MMQ prompt kernels (`STRATA_MMQ=OFF`, vanilla's CUDA
  default; Strata's own prompt kernels cover what they can). `-DSTRATA_MMQ=ON` builds the MMQ path; with
  `-DSTRATA_MMQ_TAB=ON` as well, `STRATA_MMQ_DIRECT=1` lets the prompt's MMQ read resident experts in their cache slots
  (`docs/DETAILS.md`: faster prompt reading when every expert is resident, as on the front stage).
- Vanilla's own rule for two AMD cards (`docs/MULTI_GPU.md`): on gfx12 the pipelined decode is on by default when the
  drafter sits on the first card, which it does by default. The Human User's HIP-only config instead sets
  `--pipeline-windows 2` with `STRATA_PIPELINE_AUTO=0`, `STRATA_MTP_STAGE0=0` (drafter on the last card) and
  `STRATA_SPLIT_OVERLAP=1`. It is not known which of these gave the published 2x R9700 numbers (agent decode 78).
- Engine sources have not changed since `69c8e6b0e`: `build-0103-hip`/`build-0103-cuda` are this commit's engines.
- `chunk_sweep.py` (Chat AI, dry run only): new variant `hip-2` (the `--two` config without the front stage), and
  `--variant` items `env:NAME VALUE`, `del FLAG` and `--front-exe PATH`.
- Setup now gives the front stage `--vram-reserve-mib 300` on an NVIDIA card without a display (report 0105); every
  mixed variant below has it.

## Tasks
1. Build two CUDA front-stage engines from this commit with the hand-build commands (`docs/MIXED_SPLIT.md`, CUDA part),
   adding `-DSTRATA_MMQ=ON` into `build-0106-cuda-mmq/`, and `-DSTRATA_MMQ=ON -DSTRATA_MMQ_TAB=ON` into
   `build-0106-cuda-mmqtab/`. Record their CMake options.
2. **Per-stage timings**, one round: the base mixed variant with `env:STRATA_TRACE 1`. From its server log, take the
   32K prompt's `strata trace: prompt chunk ... stage [lb,le) ... ms` lines of both processes and give, per stage
   (front, AMD 1, AMD 2), the time per 8K chunk and when each stage starts and ends the prompt.

   ```sh
   python3 mixed_split/tools/chunk_sweep.py --two out/handoff-0102/source-2.json --out out/handoff-0106/trace \
     --host-exe build-0103-hip/strata --max-context 262144 --rounds 1 --only m-trace \
     --variant "m-trace=2-auto:--front-exe build-0103-cuda/strata,front:--vram-reserve-mib 300,env:STRATA_TRACE 1"
   ```
3. **The sweep**, 3 rounds, 8 variants (24 runs):

   ```sh
   F=build-0103-cuda/strata
   python3 mixed_split/tools/chunk_sweep.py --two out/handoff-0102/source-2.json --out out/handoff-0106/sweep \
     --host-exe build-0103-hip/strata --max-context 262144 \
     --only m-base,m-fl12,m-fl10,m-mmq,m-mmqdirect,v-auto,v-serial,v-user \
     --variant "m-base=2-auto:--front-exe $F,front:--vram-reserve-mib 300" \
     --variant "m-fl12=2-auto:--front-exe $F,front:--vram-reserve-mib 300,--front-layers 12" \
     --variant "m-fl10=2-auto:--front-exe $F,front:--vram-reserve-mib 300,--front-layers 10" \
     --variant "m-mmq=2-auto:--front-exe build-0106-cuda-mmq/strata,front:--vram-reserve-mib 300" \
     --variant "m-mmqdirect=2-auto:--front-exe build-0106-cuda-mmqtab/strata,front:--vram-reserve-mib 300,env:STRATA_MMQ_DIRECT 1" \
     --variant "v-auto=hip-2:del --pipeline-windows" \
     --variant "v-serial=hip-2:--pipeline-windows 0" \
     --variant "v-user=hip-2:--pipeline-windows 2,env:STRATA_PIPELINE_AUTO 0,env:STRATA_MTP_STAGE0 0,env:STRATA_SPLIT_OVERLAP 1"
   ```

   Do not pass a global `--front-exe`: it would override the variants' front engines. For each `v-*` variant, quote
   the start-up line that says whether the pipelined decode is on and where the draft layer loads.
4. A variant that does not start (a front build that fails, an option the engine refuses) is a result: keep the log,
   name the reason, and go on with the others.

## Constraints
- Change only `mixed_split/tools/chunk_sweep.py` (ordinary fixes). No engine source changes; `engine/`,
  `engine-front/` and `build-0103-*` stay as they are. Copies of configs only; outputs in `out/handoff-0106/`. One GPU
  job at a time.

## Hardware Test Budget
90 minutes (1 trace run, 24 sweep runs; the builds do not count).

## Completion Criteria
- The per-stage timings of the trace run.
- `out/handoff-0106/sweep/summary.md` with both tables for every variant that started.

## Reporting
- The per-stage table, and which stage is the slowest.
- Both sweep tables, copied into the report.
- For prompt speed: does fewer front layers or an MMQ front build close the gap to the best `v-*` variant, and what does
  each cost in decode? Ranges decide; overlapping ranges are "no measurable difference".
- Which `v-*` variant is vanilla's best on 2x R9700 (agent decode and prompt speed), and the `v-*` start-up lines.
