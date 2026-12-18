# Handoff 0121

## Tier
2

## Objective
A short trial of the overnight benchmark before it runs for a night (the Human User, 2026-12-18): does
`bench_set.py --tool session` start the server, drive the synthetic agent session to its end, stop the server
cooperatively, check the machine, and give results that two configurations can be compared on? About 30 minutes.

**First rule: `HSA_ENABLE_SDMA=0` in every run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- `bench_set.py --tool session` (Chat AI; tested against stubs only, never on the GPU): starts the server from the
  config copy, runs `mixed_split/tools/agent_session.py run OUT/results/NAME/session --url ... <options>`, stops the
  server cooperatively, then the after-run check. The session driver (`.ai/RC.md`, "The workload model"): a 10K
  system prompt with tools, tool outputs of 500-20,000 tokens, pruning, compactions; byte-identical requests for every
  configuration from a fixed seed; the model's reply is timed and dropped, with a fixed token budget per request.
- `--scaled` is the driver's smoke-test size: context 32,768, one compaction.
- MixedGPU config: report 0109's, with `--mmap-experts` dropped so the server makes its shared arena, and one AMD card
  at `--prefill auto:16384` (setup's defaults since `0424b96af`).

## Tasks
1. `python3 mixed_split/tools/agent_session.py selftest` (stub server, no GPU) must pass.
2. Dry run, then start the set detached and watch `summary.md` until `finished` exists:

   ```sh
   H=out/handoff-0109; ONE=$H/mixed:$H/configs/4070-ti-super+1xr9700-gpu0.json; AMD1=$H/hip:$H/configs/r9700-gpu0.json
   mkdir -p out/handoff-0121
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0121 --tool session --bench "--scaled" \
     --drop "1+1-scaled:--mmap-experts" --set "1+1-scaled:--prefill=auto:16384" \
     r9700-scaled=$AMD1 1+1-scaled=$ONE \
     > out/handoff-0121/scaled.out 2>&1 < /dev/null &
   # after out/handoff-0121/finished: one capped run at the full context, to time requests as the context grows
   mkdir -p out/handoff-0121/capped
   setsid nohup python3 mixed_split/tools/bench_set.py --out out/handoff-0121/capped --tool session \
     --bench "--max-requests 40" \
     --drop "1+1-capped:--mmap-experts" --set "1+1-capped:--prefill=auto:16384" \
     1+1-capped=$ONE \
     > out/handoff-0121/capped.out 2>&1 < /dev/null &
   ```

3. Check, and report each point: the server's arena line in the MixedGPU runs; every request returned (no errors);
   the two scaled sessions sent the same requests (same count, same prompt token counts per request) and generated
   the same number of tokens per request; the session's own summary checks passed; the after-run checks; nothing left
   running.

## Constraints
- Ordinary fixes to `bench_set.py` and `agent_session.py` only; say what changed and run the part again. Outputs in
  `out/handoff-0121/`. One GPU job at a time.

## Hardware Test Budget
40 minutes.

## Completion Criteria
- Both sets finished with results, or the reason one did not.

## Reporting
- Per run: requests, wall time, prompt tokens of the last request, median time per request and tok/s (prompt and
  decode) as the driver reports them, errors.
- The capped run: time per request against the prompt size, and from it an estimate of a full session's duration
  (two compactions) for one configuration.
- Anything the overnight run should do differently.
