# Handoff 0122

## Tier
2

## Objective
Test the first candidate fix for the AMD driver's GPU pauses (report 0120): background memory compaction off,
`vm.compaction_proactiveness=0`. **The Human User sets it before the handoff starts**; the agent changes no system
setting. Same measurement as report 0120, so the totals can be compared directly.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0120: page migration (`pgmigrate_success`) moved in 88% of the sampled intervals with a KFD eviction increase
  and in 2% of the others; compaction scans 56% / 1%; THP counters never moved, and THP off per process did not help.
  Counted pause totals over all processes: 1+2 with the shared arena 17 s and 163 s, with `--mmap-experts` 1.2 s and
  4.7 s, 2x R9700 28 s and 36 s. Compaction proactiveness was 20 (the kernel's default).
- Report 0121: 1+1 with the shared arena paused 8.1 s and 13.8 s during requests of the agent session.
- The lead: the kernel moves pages of the arena the AMD driver maps (registered, not locked), mostly during
  compaction, and the driver stops the process's GPU queues until it has the new addresses. With proactiveness 0 the
  kernel compacts only when an allocation needs it, not in the background. If most pauses come from background
  compaction, they largely go; if they come from compaction on demand (memory pressure) or from swap, they stay.
- `pause_probe.py` writes the machine's settings in its first line, compaction proactiveness included.

## Tasks
1. Before anything else: `cat /proc/sys/vm/compaction_proactiveness` must print `0`. If it prints anything else, stop
   and report it; do not set it (root, the Human User's decision).
2. Dry run; check the copies (no `--mmap-experts` in any mixed run; the 1+1 runs with `--prefill auto:16384`).
3. Start the set detached, watch `summary.md` until `finished` exists. Each arm twice, alternating:

   ```sh
   H=out/handoff-0109
   TWO=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json; AMD2=$H/hip:$H/configs/2xr9700.json
   ONE=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json
   mkdir -p out/handoff-0122
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0122 --bench "--runs 3 --long 64k,128k" --probe \
     --drop "arena-1:--mmap-experts" --drop "arena-2:--mmap-experts" \
     --drop "one-1:--mmap-experts" --drop "one-2:--mmap-experts" \
     --set "one-1:--prefill=auto:16384" --set "one-2:--prefill=auto:16384" \
     arena-1=$TWO hip-1=$AMD2 one-1=$ONE \
     arena-2=$TWO hip-2=$AMD2 one-2=$ONE \
     > out/handoff-0122/set.out 2>&1 < /dev/null &
   ```

4. `python3 mixed_split/tools/pause_probe.py report out/handoff-0122/probe-*.jsonl > out/handoff-0122/pauses.md`.
5. Check the probe files' first lines: compaction proactiveness 0 in all six.

## Constraints
- No system settings changed by the agent (no sysctl, no root). Ordinary fixes to `pause_probe.py` and `bench_set.py`
  only. Outputs in `out/handoff-0122/`. One GPU job at a time.

## Hardware Test Budget
70 minutes (six quick checks of about 9 minutes, including loading).

## Completion Criteria
- `summary.md`, `finished`, six results folders, six probe files and `pauses.md`, or the reason one is missing.

## Reporting
- Per run, in report 0120's table form (deduplicated pause intervals): counted KFD ms over all processes, the largest
  jump, the longest pause the engine logged, pause / sampled intervals, prompt and decode medians.
- Side by side with report 0120's arena and hip rows: did the pauses go down, and by how much? Prompt and decode
  medians against 0120's (does compaction off cost speed?).
- Which counters still move in the remaining pause intervals (migration, compaction stalls, swap, reclaim). If
  migration still moves in most of them, say whether `compact_stall` (compaction on demand) or swap moves with it.
- The machine's settings from the probe's first line.
