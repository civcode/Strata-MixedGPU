# Handoff 0124

## Tier
2

## Objective
Find why the Human User's daily config writes about 30% faster in agent work than the benchmark configs: thinking
113 tok/s and tool calls 167 tok/s in the Human User's own 15-minute session (2026-11-25, his config
`strata-iq3_xxs-mixed-maxperf`, 1+2), against 89.6 and 120.7 on the R9700 alone in report 0123. The likely cause is
the speculation settings his config carries and setup's configs do not. Measure it with the pi task of report 0123,
and give the first agent-work comparison of 1+1 against the R9700 alone with the same speculation settings.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- The Human User's config is `mixed_split/configs/iq3_xxs-mixed.example.json` (paths as placeholders), with these
  differences in his own copy: `--vram-reserve-mib 500`, front `--vram-reserve-mib 300`, build tag `0093`. Its
  speculation settings: `--spec 5 --mtp-max-t 2 --spec-min-p 0.5 --mtp-window 16384`; env `STRATA_SPLIT_OVERLAP=1`,
  `STRATA_PIPELINE_AUTO=0`, `STRATA_MTP_STAGE0=0`, `HIP_FORCE_DEV_KERNARG=0`, `GPU_MAX_HW_QUEUES=4`; also
  `--mmap-experts`, `--kv-resident 0`, `--prefill auto`, `--expert-profile`. All of these options exist in the
  current engine.
- Report 0123: three pi sessions on the R9700 alone (report 0109's config) agree within 0.8% (thinking) and 2.6%
  (tool calls), so one or two sessions per variant show a difference of 5% or more.
- pi as in report 0123: `--pi-args "--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions
  --no-session"` (the copied settings name a cloud model).

## Tasks
1. Write `out/handoff-0124/maxperf.json`: the example config with the Human User's values above, report 0109's
   engines (`out/handoff-0109/hip` for `exe`, its CUDA build for `--front-exe`, its vision builds if they exist,
   otherwise leave `vision` out and say so), the paths of `.ai/DATA.md`, and `--expert-profile` pointing to the
   profile setup uses (the example's path may not exist). Everything else as the example. Dry run, and check each copy:
   SDMA off, MTP, the speculation options where intended.
2. Four variants, two 15-minute pi sessions each, alternating (A B C D A B C D), on the pi task of report 0123:

   | Name | Config | Changes |
   | --- | --- | --- |
   | `maxperf` | `maxperf.json` (1+2) | none: the Human User's daily setup |
   | `twoamd-setup` | report 0109's `4070-ti-super+2xr9700-gpu0.json` (1+2) | none: what the benchmarks used so far |
   | `r9700-spec` | report 0109's `r9700-gpu0.json` | the four speculation options |
   | `one-spec` | report 0109's `4070-ti-super+1xr9700-gpu0.json` (1+1) | the four speculation options, `--prefill auto:16384`, no `--mmap-experts` (the server's shared arena), and the front's arena pin capped as in report 0122 |

   ```sh
   H=out/handoff-0109; N=out/handoff-0124
   S() { for o in --spec=5 --mtp-max-t=2 --spec-min-p=0.5 --mtp-window=16384; do printf -- '--set %s:%s ' "$1" "$o"; done; }
   setsid nohup python3 mixed_split/tools/bench_set.py --out $N/runs --tool pi \
     --pi-prompt .ai/runs/pi-sysgpu/prompt.md --pi-template .ai/runs/pi-sysgpu/project --pi-minutes 15 \
     --pi-args "--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session" \
     $(S r9700-spec-1) $(S r9700-spec-2) $(S one-spec-1) $(S one-spec-2) \
     --drop one-spec-1:--mmap-experts --drop one-spec-2:--mmap-experts \
     --set one-spec-1:--prefill=auto:16384 --set one-spec-2:--prefill=auto:16384 \
     --front-env one-spec-1:STRATA_ARENA_PIN_GIB=1 --front-env one-spec-1:STRATA_ARENA_LOCK=0 \
     --front-env one-spec-2:STRATA_ARENA_PIN_GIB=1 --front-env one-spec-2:STRATA_ARENA_LOCK=0 \
     maxperf-1=$H/mixed:$N/maxperf.json twoamd-setup-1=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json \
     r9700-spec-1=$H/hip:$H/configs/r9700-gpu0.json one-spec-1=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json \
     maxperf-2=$H/mixed:$N/maxperf.json twoamd-setup-2=$H/mixed:$H/configs/4070-ti-super+2xr9700-gpu0.json \
     r9700-spec-2=$H/hip:$H/configs/r9700-gpu0.json one-spec-2=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json \
     > $N/set.out 2>&1 < /dev/null &
   ```

3. `phase_probe.py report` over all eight runs (`--markdown $N/phases.md`).

## Hardware Test Budget
150 minutes (eight sessions of 15 minutes plus loading and checks).

## Completion Criteria
- `summary.md`, `finished`, eight results folders and `phases.md`, or the reason one is missing.

## Reporting
- Per variant (both runs): thinking and tool-call tok/s while writing, drafts accepted / offered, stalled seconds,
  requests, median prompt tok/s, and the effective options each engine reported (`engine.json`: drafting, spec
  window, MTP window, arena).
- The answers in plain words: does `maxperf` reach the Human User's 113 / 167? How much of the gap to report 0123
  do the speculation options explain (`r9700-spec` against report 0123)? `maxperf` against `twoamd-setup`?
  `one-spec` against `r9700-spec`, per phase, in percent?
