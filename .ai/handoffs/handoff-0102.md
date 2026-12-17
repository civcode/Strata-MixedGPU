# Handoff 0102

## Tier
2

## Objective
Measure how the prompt-chunk size changes prompt reading and decoding for NVIDIA + 2x R9700, NVIDIA + 1 R9700 and one
R9700 alone, and give a recommendation for setup's defaults.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (the sweep tool sets it in every variant and refuses another value).

## Context
- The release engines are installed in the working directory (`engine/`, `engine-front/`, built by setup from this
  branch). Do not rebuild them unless a variant cannot start because of the build; then say so.
- The Human User's 2026-12-17 benchmarks (`.ai/STATUS.md`): 1+2 reads prompts in 8,192-token chunks (the report's
  "8,192 prompt rows"), slower than the two R9700s alone (vanilla, chunks up to 32K). 1+1 with
  `--pipeline-windows 0` reads every suite prompt in one 32K chunk; the hypothesis is that the NVIDIA and AMD cards
  then cannot overlap, which would explain why 1+1 reads prompts more slowly than one R9700 alone.
- The chunk size is `--prefill`: `auto` (the largest chunk every card can lend memory for), `auto:32768` (auto up to
  32K), or a fixed number.
- Chat AI wrote `mixed_split/tools/chunk_sweep.py` (checked without a GPU: variants, configs and the summary in a dry
  run; **the runs themselves are unverified**). It makes the variants from a copy of a run config, runs
  `tools/strata_bench.py --long --runs 1` per variant from a fresh start, in alternating order over the rounds, checks
  the hardware after each run (`.ai/PROJECT.md`) and writes `summary.md` and `summary.json`.

## Tasks
1. Copy the run config setup wrote for NVIDIA + both R9700s (`strata-iq3_xxs.json` in the working directory, with
   `"gpu": [0, 1]` and `--front-exe`) to `out/handoff-0102/source-2.json`. If the working directory's config is not
   that one, make it with setup into a copy, not over the Human User's files, and say how. Variants with one AMD card
   use card 0 (the R9700 in the gen5 slot).
2. Dry run: `python3 mixed_split/tools/chunk_sweep.py --two out/handoff-0102/source-2.json --out out/handoff-0102
   --dry-run`. Check the eight configs in `out/handoff-0102/configs/`: `2-*` keep the front stage and both AMD cards;
   `1-*` have `"gpu": 0`, no layer split, `--pipeline-windows 0`; `hip-1` has no front-stage options.
3. The sweep: the same command without `--dry-run` (3 rounds of 8 variants, 24 runs). Run it in the foreground. Fix
   ordinary problems in the tool (paths, parsing, a variant's option) and rerun what is affected. A variant that does
   not start (for example a fixed chunk the cards cannot lend memory for) is a result: keep its log, name the reason.
4. For each variant, quote the effective prompt chunk from its report (the "Hand-off ... prompt rows" line and
   `prefill_cap` in `results.json`): check that the variants really differ.

## Constraints
- Change only `mixed_split/tools/chunk_sweep.py` and its own test if you add one; no engine or setup changes.
- Copies of the Human User's configs only; outputs in `out/handoff-0102/`.
- Close other GPU users before the sweep; one GPU job at a time.

## Hardware Test Budget
90 minutes (24 runs of about 3 minutes; agreed by the Human User for this sweep). If the budget runs out, finish the
current round and report the variants that have fewer than 3 runs.

## Completion Criteria
- `summary.md` with all variants that started: medians and ranges over the rounds for 4K, 16K and 32K prompt speed,
  the 32K first-token time, chat and agent decode, and the effective prompt rows.
- The hardware check passed after every run, or the sweep stopped as `Stopped (safety)` with the evidence saved.

## Reporting
- The summary table, copied into the report.
- For 1+2: does a larger chunk (`auto:32768`, `16384`, or with `--front-layers 12`) read prompts faster than `auto`,
  and what does it cost in decode? Which value would you make setup's default?
- For 1+1: do 8K or 16K chunks read 16K and 32K prompts faster than `auto` (one 32K chunk)? How does the best 1+1
  variant compare with `hip-1` (the same R9700 alone)?
- Differences inside the spread are "no measurable difference".
- Anything in the kernel log or the engine logs worth knowing (warnings, `paused the GPU`, a `non-finite logits` line).
