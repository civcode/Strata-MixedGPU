# Handoff 0110

## Tier
2

## Objective
The five benchmarks of handoff 0109, with the configs and builds it made, run through the new runner that builds in
the project's rules. All with the MTP drafter, `--runs 5 --long 64k,128k`.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0109 made the five configs and builds (`out/handoff-0109/{cuda,hip,mixed}/`, `out/handoff-0109/configs/`)
  and stopped on two errors: the config's `env` lacked the SDMA key, and the after-run check's own `journalctl`
  command failed. Neither was a hardware symptom. Both are now handled by tools, not by hand:
  - `mixed_split/tools/bench_set.py` copies each config with `"HSA_ENABLE_SDMA": "0"` and `"drafting": "mtp"`, runs
    `tools/strata_bench.py` from the checkout that owns the config, and runs the after-run check before and after
    each run;
  - `mixed_split/tools/after_run.py` is the one after-run check. Exit 1 is a symptom (stop the GPU runs); exit 2 is a
    check that could not run (a tool error: fix it and check again, not a safety stop). `.ai/PROJECT.md` says so.
  - `tools/strata_bench.py` now stops its server cooperatively (SIGINT, then SIGTERM, never SIGKILL); `bench_set.py`
    refuses a checkout whose `strata_bench.py` does not.
- No engine source changed since 0109: the builds stay valid.

## Tasks
1. Fast-forward the three clones in `out/handoff-0109/` to this commit (`git -C <clone> pull --ff-only` from this
   repository), without rebuilding unless setup or the build says the engine is stale.
2. Dry run, then the set, in this order:

   ```sh
   H=out/handoff-0109
   python3 mixed_split/tools/bench_set.py --out out/handoff-0110 --bench "--runs 5 --long 64k,128k" \
     2xr9700=$H/hip:$H/configs/2xr9700.json \
     4070-ti-super+2xr9700-gpu0=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json \
     r9700-gpu0=$H/hip:$H/configs/r9700-gpu0.json \
     4070-ti-super+1xr9700-gpu0=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json \
     4070-ti-super=$H/cuda:$H/configs/4070-ti-super.json
   ```

   Add `--dry-run` first and check the five copies in `out/handoff-0110/configs/`.
3. If the set stops with exit 2, fix the cause of the check error and continue with the remaining runs (run the set
   again with only those). If it stops with exit 1, that is a safety stop: report it.

## Constraints
- Ordinary fixes to `mixed_split/tools/bench_set.py` and `after_run.py` only; say what changed. Outputs in
  `out/handoff-0110/`. One GPU job at a time.

## Hardware Test Budget
150 minutes. The 4070 Ti SUPER alone runs last; if its 128K prompts would pass the budget, stop it cooperatively
after 64K and say so.

## Completion Criteria
- `out/handoff-0110/summary.md` and the five results folders, or the reason one has none.

## Reporting
- One table, a row per configuration: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat decode, agent decode (medians
  with min-max), the "Drafter:" line, failed requests.
- The two MixedGPU rows against `2xr9700` and `r9700-gpu0`: faster or slower; overlapping ranges are "no measurable
  difference".
- Whether the MixedGPU engine without MMQ ran correctly (no failed requests, no `non-finite logits`).
