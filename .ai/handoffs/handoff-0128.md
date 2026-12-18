# Handoff 0128

## Tier
2

## Objective
The overnight agent benchmark (the Human User, 2026-12-18): seven configurations, three 15-minute pi sessions each,
in alternating order, with the same engine build everywhere and the same options wherever the cards do not require
a difference. It answers, on real agent work and per phase: is 1+1 at least 10% faster than the R9700 alone; what
do 1+2, 2x R9700 and the 4070 alone give; what does 16 GB cost 1+1; and how much does the Human User's maxperf
config add over setup's 1+2.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Engines: report 0127's build in `out/handoff-0127/mixed` (with the arena fix): its HIP engine for every HIP-only
  variant and as the host of every mixed one, its CUDA engine for the 4070 alone and as every front stage. If a
  variant needs a vision helper that build lacks, build it the same way, or take report 0109's helper of the same
  backend for every variant of that backend, and say which.
- The task: `.ai/runs/pi-sysgpu/` (prompt and project folder; the agent now continues past Phase A until stopped).
  pi as in reports 0123 and 0126: `--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session`.
- Report 0123: three sessions of one config agree within 0.8% (thinking) and 2.6% (tool calls).

## Tasks
1. **Configs.** In the 0127 clone, run setup once per setup variant with the arguments that select its cards
   (`STRATA_SETTINGS_FILE=<clone>/settings.json`, context 262,144, the paths of `.ai/DATA.md`, `--draft-vocab cjk`, no
   new build), and copy each config to `out/handoff-0128/configs/NAME.json`:

   | Name | Cards |
   | --- | --- |
   | `nv` | RTX 4070 Ti SUPER alone (CUDA) |
   | `r9700` | R9700 card 0 alone (HIP) |
   | `2xr9700` | both R9700 (HIP) |
   | `1+1` | 4070 + R9700 card 0 (MixedGPU) |
   | `1+2` | 4070 + both R9700 (MixedGPU) |
   | `1+1-16GB` | a copy of `1+1` with `--vram-reserve-mib 17000` on the host (report 0119's simulated 16 GB card) |

2. **Align them.** Write one table of every option of the six configs, side by side. Options that follow from the
   cards stay as setup wrote them: the GPUs, the split, the front layers and their options, `--pipeline-windows`, the
   VRAM reserves, the shared arena of the mixed variants. Everything else gets one value in all six: `"drafting":
   "mtp"`, context, `--kv` and `--kv-resident`, setup's speculation options (`--spec`, `--spec-min-p` and any other
   speculation option setup writes), vision, `--prefill` (`auto:16384` for one AMD card, also for `r9700`; `auto`
   for two). An option that fits neither group takes the `1+1` value; note it. The report shows the final table.
3. **maxperf.** `out/handoff-0128/configs/maxperf.json` from `mixed_split/configs/iq3_xxs-mixed.example.json` with the
   Human User's values: `--vram-reserve-mib 500`, front `--vram-reserve-mib 300`, the 0127 engines and paths of
   `.ai/DATA.md`, `--expert-profile` pointing to setup's profile in `Strata-data`. Keep `--mmap-experts` (the Human
   User: the model fits in VRAM, RAM stays free), `--kv-resident 0`, `--spec 5 --mtp-max-t 2 --spec-min-p 0.5
   --mtp-window 16384`, `STRATA_MTP_STAGE0=0`, `HIP_FORCE_DEV_KERNARG=0`. Remove `STRATA_SPLIT_OVERLAP`,
   `STRATA_PIPELINE_AUTO` and `GPU_MAX_HW_QUEUES` (no effect beside `--pipeline-windows 2`, or the runtime default).
4. **The night.** Dry run, then 21 sessions detached, in three rounds of all seven (`nv-1 r9700-1 2xr9700-1 1+1-1
   1+2-1 1+1-16GB-1 maxperf-1 nv-2 ...`), with `bench_set.py --out out/handoff-0128/runs --tool pi --pi-prompt
   .ai/runs/pi-sysgpu/prompt.md --pi-template .ai/runs/pi-sysgpu/project --pi-minutes 15 --pi-args "<pi options
   above>"`, each run as `NAME-N=out/handoff-0127/mixed:out/handoff-0128/configs/NAME.json`. Check after the first
   round that every variant's `phases.jsonl` has writing-phase polls.
5. `phase_probe.py report` over all 21 runs (`--markdown out/handoff-0128/phases.md`).

## Hardware Test Budget
420 minutes.

## Completion Criteria
- The config table, `summary.md`, `finished`, 21 results folders and `phases.md`, or the reason one is missing.

## Reporting
- Per variant, median of three and the range: thinking, tool-call and answer tok/s while writing; drafts accepted /
  offered; stalled seconds; requests; median prompt tok/s by size of the read.
- In percent, per phase: `1+1` against `r9700` (the 10% bar), `1+2` against `2xr9700`, `1+1-16GB` against `1+1`,
  `maxperf` against `1+2`, `2xr9700` against `r9700`, `nv` against `r9700`. Say where the ranges overlap.
- The final option table, and what plain setup wrote where it was changed.
- Engine-logged pauses per variant (count and longest).
