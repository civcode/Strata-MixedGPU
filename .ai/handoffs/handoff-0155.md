# Handoff 0155

## Tier
1

## Objective
1+2 (the Human User, 2026-12-22): build and check the long-prompt fix for the drafter on the 4070, with the CPU
tests and the quick bench only. (The layer moves with heat and fan come later, on the new recordings' slices, after a
test of those replays.)

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0153: with the drafter on the 4070 (`STRATA_MIXED_FRONT_DRAFTER=1`) every prompt of 32K tokens or more
  failed in 1+2 (`front link: a reply out of order`). Fixed on `feat/pipelined-1plus1` at `aea8877ab`
  (`.ai/DIVERGENCE.md`, the 1+2 front drafter entry): the layer split's last stage sends the drafter's prompt rows from
  its own thread, so every link call is now one locked exchange, and with several host cards the drafter's prompt
  rows have a slot of their own (slot 8; link protocol 7: both engines from this build). The link tests pass on a
  machine without GPUs; the engines were not compiled.
- Configs: `out/handoff-0153/configs/{c3,c3d}.json` (report 0153), with the engines of task 1.

## Tasks
1. **Build** both engines from `feat/pipelined-1plus1` at `aea8877ab` into `out/handoff-0155/{hip,cuda}/`; the CPU
   tests (`mixed_split_tests` includes the new two-thread link test) and `check_off_is_vanilla.py`. Fixes on
   `feat/pipelined-1plus1`, each with its reason.
2. **Configs** in `out/handoff-0155/configs/`: report 0153's `c3` and `c3d`, with these builds. From each start: the
   layer plan per card, the drafter's card, expert slots per card, VRAM free per card after load, the link protocol.
3. **The fix, quick bench:** `c3d` and `c3`, one call each, `--bench "--long 64k,128k --think"` (default runs 3), as
   in report 0153's task 5. Every prompt length must complete without a link error or restart. Drafts accepted per
   length for both: wrong drafter rows would show as acceptance far below `c3`'s.

## Hardware Test Budget
30 minutes of GPU runs (the builds not counted).

## Completion Criteria
- The build with the tests; the two quick benches; or where it stopped and why.

## Reporting
- Build, tests, `check_off_is_vanilla.py`; every fix with its reason.
- Per start: the items of task 2.
- Quick benches: prompt tok/s and decode per length for `c3d` and `c3`, drafts accepted per length, any request error
  or restart, and the whole engine log's link errors (none expected).
- The firmware: `linux-firmware-amd-graphics` version and the R9700s' DMUB version from the kernel log (the Human
  User installed 0ubuntu3.5 on 2026-12-22).
- Non-finite events.
