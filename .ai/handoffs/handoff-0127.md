# Handoff 0127

## Tier
2

## Objective
Build and measure the arena fix (the Human User, 2026-12-18: "lets do this now"): with the shared expert arena, each
process now registers only its own layers' part of it with the GPU driver, the CUDA front stage layers 0-14, the HIP
host 15-47, instead of both registering all of it. Does it remove the extra GPU pauses of report 0122 without costing
speed, at 32 GB and at a simulated 16 GB?

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- The change (Chat AI, commit `994842ce1`; **not built or run**): `ArenaExpertSource::set_own_layers` and its use in
  `open()` (`src/core/expert_source.cpp`, `include/strata/core/expert_source.hpp`) and the call before
  `arena_src.open` in `src/program/generate.cpp`, all inside `STRATA_MIXED_SPLIT` (`.ai/DIVERGENCE.md`). It reuses
  vanilla's pin-by-need registration (`PinnedArena::ByNeed`), one range per own layer. The arena line in the engine
  log should then read `pin by need: N ranges registered` (15 on the front stage, 33 on a 1+1 host), not
  `cudaHostRegister PORTABLE ok`. The ranges outside its own layers are locked resident as vanilla's ByNeed path does
  with its holes; a lock that falls short is noted, not an error.
- Report 0122: the front stage capped to 1 GiB cut the counted pauses from 131 / 90 / 73 s to 8 / 6 / 27 s at the same
  speed (32 GB). The cap is no longer needed with this change.
- Report 0119's 16 GB simulation: `--vram-reserve-mib 17000` on the host only.

## Tasks
1. Clone this commit to `out/handoff-0127/mixed` and build the HIP host and the CUDA front stage the way report 0109
   built `out/handoff-0109/mixed` (setup in the clone, `STRATA_SETTINGS_FILE=<clone>/settings.json`). Fix ordinary
   build errors in the three changed places.
2. Copy report 0109's `4070-ti-super+1xr9700-gpu0.json` to `out/handoff-0127/new-1+1.json` and change only `exe` and
   `--front-exe` to the new build. The old engines keep report 0109's config.
3. Six quick checks with the pause probe, alternating:

   ```sh
   H=out/handoff-0109; N=out/handoff-0127; OLD=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json
   NEW=$N/mixed:$N/new-1+1.json; R=--vram-reserve-mib=17000
   d() { for n in "$@"; do printf -- '--drop %s:--mmap-experts --set %s:--prefill=auto:16384 ' "$n" "$n"; done; }
   setsid nohup python3 mixed_split/tools/bench_set.py --out $N/set --bench "--runs 3 --long 64k,128k" --probe \
     $(d old-1 new-1 old-2 new-2 old-16GB new-16GB) --set "old-16GB:$R" --set "new-16GB:$R" \
     old-1=$OLD new-1=$NEW old-2=$OLD new-2=$NEW old-16GB=$OLD new-16GB=$NEW \
     > $N/set.out 2>&1 < /dev/null &
   ```

4. `pause_probe.py report` over the six probe files.

## Hardware Test Budget
70 minutes.

## Completion Criteria
- The build; `set/summary.md`, `finished`, six results folders and the pause report, or the reason one is missing.

## Reporting
- Per run, in report 0122's form: counted KFD ms, largest jump, longest pause the engine logged, pause intervals, and
  the 4K-128K prompt and chat / agent decode medians.
- new against old at 32 GB (two pairs) and at 16 GB (one pair): pauses, and speed in percent.
- Each engine's arena line from the new build (front stage and host): ranges registered, MiB, and any lock note.
