# Handoff 0168

## Tier
1

## Objective
Find the fastest way to get swapped experts into the R9700 (the Human User, 2026-12-23): three existing settings with
SDMA off, and SDMA switched on. No engine change, no build.

**First rule, with an exception for three runs.** `HSA_ENABLE_SDMA=0` in every GPU run **except `sdma`, `sdma-ov` and
`r1-16-sdma`**, which run with `HSA_ENABLE_SDMA=1`. The Human User, 2026-12-23: "we should try turning it on."
(`.ai/PROJECT.md`, the exception for this handoff.) `.ai/runs/0168-runner.py` sets it in those three only.

## Context
- Report 0167: swap copies hold up serial 1+1 by 2.6 ms per window, the 4070 alone by 0.5. They run at an estimated
  10 GB/s on a link measured at 28.8. One R9700 alone has the same problem (9.5 GB/s, 3.6 ms per window).
- **What is known about SDMA here:** report 0115 found it worth 0.5 to 1.4% of prompt speed, no decode difference, on 2x
  R9700. Those cards hold every expert, so nothing was swapped: it says nothing about this case. Report 0114 ran about
  7,100 restores with SDMA on without a symptom, but under far less memory pressure than the 19 November host crash.
- **The risk, larger than in those tests:** vanilla's #884 is a GPU hang on 2x RX 6900 XT from exactly this combination,
  adaptive swaps and SDMA (with the MMQ prompt path; any one off avoids it). Another card generation, but not tested on
  the R9700. And 1+1 leaves only about 4.7 GB of RAM free, where the 19 November crash came while Linux was swapping.
- `STRATA_HIP_ADAPT_KERNEL_COPY=1`: each swap is copied by one kernel instead of the runtime's copy; needs the expert's RAM
  to be registered with the card and 16-byte aligned, else it takes the ordinary copy without saying so.
- `STRATA_ADAPT_OVERLAP=1`: the next window starts at once, a layer waits for its own copies. Allowed in serial 1+1; the
  start log says whether it is on.
- The slice: `session-0156a` late, `--start 66 --limit 42` (warm-up first). Engines: report 0166's builds.
- **Fixed plan:** every run below is set; one each, back to back, no cool-downs; within about 3%: undecided.

## Tasks
1. **Without the GPUs:** how much of the expert RAM is registered with the R9700, from the start logs of report 0166's
   `g4-new-serial` and `r1-16` and the code (the shared arena registers each process's own layers; the pin limit). If a
   part is not, how many of the swapped experts it can hold.
2. **Configs:** `.ai/runs/0168-configs.py` writes them and `plan.txt` to `out/handoff-0168/`.

   | Order | Name | From (0166) | Change |
   | ---: | --- | --- | --- |
   | 1 | `ref-1` | `g4-new-serial` | - |
   | 2 | `kcopy` | `g4-new-serial` | kernel copy |
   | 3 | `overlap` | `g4-new-serial` | overlap |
   | 4 | `kcopy-ov` | `g4-new-serial` | kernel copy and overlap |
   | 5 | `swaps48` | `g4-new-serial` | `--adapt-swaps 48` |
   | 6 | `nv` | `nv-1` | - |
   | 7 | `r1-16` | `r1-16` | - |
   | 8 | `r1-16-kcopy` | `r1-16` | kernel copy |
   | 9 | `sdma` | `g4-new-serial` | **SDMA on** |
   | 10 | `sdma-ov` | `g4-new-serial` | **SDMA on**, overlap |
   | 11 | `r1-16-sdma` | `r1-16` | **SDMA on** |
   | 12 | `ref-2` | `g4-new-serial` | - |

   All 1+1 runs also have `STRATA_SPLIT_TIMING=1` (the row copy's timer).
3. **Replays** in that order with `.ai/runs/0168-runner.py replay NAME`, started detached as in report 0166. The SDMA runs
   come late on purpose: if one shows a symptom, everything but `ref-2` is already measured.
   - An abnormal after-run check ends the GPU runs of this turn, as always.
   - If the GPU hangs: stop cooperatively, never SIGKILL; start nothing more; save the kernel and engine logs; report.
4. `replay_session.py summary`; `system_probe.py report`; `0164-summary.py`, `0166-window-time.py`, `0167-swaps.py` (its GB/s
   estimate holds for runs without overlap only).

## Hardware Test Budget
105 minutes of GPU runs (about 90 for the twelve replays).

## Completion Criteria
- Task 1 and the twelve replays; or where it stopped and why.

## Reporting
- **Did each setting act?** The kernel-copy line, the overlap line, the swap limit, and per run the SDMA value the engine
  processes really had (`sdma.json`).
- **One table, all runs:** decode tok/s (thinking, tool calls), prompt tok/s and median, ms per window with verify, drafting,
  swap wait and join, swaps per window, expert hit rate, tokens per window, estimated GB/s of the swap copies.
- **Which way is fastest,** each against the mean of the two `ref` runs, and the best against `nv` (the 1+1 gap now). The
  difference between `ref-1` and `ref-2`.
- **What SDMA adds over the best setting without it:** `sdma` against `kcopy`, `sdma-ov` against `kcopy-ov`, decode and prompts.
- **One R9700 at 16 GB:** `r1-16` against `-kcopy` and `-sdma`, and what is left of 1+1's lead.
- RAM (MemAvailable minimum, swap peak), CPU % and W, power, busy % and fan per card, J per token.
- For the SDMA runs apart: kernel lines, GPU pauses, non-finite events, anything unusual. Three clean runs are not
  proof that SDMA is safe; say so.
- Task 1's answer.
