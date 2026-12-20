# Handoff 0141

## Tier
2

## Objective
Steps 1 and 4 of `.ai/FASTER_1PLUS1.md` (the Human User, 2026-12-20). Two quick-bench questions, no engine change:
1. Does 1+1 at 16 GB decode faster when the R9700 has about 1 GB more room for experts (what moving the drafter to the
   4070 would free)?
2. What does vanilla's all-cards split engine (`strata-split`: both cards on every layer) give on the two R9700s with
   IQ3_XXS, against their normal layer split?

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines for part 1: report 0139's build (`out/handoff-0139/mixed`, `339cc63bc`); engine sources unchanged since.
- Part 2: `strata-split-N` is a separate executable (`src/split`, `docs/SPLIT_ENGINE.md`), built with
  `packaging/build_split_hip.sh` (`CARDS=2`, `ARCHS=gfx1201`; ggml from the vendored `third_party/strata-ggml` unless
  `GG` is set). The rule for when it may run and the run config for it are in `strata_control/split_engine.py`
  (`apply_run_config`, `split_config`; `strata split-engine apply`, `strata_cli/split_cmd.py`): all routed experts in
  the cards' VRAM, context at most 131,072, about 27.5 GiB of RAM for the locked embedding table plus buffers. 2x
  gfx1201 has run only with the IQ3_S set at 8K context (the module's `TESTED` note); with IQ3_XXS it is untested
  (`allow_untested`, or `--split-engine on`). The i-quant tiles on AMD are a first, untuned version.
- Development runs use `--think` (`.ai/PROJECT.md`). The quick bench is the measure; no agent runs.

## Tasks
1. **Part 1:** two configs from report 0139's `ser` without its instrumentation: `r16550` (host reserve 16550, as
   0139) and `r15550` (15550). Four detached `bench_set.py --tool quick --bench "--runs 1 --long --think" --sysprobe`
   runs, alternating `r16550`, `r15550`, `r16550`, `r15550`, fresh server each. From each start: host expert slots,
   resident KV, VRAM on the R9700.
2. **Part 2, build:** `strata-split-2` for gfx1201 in `out/handoff-0141/split` with this checkout. If it does not build,
   report the error and skip the runs of part 2.
3. **Part 2, configs:** the two R9700s with IQ3_XXS: `2x-layer` (report 0128's `2xr9700`, its normal pipelined layer
   split) and `2x-split` (the run config `split_engine.py` writes for the all-cards split from the same base). Both at
   the same context: 131,072, or the largest the split's memory rule accepts if that is smaller (the same value for
   `2x-layer`). Vision on the CPU in both. If the rule refuses even with `allow_untested`, report its line and stop
   part 2.
4. **Part 2, runs:** four detached quick runs as in task 1, alternating `2x-layer`, `2x-split`, `2x-layer`,
   `2x-split`. From each start: what the engine reports about the split (cards, context, drafter, exchange path: peer
   push or host memory), VRAM per card, RAM in use.
5. `system_probe.py report` over all runs; delete the `pi-agent` folders if any.

## Hardware Test Budget
60 minutes (the build not counted).

## Completion Criteria
- Part 1's four runs; part 2's build and four runs, or the reason one is missing.

## Reporting
- Part 1: per config (two runs each) host slots, resident KV, R9700 VRAM; quick bench (4K / 16K / 32K prompt, chat and
  agent decode), `r15550` against `r16550` in percent; expert hit rate from the request history.
- Part 2: the build; the split's start-up facts; quick bench per config (two runs each), `2x-split` against
  `2x-layer` in percent; CPU and per-card power, RAM peak, swap.
- Non-finite events, window failures and pauses per run.
