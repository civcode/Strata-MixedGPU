# Handoff 0118

## Tier
2

## Objective
Find out why NVIDIA + one R9700 was slower than the R9700 alone at a simulated 16 GB (report 0116), and whether the
shared expert arena fixes it. One quick check per configuration, MTP, `--runs 3 --long 64k,128k`.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- **Handoff 0117 again, from the start.** Report 0117: the set was stopped during its first run, before any result;
  the run's after-run state lived only in the runner's memory, so its check could not be finished. `bench_set.py` now
  writes each run's state to `OUT/state-NAME.json` before the run, and on SIGINT or SIGTERM stops the benchmark
  cooperatively, **runs the after-run check itself**, and ends with exit 130 (checked, no symptom) without starting
  another run. If the runner is gone, finish a run's check with `python3 mixed_split/tools/after_run.py end --state
  OUT/state-NAME.json`. The shared arena is a memfd now; `/dev/shm` is not needed.
- Report 0116's engine info (the Human User, 2026-12-18): the R9700 alone at 16 GB had a 40,925 MiB expert arena in
  RAM and 16K prompt chunks; NVIDIA + R9700 had **no arena** (`arena_mib 0`) and 8K chunks. Setup gives every MixedGPU
  config `--mmap-experts` (`setup.py`, MIXED_SPLIT block: "else the host and the front stage each load the experts into
  RAM"), so the experts the AMD card does not hold come through the file cache, and the 1-AMD default `--prefill
  auto:8192` halves the chunks. At 16 GB most experts are streamed for every chunk, so both matter there.
- Vanilla's fix for several engines: `--shared-expert-arena` (`serve/replicas.py`, `docs/SPLIT_SERVE.md`): one RAM
  copy of the experts that each engine pins with its own runtime. For replicas vanilla's server makes it a memory
  object (`os.memfd_create`) that the engines open as `/proc/<pid>/fd/<n>`, so `/dev/shm`'s size does not limit it.
  `bench_set.py` does the same (Chat AI, stub-tested): `--shared-expert-arena=memfd` in a run's copy becomes such an
  object, made before the run and closed after it (a private arena of the next run needs the RAM). The front stage
  inherits the host's options, so both stages use the same object. The arena needs about 41 GiB of RAM.
- `bench_set.py` (Chat AI, stub-tested): `--drop NAME:FLAG` leaves a host option without a value out of a run's copy;
  `--set NAME:FLAG=VALUE` sets one. 16 GB is simulated as in 0116: `--vram-reserve-mib 17000` on the host.
- Configs and engines: report 0109's. Tools run from this checkout (as in 0116).

## Tasks
1. Dry run, then start the set detached and watch `summary.md` until `finished` exists:

   ```sh
   H=out/handoff-0109; R=--vram-reserve-mib=17000; A=--shared-expert-arena=memfd
   ONE=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json; TWO=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json
   mkdir -p out/handoff-0118
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0118 --bench "--runs 3 --long 64k,128k" \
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
     > out/handoff-0118/set.out 2>&1 < /dev/null &
   ```

   Check in the dry-run copies: `--mmap-experts` gone and `--shared-expert-arena` set only in the `arena` runs; the
   host's `--vram-reserve-mib 17000` only in the `16GB` runs; the front stage's own `--front-arg` pairs unchanged.
2. For each run, quote the engines' start-up lines about the arena (size, pinned or not, shared file) and copy
   `arena_mib`, `expert_slots`, `prefill_cap` and `kv_resident` from its `results.json` (`machine.engine_info`).
3. If an arena run fails to open or fill the arena, keep its log and say why; go on with the other runs.

## Constraints
- Ordinary fixes to `mixed_split/tools/bench_set.py` only. Outputs in `out/handoff-0118/`. One GPU job at a time.
- One run per configuration, as the Human User agreed (2026-12-18); not alternating repeats.

## Hardware Test Budget
120 minutes (nine quick checks of about 10 minutes, including loading; each arena run also fills its arena).

## Completion Criteria
- `out/handoff-0118/summary.md` and `finished`, nine results folders, or the reason a run has none.

## Reporting
- One table: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat and agent decode (medians with ranges), and the four
  engine-info values, per run.
- At 16 GB: `1+1-16GB-mmap` against `1+1-16GB-arena` (the arena alone), against `1+1-16GB-arena-auto` (plus the
  chunks), against `r9700-16GB`; and the vanilla control: `2xr9700-16GB-serial` and `2xr9700-16GB` against
  `r9700-16GB`.
- At 32 GB: `1+1-arena` against `r9700` and against report 0110's 1+1 row; `1+2-arena` against report 0110's 1+2 and
  2x R9700 rows.
