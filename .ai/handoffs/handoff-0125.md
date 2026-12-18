# Handoff 0125

## Tier
2

## Objective
Is vanilla Strata **v0.2.34** (2026-12-18) faster or slower than **0.2.15** on this machine? That decides whether
MixedGPU moves up (the Human User, 2026-12-18). Same model, same drafter (MTP), same benchmark client, setup's own
configs for each release: 2x R9700, one R9700, the RTX 4070 Ti SUPER alone.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0084: 0.2.16 read prompts 15-20% slower than 0.2.15 on 2x R9700; the cause is unknown (MMQ is not it,
  report 0107). Since then upstream has 4,995 more commits, a new layout (`engine/`, `terminal/`, `app/`) and R9700
  work (`STRATA_KQP_R9700`, WMMA prompt attention).
- Vanilla's own bench (`terminal/tools/strata_bench.py`) stops its server with SIGKILL after 90 s, which the project's
  process rule forbids. So every run here is measured by **this checkout's** `tools/strata_bench.py --url` against a
  server started by `bench_set.py --serve-from-checkout` from the run's own checkout (Chat AI, stub-tested): the
  0.2.34 server for 0.2.34, this checkout's server for 0.2.15. The same client measures both.
- 0.2.15 configs and engines: report 0109's (`out/handoff-0109/configs/`), served from this checkout.

## Tasks
1. Two clones of vanilla v0.2.34 (`git clone https://github.com/Niko1221/Strata.git`, `git checkout v0.2.34`) under
   `out/handoff-0125/`: `v0234-hip` and `v0234-cuda`. In each, run its setup (`./setup.sh --setup --no-start`; read
   `--help` first, the options may have changed) with `STRATA_SETTINGS_FILE=<clone>/settings.json`, context 262,144,
   the existing model files and data folder (`--gguf-dir`, `--data-dir ~/workspace/Strata-data`), `ROCM_PATH` as in
   `.ai/PROJECT.md` for HIP. HIP: one config with both R9700s (`--gpus 0,1`) and one with card 0 (`--gpu 0`), copied
   after each setup run; CUDA: the 4070. Add `"drafting": "mtp"` if setup leaves it out. **If 0.2.34's setup would
   download, or change, add or delete a model, pack or drafter file in `~/models/` or `Strata-data`, stop and
   report**: the Human User decides. Record each config's options and the engines' build options.
2. Dry run, then the set, detached; watch `summary.md` until `finished`:

   ```sh
   H=out/handoff-0109; N=out/handoff-0125
   setsid nohup python3 mixed_split/tools/bench_set.py --out $N/set --serve-from-checkout \
     --bench "--runs 3 --long 64k,128k" \
     2x-0215-1=.:$H/configs/2xr9700.json 2x-0234-1=$N/v0234-hip:$N/configs/2xr9700.json \
     2x-0215-2=.:$H/configs/2xr9700.json 2x-0234-2=$N/v0234-hip:$N/configs/2xr9700.json \
     1x-0215=.:$H/configs/r9700-gpu0.json 1x-0234=$N/v0234-hip:$N/configs/r9700-gpu0.json \
     nv-0215=.:$H/configs/4070-ti-super.json nv-0234=$N/v0234-cuda:$N/configs/4070-ti-super.json \
     > $N/set.out 2>&1 < /dev/null &
   ```

   (Put the 0.2.34 configs in `$N/configs/` under these names.)
3. Quote each engine's start-up lines that differ between the releases (prompt path, chunk sizes, expert slots,
   arena, KV residency) and the `machine.engine_info` of each run.

## Constraints
- Ordinary fixes to `mixed_split/tools/bench_set.py` only. No changes in the 0.2.34 clones' sources. Outputs in
  `out/handoff-0125/`. One GPU job at a time.

## Hardware Test Budget
100 minutes (eight quick checks of about 9 minutes; the builds and setup do not count).

## Completion Criteria
- `set/summary.md` and `finished`, eight results folders, or the reason one has none.

## Reporting
- One table: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat and agent decode (medians with ranges), per run.
- 0.2.34 against 0.2.15 per card set, in percent; ranges decide.
- What 0.2.34's setup chose differently (options, drafter, chunk sizes, KV residency).
