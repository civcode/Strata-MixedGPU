# Handoff 0119

## Tier
2

## Objective
Check the new MixedGPU defaults (the server's shared expert arena, 16K prompt chunks for one AMD card) and find the
best front-stage size for one NVIDIA + one AMD card, at a simulated 16 GB and at 32 GB. This decides whether 1+1
reaches the Human User's threshold: **at least 20% faster than the AMD card alone** in prompt or decode, ranges apart
(`.ai/PROJECT.md`, "The second route").

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0118: with a shared arena (then given by `bench_set.py`) and 16K chunks, 1+1 at 16 GB read prompts 12.5-15%
  faster than the R9700 alone (16K: -5%); at 32 GB with 8K chunks +10-18%. The front stage was 15 layers throughout.
- New in this commit (Chat AI; unit-tested, not run on the GPU):
  - `serve/server.py`, marked hook `mixed_split_arena`: for a MixedGPU config without a RAM mode of its own the
    server makes one memfd and adds `--shared-expert-arena /proc/<pid>/fd/<n>` (vanilla's replica method); it logs
    `MixedGPU: one shared expert arena for the host and the front stage`. Without memfd or RAM it adds
    `--mmap-experts`. No `--shared-expert-arena` is set by `bench_set.py` here: the server does it.
  - Setup no longer writes `--mmap-experts` for MixedGPU and gives one AMD card `--prefill auto:16384`. Report 0109's
    configs were written before: the runs below drop `--mmap-experts` and set the chunk cap as setup now would.
- The machine was rebooted before this handoff (the Human User, 2026-12-18), after driver pauses of 27 and 120 s on
  the R9700-alone runs of reports 0116 and 0118.

## Tasks
1. Dry run; check in the copies: no `--mmap-experts` in the MixedGPU runs, `--front-layers` and `--prefill` as named,
   `--vram-reserve-mib 17000` only in the `16GB` runs, the front stage's own `--front-arg` pairs unchanged.
2. Start the set detached and watch `summary.md` until `finished` exists:

   ```sh
   H=out/handoff-0109; R=--vram-reserve-mib=17000; M=--mmap-experts
   ONE=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json; TWO=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json
   AMD1=$H/hip:$H/configs/r9700-gpu0.json; AMD2=$H/hip:$H/configs/2xr9700.json
   x() { for n in "$@"; do printf -- '--drop %s:%s ' "$n" "$M"; done; }
   mkdir -p out/handoff-0119
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0119 --bench "--runs 3 --long 64k,128k" \
     --set "r9700-16GB:$R" \
     $(x 16GB-fl12 16GB-fl15 16GB-fl18 16GB-fl20 fl12 fl15 fl18 fl20 fl15-8k 1+2) \
     --set "16GB-fl12:$R" --set "16GB-fl12:--front-layers=12" --set "16GB-fl12:--prefill=auto:16384" \
     --set "16GB-fl15:$R" --set "16GB-fl15:--front-layers=15" --set "16GB-fl15:--prefill=auto:16384" \
     --set "16GB-fl18:$R" --set "16GB-fl18:--front-layers=18" --set "16GB-fl18:--prefill=auto:16384" \
     --set "16GB-fl20:$R" --set "16GB-fl20:--front-layers=20" --set "16GB-fl20:--prefill=auto:16384" \
     --set "fl12:--front-layers=12" --set "fl12:--prefill=auto:16384" \
     --set "fl15:--front-layers=15" --set "fl15:--prefill=auto:16384" \
     --set "fl18:--front-layers=18" --set "fl18:--prefill=auto:16384" \
     --set "fl20:--front-layers=20" --set "fl20:--prefill=auto:16384" \
     --set "fl15-8k:--front-layers=15" --set "fl15-8k:--prefill=auto:8192" \
     r9700-16GB=$AMD1 16GB-fl12=$ONE 16GB-fl15=$ONE 16GB-fl18=$ONE 16GB-fl20=$ONE \
     r9700=$AMD1 fl12=$ONE fl15=$ONE fl18=$ONE fl20=$ONE fl15-8k=$ONE \
     2xr9700=$AMD2 1+2=$TWO \
     > out/handoff-0119/set.out 2>&1 < /dev/null &
   ```

3. For each MixedGPU run, quote the server's arena line and the engines' arena lines, and copy `arena_mib`,
   `expert_slots`, `prefill_cap` and `kv_resident` from its `results.json`. A run where the server fell back to
   `--mmap-experts` is not a valid arena run: say so.
4. A front stage that does not fit (`--front-layers 20` on 16 GB) is a result: keep the log, name the reason.

## Constraints
- Ordinary fixes to `mixed_split/tools/bench_set.py` and the marked hook in `serve/server.py` only. Outputs in
  `out/handoff-0119/`. One GPU job at a time. One run per configuration, as the Human User agreed (2026-12-18).

## Hardware Test Budget
150 minutes (13 quick checks of about 9 minutes, including loading and filling the arena).

## Completion Criteria
- `out/handoff-0119/summary.md` and `finished`, 13 results folders, or the reason a run has none.

## Reporting
- One table: 4K / 16K / 32K / 64K / 128K prompt tok/s, chat and agent decode (medians with ranges), engine-info
  values, per run.
- For 16 GB and 32 GB: the best front-layer count, and each 1+1 run against its R9700-alone run in percent; mark
  every value at or above +20% with ranges apart.
- `fl15` against `fl15-8k` (the chunk cap at 32 GB); `1+2` against `2xr9700` and against report 0118's `1+2-arena`.
- Driver pauses, engine restarts, CPU-hog warnings per run.
