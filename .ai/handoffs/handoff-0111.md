# Handoff 0111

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
- The crash: a MixedGPU session, a conversation parked and restored at 214K tokens, Linux swapping (~8 GB), the AMD
  driver restoring userptr memory; two processes' memory overwritten, an Oops, an unclean reboot. The carried commit
  stages GPU-to-host copies through pinned memory; host-to-GPU restore copies still read pageable memory.
- `mixed_split/tools/park_stress.py` (Chat AI; tested against a stub server only, never on the GPU): two
  conversations take turns on one slot, so every request parks one and restores the other; a memory hog (which the OOM
  killer takes first) keeps `MemAvailable` near `--leave-gib` so Linux swaps. It stops at the first kernel error in
  scope or `non-finite logits`, stops the server cooperatively, and runs `after_run.py`'s check. `--sdma on` needs
  `--override` with the Human User's words; it writes them to the output.
- Configs and builds: report 0109's (`out/handoff-0109/`), the NVIDIA + 2x R9700 MixedGPU config.

## Tasks
1. Before any GPU run: check that the journal is persistent (`journalctl --list-boots` lists earlier boots, or
   `/var/log/journal` exists) and that the PC has swap. If either is missing, stop before the SDMA-on rounds and
   report: the Human User decides (a crash must leave its kernel log behind).
2. Dry check: `python3 mixed_split/tests/test_park_stress.py`.
3. Four runs, in this order, each from a fresh start, `sync` before each:

   ```sh
   C=out/handoff-0109/configs/4070-ti-super+2xr9700-gpu0.json; K=out/handoff-0109/mixed
   python3 mixed_split/tools/park_stress.py --config $C --checkout $K --out out/handoff-0111/sdma-off --sdma off
   for i in 1 2 3; do
     python3 mixed_split/tools/park_stress.py --config $C --checkout $K --out out/handoff-0111/sdma-on-$i --sdma on \
       --override "can we recreate the exact circumstances but with our current code and try if it works now without export HSA_ENABLE_SDMA=0 / make it three rounds"
   done
   ```

   Defaults: conversations of 200K and 150K tokens, 200 switches, 3 GiB left available.
4. Exit 1 (a kernel symptom or the after-run check) is a safety stop: no further GPU runs. Exit 3 (`non-finite
   logits`, checks passed) is a finding: record it and go on with the next round. Exit 2 is a tool error: fix it
   (ordinary fixes to `park_stress.py`) and run that round again.
5. If the machine crashes or resets: after the reboot, save `journalctl -b -1 -k` to `out/handoff-0111/` and report;
   no further GPU runs.

## Constraints
- Ordinary fixes to `mixed_split/tools/park_stress.py` only. No engine changes. One GPU job at a time. Outputs in
  `out/handoff-0111/`.

## Hardware Test Budget
180 minutes (four runs of about 30-40 minutes each, including loading).

## Completion Criteria
- Four `summary.md` files, or the reason a round has none.

## Reporting
- One table: SDMA, requests, restores seen, errors, non-finite logits, GPU pauses (count, max ms), swap peak,
  minimum available memory, outcome, after-run check. Copy each round's `summary.md` row.
- Kernel lines in scope, and `workqueue ... hogged CPU` warnings, per round with their times.
- Whether the swap pressure took effect (swap peak, available memory) and whether restores happened (restores seen).
