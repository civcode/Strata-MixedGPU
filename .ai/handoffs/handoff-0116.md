# Handoff 0116

## Tier
2

## Objective
Two benchmark sets, all with the MTP drafter (the Human User, 2026-12-18):

1. **The 16 GB simulation, quick check with long prompts:** `4070-ti-super+1xr9700-gpu0-16GB`, and as its baseline
   `r9700-gpu0-16GB` (AMD card 0 alone, limited the same way): `--runs 5 --long 64k,128k`.
2. **The standard benchmark (`strata bench run`, `docs/BENCHMARK_PROTOCOL.md`) for the whole group:**
   `4070-ti-super`, `r9700-gpu0`, `2xr9700`, `4070-ti-super+1xr9700-gpu0`, `4070-ti-super+2xr9700-gpu0`,
   `4070-ti-super+1xr9700-gpu0-16GB`, and the baseline `r9700-gpu0-16GB`.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Configs and engines: report 0109's (`out/handoff-0109/configs/`; the engines' paths are absolute). Nothing in
  `out/handoff-0109/` is changed: `bench_set.py` now runs the tools from this checkout and only takes the engines
  from the configs (report 0115 did the same by hand).
- **16 GB:** the AMD card keeps its 32 GB but the host engine leaves 17,000 MiB of it unused (`--vram-reserve-mib
  17000` in the host's own options, not the front stage's): about 15.6 GiB for the engine, as on a 16 GB card with
  setup's 700 MiB reserve. The rest of the config stays as setup wrote it for the 32 GB card (a real 16 GB card's
  setup may choose other options; say so in the report).
- New (Chat AI; stub-tested, not run on the GPU):
  - `bench_set.py --tool standard` starts the server from the config copy, runs `strata bench run --url ... --config
    <copy>` against it, and stops the server cooperatively; `--set NAME:FLAG=VALUE` sets a host option in one run's
    copy. It may be started detached and writes `summary.md` after every run and `finished` at the end.
  - `strata bench run --config` (marked hook): the report takes the cards, options and model files from the config.
    For HIP and mixed configs it names the cards the config uses, not the NVIDIA card first (the vanilla bench tests
    pass: 127).
- The standard suite runs thinking on, temperature 1.0, outputs up to 2,048 tokens, and hashes the model files first
  (1-5 minutes per run, not timed).

## Tasks
1. Dry runs of both sets (`--dry-run`); check the 16 GB copies: `--vram-reserve-mib 17000` among the host's options,
   the front stage's own `--front-arg --vram-reserve-mib --front-arg 300` unchanged.
2. Start each set **detached** (a set may outlast your command timeout), one after the other, and watch its
   `summary.md` until `finished` exists:

   ```sh
   H=out/handoff-0109; S=--set
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0116/quick --bench "--runs 5 --long 64k,128k" \
     $S "r9700-gpu0-16GB:--vram-reserve-mib=17000" $S "4070-ti-super+1xr9700-gpu0-16GB:--vram-reserve-mib=17000" \
     r9700-gpu0-16GB=$H/hip:$H/configs/r9700-gpu0.json \
     4070-ti-super+1xr9700-gpu0-16GB=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json \
     > out/handoff-0116/quick.out 2>&1 < /dev/null &

   # after quick/finished:
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0116/standard --tool standard \
     $S "r9700-gpu0-16GB:--vram-reserve-mib=17000" $S "4070-ti-super+1xr9700-gpu0-16GB:--vram-reserve-mib=17000" \
     2xr9700=$H/hip:$H/configs/2xr9700.json \
     4070-ti-super+2xr9700-gpu0=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json \
     r9700-gpu0=$H/hip:$H/configs/r9700-gpu0.json \
     4070-ti-super+1xr9700-gpu0=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json \
     r9700-gpu0-16GB=$H/hip:$H/configs/r9700-gpu0.json \
     4070-ti-super+1xr9700-gpu0-16GB=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json \
     4070-ti-super=$H/cuda:$H/configs/4070-ti-super.json \
     > out/handoff-0116/standard.out 2>&1 < /dev/null &
   ```

   Create `out/handoff-0116/` first. To stop a set, send SIGINT to its `bench_set.py` only and wait for `finished`.
3. A `bench_set.py` exit 1 (a symptom) is a safety stop. A run that fails (exit 2, a `strata bench run` error) is a
   result: note it; if the cause is an ordinary defect in `bench_set.py` or the marked hooks, fix it and run the
   remaining configurations again.
4. Check one standard report per kind (HIP-only, mixed, CUDA): its card list must be the config's cards.

## Constraints
- Ordinary fixes to `mixed_split/tools/bench_set.py` and the marked `MIXED_SPLIT` hooks in `strata_cli/` only.
  Outputs in `out/handoff-0116/`. One GPU job at a time.
- One run per configuration and set, as the Human User asked (the standard protocol fixes its own repeats);
  `.ai/PROJECT.md`'s three alternating starts per variant do not apply to this handoff.

## Hardware Test Budget
150 minutes (two quick checks of 8-15 minutes; seven standard runs of 10-15 minutes including loading and hashing).

## Completion Criteria
- `out/handoff-0116/{quick,standard}/summary.md` and `finished`, nine results folders, or the reason one has none.

## Reporting
- Quick set: one table like report 0110's (4K-128K prompt, chat and agent decode, medians with ranges), with
  report 0110's `r9700-gpu0` and `4070-ti-super+1xr9700-gpu0` rows beside it for the 32 GB case.
- Standard set: one table of the protocol's headline figures per configuration, and its sanity results.
- The 16 GB pair: how much the NVIDIA card adds when the AMD card has 16 GB, against the 32 GB case.
