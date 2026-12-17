# Handoff 0112

## Tier
2

## Objective
Find out whether the current code still needs `HSA_ENABLE_SDMA=0`: reproduce the circumstances of the 19 November host
crash (`.ai/HARDENING.md`) many times over, once with SDMA off as the control and in **three rounds with SDMA on**
(the Human User, 2026-12-17: "can we recreate the exact circumstances but with our current code and try if it works
now without export HSA_ENABLE_SDMA=0"; "make it three rounds").

**First rule: `HSA_ENABLE_SDMA=0` in every run, with one exception the Human User made for this handoff only
(`.ai/PROJECT.md`):** the three `park_stress.py --sdma on` rounds below. Every other process, test and tool keeps it.

## Context
- **Handoff 0111 again, fixed.** Its control round never parked: the conversation cache (3 GiB) could not hold the two
  conversations, so every switch reread the whole prompt (`cached` 0, 36-51 s per request), with only 0.9 GiB swapped.
  `park_stress.py` now sets a 12 GiB conversation cache in the config copy, stops with exit 2 after the first switches
  if they do not restore (more than half the prompt from cache), and ends a round after `--max-min` minutes.
- The crash (`.ai/HARDENING.md`): a MixedGPU session, a conversation parked and restored at 214K tokens, Linux swapping
  (~8 GB), the AMD driver restoring userptr memory; two processes' memory overwritten, an Oops, an unclean reboot. The
  carried commit stages GPU-to-host copies through pinned memory; host-to-GPU restore copies still read pageable memory.
- The Human User leaves this running overnight (2026-12-17): up to 6 hours. If the machine crashes, nobody restarts
  it before morning; the persistent journal keeps the kernel log (checked by the Human User: earlier boots listed).
- Configs and builds: report 0109's (`out/handoff-0109/`), the NVIDIA + 2x R9700 MixedGPU config.

## Tasks
1. Before any GPU run: check that the journal is persistent (`journalctl --list-boots` lists earlier boots, or
   `/var/log/journal` exists) and that the PC has swap. If either is missing, stop before the SDMA-on rounds and
   report: the Human User decides (a crash must leave its kernel log behind).
2. Dry check: `python3 mixed_split/tests/test_park_stress.py`.
3. Four runs, in this order, each from a fresh start, `sync` before each:

   ```sh
   C=out/handoff-0109/configs/4070-ti-super+2xr9700-gpu0.json; K=out/handoff-0109/mixed
   python3 mixed_split/tools/park_stress.py --config $C --checkout $K --out out/handoff-0112/sdma-off --sdma off \
     --max-min 60 --leave-gib 4 --cache-min-free-mib 1024
   for i in 1 2 3; do
     python3 mixed_split/tools/park_stress.py --config $C --checkout $K --out out/handoff-0112/sdma-on-$i --sdma on \
       --max-min 60 --leave-gib 4 --cache-min-free-mib 1024 \
       --override "can we recreate the exact circumstances but with our current code and try if it works now without export HSA_ENABLE_SDMA=0 / make it three rounds"
   done
   ```

   Conversations of 200K and 150K tokens, 12 GiB conversation cache, 4 GiB left available, up to 60 minutes of
   switches per round (the time limit ends a round; that is not a failure).
4. Exit 1 (a kernel symptom or the after-run check) is a safety stop: no further GPU runs. Exit 3 (`non-finite
   logits`, checks passed) is a finding: record it and go on with the next round. Exit 2 is a tool error, including
   "restores not happening": find the cause (the server log's conversation-cache lines), fix it with ordinary
   changes to `park_stress.py` or its options, and run that round again.
5. If the machine crashes or resets: after the reboot, save `journalctl -b -1 -k` to `out/handoff-0112/` and report;
   no further GPU runs.

## Constraints
- Ordinary fixes to `mixed_split/tools/park_stress.py` only. No engine changes. One GPU job at a time. Outputs in
  `out/handoff-0112/`.

## Hardware Test Budget
360 minutes (four rounds of up to about 80 minutes each, including loading and growth).

## Completion Criteria
- Four `summary.md` files, or the reason a round has none.

## Reporting
- One table: SDMA, requests, restores seen, errors, non-finite logits, GPU pauses (count, max ms), swap peak,
  minimum available memory, outcome, after-run check. Copy each round's `summary.md` row.
- Kernel lines in scope, and `workqueue ... hogged CPU` warnings, per round with their times.
- Whether the swap pressure took effect (swap peak, available memory; the crash had about 8 GB swapped) and whether
  restores happened (restores seen against switches).
