# Handoff 0125

## Tier
2

## Objective
A basic comparison (the Human User, 2026-12-18: "just get a basic comparison", no repeated A/B rounds): is vanilla
Strata **v0.2.34** faster or slower than **0.2.15** on 2x R9700? That decides whether a full comparison, and then a
rebase of MixedGPU, is worth it. Same model, same drafter (MTP), same benchmark client.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0084: 0.2.16 read prompts 15-20% slower than 0.2.15 on 2x R9700; the cause is unknown (MMQ is not it,
  report 0107). Since then upstream has about 5,000 more commits and a new layout (`engine/`, `terminal/`, `app/`).
- Vanilla's own bench (`terminal/tools/strata_bench.py`) stops its server with SIGKILL after 90 s. So both runs are
  measured by **this checkout's** `tools/strata_bench.py --url` against a server `bench_set.py --serve-from-checkout`
  starts from the run's own checkout: the 0.2.34 server for 0.2.34, this checkout's for 0.2.15 (stub-tested only).
- 0.2.15: report 0109's config and engine (`out/handoff-0109/configs/2xr9700.json`).

## Tasks
1. Clone vanilla v0.2.34 (`git clone https://github.com/Niko1221/Strata.git`, `git checkout v0.2.34`) to
   `out/handoff-0125/v0234-hip`. Run its setup for HIP (read `--help` first; the options may have changed) with
   `STRATA_SETTINGS_FILE=<clone>/settings.json`, both R9700s, context 262,144, the existing model files and data
   folder (`.ai/DATA.md`), `ROCM_PATH` as in `.ai/PROJECT.md`. Copy its config to `out/handoff-0125/2xr9700.json`; add
   `"drafting": "mtp"` if setup leaves it out. **Stop condition:** if 0.2.34's setup would download, change, add or
   delete a model, pack or drafter file, stop and report; the Human User decides.
2. One quick check per release, detached; watch `summary.md` until `finished`:

   ```sh
   H=out/handoff-0109; N=out/handoff-0125
   setsid nohup python3 mixed_split/tools/bench_set.py --out $N/set --serve-from-checkout \
     --bench "--runs 3 --long 64k,128k" \
     2x-0215=.:$H/configs/2xr9700.json 2x-0234=$N/v0234-hip:$N/2xr9700.json \
     > $N/set.out 2>&1 < /dev/null &
   ```

## Hardware Test Budget
30 minutes (two quick checks; the build and setup do not count).

## Completion Criteria
- `set/summary.md`, `finished` and two results folders, or the reason one is missing.

## Reporting
- One table: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat and agent decode (medians with ranges), per release, and
  0.2.34 against 0.2.15 in percent. One run each: say where the ranges overlap.
- What 0.2.34's setup chose differently (options, drafter, chunk sizes, KV residency), from the configs and the
  engines' start-up lines.
