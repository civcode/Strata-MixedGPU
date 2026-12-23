# Handoff 0169

## Tier
1

## Objective
Build and measure two small engine changes for cards that hold only part of their experts, 1+1 and one R9700 at 16 GB (the
Human User, 2026-12-23): does the remaining swap wait come from the residency table, and how much faster do prompts
get when their experts are copied by a kernel?

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.** Report 0168's exception has ended.

## Context
- Report 0168: with `STRATA_HIP_ADAPT_KERNEL_COPY=1` serial 1+1 decodes at 104.1 tok/s (`nv` 106.4), and 1.7 ms per window
  are still spent waiting for swaps. SDMA read prompts 12% faster on 1+1 and 24% on one R9700; it stays off.
- **`feat/pipelined-1plus1` at `4dede2df3`**, two switches, both off by default (`.ai/DIVERGENCE.md`, the last two entries):
  - `STRATA_MIXED_RES_PATCH=1`: after a swap round only the changed residency entries go up, by vanilla's `res_patch` kernel on
    the verifier's stream; before, the whole table with a copy the host waits for. Active only in the serial loop on
    one host card; the start log says whether it is.
  - `STRATA_MIXED_PROMPT_KERNEL_COPY=1` (HIP): the experts streamed while a prompt is read, and the refill of the lent slots
    after it, are copied by a kernel.
  - New with `STRATA_DECODE_TIMING=1`: a line per request, `strata mixed split: N swap rounds: waiting for the copies .. ms, the
    residency table .. ms a round`. It also runs with the switches off, so `ref` shows where the wait is.
- Written without a GPU: syntax checked against the CUDA headers, `check_off_is_vanilla.py` 14 of 14; **not compiled**.
- `bench_set.py --sysprobe` now reports a GPU stall (an AMD card 95% busy at 50-125 W for 10 s, everything else idle) as
  a symptom in the after-run check.
- The slice: `session-0156a` late, `--start 66 --limit 42` (warm-up first).
- **Fixed plan:** one each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Build** both engines from `feat/pipelined-1plus1` at `4dede2df3` into `out/handoff-0169/{hip,cuda}/`, with report 0166's
   script and flags; the CPU tests on each backend and `check_off_is_vanilla.py`. Fixes on `feat/pipelined-1plus1`, each with
   its reason.
2. **Configs:** `.ai/runs/0169-configs.py` (from report 0168's `kcopy`, `nv`, `r1-16-kcopy`; the kernel copy for swaps is on in all but `nv`).
3. **Correctness first,** two short starts with `STRATA_ADAPT_CHECKRES=1`, `--start 66 --limit 10`: `check` and `r1-check`. Before every
   window the engine reads the card's table back and compares it with its own. **Expected: 0 mismatches.** With any mismatch:
   leave `patch`, `both` and `r1-both` out, run the rest, report the lines.
4. **Replays** in this order, with `.ai/runs/0164-runner.py replay NAME`:

   | Order | Name | Table patch | Prompt kernel copy |
   | ---: | --- | --- | --- |
   | 1 | `ref-1` | - | - |
   | 2 | `patch` | on | - |
   | 3 | `prompt` | - | on |
   | 4 | `both` | on | on |
   | 5 | `nv` (4070 alone) | - | - |
   | 6 | `r1` (one R9700, 16 GB) | - | - |
   | 7 | `r1-both` | on | on |
   | 8 | `ref-2` | - | - |

5. **Quick benches** for long prompts, `--bench "--long 64k,128k --think"` (default runs 3), one call each: `ref-1`'s config, `both`,
   `r1`, `r1-both`.
6. `replay_session.py summary`; `system_probe.py report`; report 0168's summary scripts.

## Hardware Test Budget
100 minutes of GPU runs (the build not counted): about 8 for the checks, 62 for the replays, 20 for the quick benches.

## Completion Criteria
- The build with its tests, the two checks, eight replays and four quick benches; or where it stopped and why.

## Reporting
- Build, tests, every fix with its reason. The two checks: windows compared, mismatches.
- **Did each switch act?** Its start line; patched rounds and entries per round; whether an ordinary copy was reported.
- **Where the swap wait is,** from the new line: the copies and the table, ms per round and per window, `ref` against `patch`. Is the
  table the fixed part report 0168 suspected?
- One table, all runs: decode tok/s (thinking, tool calls), prompt tok/s and median, ms per window with verify, drafting, swap
  wait and join, swaps and tokens per window.
- **Prompts:** `prompt` against `ref`, `r1-both` against `r1`, in the replays and at each quick-bench length (median, range, whether they
  overlap), beside what SDMA gave in report 0168; the time after a prompt until the first token.
- **Where 1+1 stands:** `both` against `nv` and against `r1-both`.
- RAM, CPU, power, busy % and fan per card, J per token. The two `ref` runs and their difference.
- Non-finite events, window failures, link errors, pauses, stalls.
