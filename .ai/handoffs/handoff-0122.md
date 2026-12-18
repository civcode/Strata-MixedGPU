# Handoff 0122

## Tier
2

## Objective
A targeted test of why the shared arena pauses the AMD GPU far more often than HIP-only does (report 0120). The
Human User does not want system-wide settings changed (2026-12-18): **no sysctl, no root; change no system setting.**

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0120: page migration moved in 88% of the pause intervals and in 2% of the others; `pgmigrate_fail` moved in
  86% of them. Counted pause totals: 1+2 with the shared arena 17 s and 163 s, with `--mmap-experts` 1.2 s and 4.7 s,
  2x R9700 28 s and 36 s. Report 0121: 1+1 with the arena paused 8.1 s and 13.8 s during requests.
- **The hypothesis (Chat AI, from reading the kernel's migration path; unconfirmed):** in a mixed run the arena is a
  shared memory object mapped by two drivers. The NVIDIA driver pins its pages (`cudaHostRegister`); the AMD driver
  only watches them (a userptr with a change notifier, no pin). Compaction picks shared-memory pages even when they
  are pinned (it skips pinned pages only for private memory), unmaps them to move them, which fires the AMD driver's
  notifier and stops the AMD GPU's queues, then finds the pin and gives up (`pgmigrate_fail`). The pages stay where
  they are, so the next compaction pass tries them again. HIP-only pauses too, but only when a page really moves
  (`pgmigrate_success`), which is rarer.
- **The test:** the CUDA front stage pins at most 1 GiB of the arena (`STRATA_ARENA_PIN_GIB=1`, the engine's existing
  cap, slices from the start) and locks nothing (`STRATA_ARENA_LOCK=0`). `bench_set.py --front-env` (new, Chat AI;
  unit-tested only) sets these for the front stage alone, through a wrapper script given as `--front-exe`; the AMD host
  keeps its environment and registration unchanged. If the hypothesis holds, the pauses and `pgmigrate_fail` drop
  sharply in these runs. Their speed is **not** comparable: the front stage then copies most experts from memory that is
  not pinned, which is slower. This run answers the cause, not the fix.

## Tasks
1. No GPU: from report 0120's probe files (`out/handoff-0120/probe-*.jsonl`), per arm (arena, mmap, hip, nothp): the
   pause intervals in which `pgmigrate_fail` moved, those in which only `pgmigrate_success` moved, and in how many
   `compact_daemon_migrate_scanned` (background compaction) or `compact_stall` (compaction on demand) moved. A small
   script in `out/handoff-0122/` is fine.
2. Dry run; check the copies: no `--mmap-experts`, `--prefill auto:16384`, and in the `nopin` runs `--front-exe`
   pointing to `run-state/NAME/front-exe.sh`, which exports both variables and execs the 0109 front engine.
3. Start the set detached, watch `summary.md` until `finished` exists. Three of each, alternating:

   ```sh
   H=out/handoff-0109; ONE=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json
   R="pin-1 nopin-1 pin-2 nopin-2 pin-3 nopin-3"
   f() { for n in $R; do printf -- '--drop %s:--mmap-experts --set %s:--prefill=auto:16384 ' "$n" "$n"; done; }
   g() { for n in nopin-1 nopin-2 nopin-3; do
           printf -- '--front-env %s:STRATA_ARENA_PIN_GIB=1 --front-env %s:STRATA_ARENA_LOCK=0 ' "$n" "$n"; done; }
   mkdir -p out/handoff-0122
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0122 --bench "--runs 3 --long 64k,128k" --probe \
     $(f) $(g) pin-1=$ONE nopin-1=$ONE pin-2=$ONE nopin-2=$ONE pin-3=$ONE nopin-3=$ONE \
     > out/handoff-0122/set.out 2>&1 < /dev/null &
   ```

4. `python3 mixed_split/tools/pause_probe.py report out/handoff-0122/probe-*.jsonl > out/handoff-0122/pauses.md`.
5. In each `nopin` run, confirm from the front stage's log line about the arena that the registration was limited to
   1 GiB; in each `pin` run that the whole arena was registered. Confirm the server's shared-arena line in all six.

## Constraints
- No system settings changed (no sysctl, no root, no limits). Ordinary fixes to `bench_set.py` and `pause_probe.py`
  only. Outputs in `out/handoff-0122/`. One GPU job at a time.

## Hardware Test Budget
60 minutes (six quick checks of about 9 minutes, including loading).

## Completion Criteria
- Task 1's table; `summary.md`, `finished`, six results folders, six probe files and `pauses.md`, or the reason one is
  missing.

## Reporting
- Task 1's table, per arm of report 0120.
- Per run, in report 0120's table form (deduplicated pause intervals): counted KFD ms over all processes, the largest
  jump, the longest pause the engine logged, pause / sampled intervals, and how many pause intervals had
  `pgmigrate_fail` and how many had only `pgmigrate_success`. Prompt and decode medians for the record (not a speed
  comparison).
- `pin` against `nopin`: did the pauses and `pgmigrate_fail` follow the NVIDIA pin? Say plainly if the result does not
  separate them (for example if `pin` runs happen to pause little).
