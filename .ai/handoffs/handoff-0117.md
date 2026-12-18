# Handoff 0117

## Tier
2

## Objective
Find out why NVIDIA + one R9700 was slower than the R9700 alone at a simulated 16 GB (report 0116), and whether the
shared expert arena fixes it. One quick check per configuration, MTP, `--runs 3 --long 64k,128k`.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0116's engine info (the Human User, 2026-12-18): the R9700 alone at 16 GB had a 40,925 MiB expert arena in
  RAM and 16K prompt chunks; NVIDIA + R9700 had **no arena** (`arena_mib 0`) and 8K chunks. Setup gives every MixedGPU
  config `--mmap-experts` (`setup.py`, MIXED_SPLIT block: "else the host and the front stage each load the experts into
  RAM"), so the experts the AMD card does not hold come through the file cache, and the 1-AMD default `--prefill
  auto:8192` halves the chunks. At 16 GB most experts are streamed for every chunk, so both matter there.
- Vanilla's fix for two engines: `--shared-expert-arena FILE` (`docs/SPLIT_SERVE.md`): one RAM copy that each engine
  pins with its own runtime; the file belongs in `/dev/shm`. The front stage inherits the host's options, so both
  stages use the same file. The arena needs about 41 GiB.
- `bench_set.py` (Chat AI, stub-tested): `--drop NAME:FLAG` leaves a host option without a value out of a run's copy;
  `--set NAME:FLAG=VALUE` sets one. 16 GB is simulated as in 0116: `--vram-reserve-mib 17000` on the host.
- Configs and engines: report 0109's. Tools run from this checkout (as in 0116).

## Tasks
1. `df -h /dev/shm` must show at least 45G (the Human User enlarges it beforehand). If it is smaller, run only the
   runs without the arena and report that.
2. Dry run, then start the set detached and watch `summary.md` until `finished` exists:

   ```sh
   H=out/handoff-0109; R=--vram-reserve-mib=17000; A=--shared-expert-arena=/dev/shm/strata-arena-iq3_xxs
   ONE=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json; TWO=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json
   mkdir -p out/handoff-0117
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0117 --bench "--runs 3 --long 64k,128k" \
     --set "r9700-16GB:$R" \
     --set "1+1-16GB-mmap:$R" \
     --set "1+1-16GB-arena:$R" --drop "1+1-16GB-arena:--mmap-experts" --set "1+1-16GB-arena:$A" \
     --set "1+1-16GB-arena-auto:$R" --drop "1+1-16GB-arena-auto:--mmap-experts" --set "1+1-16GB-arena-auto:$A" \
       --set "1+1-16GB-arena-auto:--prefill=auto" \
     --set "2xr9700-16GB-serial:$R" --set "2xr9700-16GB-serial:--pipeline-windows=0" \
     --set "2xr9700-16GB:$R" \
     --drop "1+1-arena:--mmap-experts" --set "1+1-arena:$A" \
     --drop "1+2-arena:--mmap-experts" --set "1+2-arena:$A" \
     r9700-16GB=$H/hip:$H/configs/r9700-gpu0.json \
     1+1-16GB-mmap=$ONE 1+1-16GB-arena=$ONE 1+1-16GB-arena-auto=$ONE \
     2xr9700-16GB-serial=$H/hip:$H/configs/2xr9700.json 2xr9700-16GB=$H/hip:$H/configs/2xr9700.json \
     r9700=$H/hip:$H/configs/r9700-gpu0.json 1+1-arena=$ONE 1+2-arena=$TWO \
     > out/handoff-0117/set.out 2>&1 < /dev/null &
   ```

   Check in the dry-run copies: `--mmap-experts` gone and `--shared-expert-arena` set only in the `arena` runs; the
   host's `--vram-reserve-mib 17000` only in the `16GB` runs; the front stage's own `--front-arg` pairs unchanged.
3. For each run, quote the engines' start-up lines about the arena (size, pinned or not, shared file) and copy
   `arena_mib`, `expert_slots`, `prefill_cap` and `kv_resident` from its `results.json` (`machine.engine_info`).
4. After the set, delete `/dev/shm/strata-arena-iq3_xxs` (it holds about 41 GiB of RAM) and say so.

## Constraints
- Ordinary fixes to `mixed_split/tools/bench_set.py` only. Outputs in `out/handoff-0117/`. One GPU job at a time.
- One run per configuration, as the Human User agreed (2026-12-18); not alternating repeats.

## Hardware Test Budget
120 minutes (nine quick checks of about 10 minutes, including loading; the first arena run also fills the file).

## Completion Criteria
- `out/handoff-0117/summary.md` and `finished`, nine results folders, or the reason a run has none.

## Reporting
- One table: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat and agent decode (medians with ranges), and the four
  engine-info values, per run.
- At 16 GB: `1+1-16GB-mmap` against `1+1-16GB-arena` (the arena alone), against `1+1-16GB-arena-auto` (plus the
  chunks), against `r9700-16GB`; and the vanilla control: `2xr9700-16GB-serial` and `2xr9700-16GB` against
  `r9700-16GB`.
- At 32 GB: `1+1-arena` against `r9700` and against report 0110's 1+1 row; `1+2-arena` against report 0110's 1+2 and
  2x R9700 rows.
