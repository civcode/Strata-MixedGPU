# Handoff 0120

## Tier
2

## Objective
Find why the AMD driver pauses the GPU for seconds in MixedGPU runs (the Human User, 2026-12-18: "i want to find the
reason and fix it"). Line each pause up with what the kernel did with memory in the same second, compare the shared
arena against the file cache and HIP-only, and test one fix that needs no root: transparent huge pages off for the
server and engines.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0119: driver pauses during requests of 5.8, 11.7 and 17.0 s in 1+2 and 5-8 s in 1+1 at 32 GB, all with the
  server's shared arena; 2x R9700 (HIP-only) 0.5 s. Earlier, without MixedGPU: 120 s (report 0116) and 27 s (0118) on
  the R9700 alone at a simulated 16 GB. Kernel CPU-hog warnings from `amdgpu_amdkfd_restore_userptr_worker`,
  `svm_range_restore_work` and `svm_range_deferred_list_work` came with them.
- The mechanism (vanilla's `include/strata/core/gpu_pause_time.hpp`): the amdgpu driver (KFD) stops every GPU queue of
  a process while the kernel moves, reclaims or swaps host pages the GPU maps (the experts' arena is such memory), and
  counts it in `/sys/class/kfd/kfd/proc/<pid>/stats_<gpu>/evicted_ms`. Vanilla saw it with background compaction.
  Candidates: memory compaction, transparent huge pages (khugepaged collapsing the arena), swap, and the arena mapped
  by two drivers at once (in 1+2 one engine pins it in 48 slices).
- New (Chat AI; stub-tested):
  - `mixed_split/tools/pause_probe.py`: samples `/proc/vmstat` (compaction, migration, THP, swap, reclaim counters) and
    every KFD process's `evicted_ms` once a second, and the machine's settings (THP, compaction, swappiness, memlock);
    `report` lists each second with a pause and the counters that moved in it, and how often each counter moved in
    seconds without a pause.
  - `bench_set.py --probe` runs it beside each run (`OUT/probe-NAME.jsonl`); `--no-thp NAMES` starts those runs'
    server and engines with transparent huge pages off (`prctl PR_SET_THP_DISABLE`, inherited); `--add NAME:FLAG`
    adds a host option without a value (here `--mmap-experts`, so the server makes no arena).

## Tasks
1. Dry run; check the copies (`--mmap-experts` only in the `mmap` runs).
2. Start the set detached, watch `summary.md` until `finished` exists. Each arm twice, alternating:

   ```sh
   H=out/handoff-0109; TWO=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json; AMD2=$H/hip:$H/configs/2xr9700.json
   x() { for n in "$@"; do printf -- '--drop %s:--mmap-experts ' "$n"; done; }
   mkdir -p out/handoff-0120
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0120 --bench "--runs 3 --long 64k,128k" --probe \
     $(x arena-1 nothp-1 arena-2 nothp-2) --add "mmap-1:--mmap-experts" --add "mmap-2:--mmap-experts" \
     --no-thp nothp-1,nothp-2 \
     arena-1=$TWO mmap-1=$TWO hip-1=$AMD2 nothp-1=$TWO \
     arena-2=$TWO mmap-2=$TWO hip-2=$AMD2 nothp-2=$TWO \
     > out/handoff-0120/set.out 2>&1 < /dev/null &
   ```

3. `python3 mixed_split/tools/pause_probe.py report out/handoff-0120/probe-*.jsonl > out/handoff-0120/pauses.md`.
4. Confirm in each `nothp` run that THP was off for the engines (`grep THP_enabled /proc/<engine pid>/status` while it
   runs: 0) and in each arena run that the server's arena line appears.

## Constraints
- Ordinary fixes to `pause_probe.py` and `bench_set.py` only. No system settings changed (no sysctl, no root): the
  Human User decides on those after this report. Outputs in `out/handoff-0120/`. One GPU job at a time.

## Hardware Test Budget
100 minutes (eight quick checks of about 9 minutes, including loading).

## Completion Criteria
- `summary.md`, `finished`, eight results folders, eight probe files and `pauses.md`, or the reason one is missing.

## Reporting
- Per run: paused ms in all, the longest pause, the number of seconds with a pause, and prompt / decode medians.
- For the pauses: which counters moved in the same seconds (compaction, migration, THP collapse, swap, reclaim), and
  how often those counters moved in seconds without a pause. A counter that moves in nearly every pause second and
  rarely otherwise is the lead.
- arena against mmap against hip against nothp: do the pauses follow the shared arena, THP, or neither?
- The machine's settings from the probe's first line.
