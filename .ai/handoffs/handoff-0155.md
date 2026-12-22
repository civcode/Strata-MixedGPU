# Handoff 0155

## Tier
1

## Objective
1+2 (the Human User, 2026-12-22): build and check the long-prompt fix for the drafter on the 4070, then move layers
from the second R9700 to the first, with the drafter on the second R9700 (`c3`) and on the 4070 (`c3df`), measuring
tok/s and how evenly the cards carry the load: power, junction temperature and fan per physical card.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0153: with the drafter on the 4070 (`STRATA_MIXED_FRONT_DRAFTER=1`) every prompt of 32K tokens or more
  failed in 1+2 (`front link: a reply out of order`). Fixed on `feat/pipelined-1plus1` at `aea8877ab`
  (`.ai/DIVERGENCE.md`, the 1+2 front drafter entry): the layer split's last stage sends the drafter's prompt rows from
  its own thread, so every link call is now one locked exchange, and with several host cards the drafter's prompt
  rows have a slot of their own (slot 8; link protocol 7: both engines from this build). The link tests pass on a
  machine without GPUs; the engines were not compiled.
- Report 0154 (against `c3`): `c3df` (drafter on the 4070, all 7,680 experts there via `--front-arg --expert-cache
  --front-arg 7680`) -3.7% decode, -3.2% prompt; with the drafter on the 4070 the second R9700 drops from about 82% to
  54% busy and from about 250 to 130 W, while the 4070 rises to 50-54%.
- `.ai/PROJECT.md`, "Balance and fan noise count too": a config with somewhat lower tok/s but a more even load and
  a quieter fan is an option to offer. The Human User's live records: `layer-split=34` decoded about 5% below `auto`
  with the second R9700 quieter.
- `"layer_split"` gives the first layer of the second R9700 (report 0153's `c3ds`: `"32"` = R9700 #1 15-31, #2 32-47).
  `auto` here is #1 15-30, #2 31-47.
- One replay per config, the reference first and last (`.ai/PROJECT.md`, "Replays of a recording").
- Report 0154's config builder: `.ai/runs/0154-configs.py` (from `out/handoff-0153/configs/`).

## Tasks
1. **Build** both engines from `feat/pipelined-1plus1` at `aea8877ab` into `out/handoff-0155/{hip,cuda}/`; the CPU
   tests (`mixed_split_tests` includes the new two-thread link test) and `check_off_is_vanilla.py`. Fixes on
   `feat/pipelined-1plus1`, each with its reason. All runs below use these builds.
2. **Configs** in `out/handoff-0155/configs/`, from report 0154's `c3` and `c3df` (and 0153's `c3d` for task 3):

   | Name | From | `layer_split` | R9700 #1 / #2 |
   | --- | --- | --- | --- |
   | `c3` | 0154 `c3` | auto | 15-30 / 31-47 + head + drafter |
   | `c3-33` | 0154 `c3` | `"33"` | 15-32 / 33-47 + head + drafter |
   | `c3-34` | 0154 `c3` | `"34"` | 15-33 / 34-47 + head + drafter |
   | `c3df` | 0154 `c3df` | auto | 15-30 / 31-47 + head |
   | `c3df-32` | 0154 `c3df` | `"32"` | 15-31 / 32-47 + head |
   | `c3d` | 0153 `c3d` | auto | (task 3 only) |

   From each start: the layer plan per card, the drafter's card, expert slots per card against all experts of its
   layers, VRAM free per card after load, the front's prompt chunk, the LOW warning if any. Which PCI address is
   R9700 #1 and which #2.
3. **The fix, quick bench:** `c3d` and `c3`, one call each, `--bench "--long 64k,128k --think"` (default runs 3), as
   in report 0153's task 5. Every prompt length must complete without a link error or restart. Drafts accepted per
   length for both: wrong drafter rows would show as acceptance far below `c3`'s.
4. **Replays** of `session-0151` (whole), `bench_set.py --tool replay --sysprobe --no-thp`, one each, in this order:
   `c3`, `c3-33`, `c3-34`, `c3df`, `c3df-32`, `c3`. Before each replay wait until both R9700 junctions are within
   5 °C of their idle values measured at the session's start (at most 10 minutes; say when the limit was hit), so the
   fans start from the same state. The waits do not count against the budget.
5. **Repeats** only while the budget lasts: a config within 3% of the mean of the two `c3` runs (decode) gets one more
   replay, together with `c3`; the closest first.
6. `replay_session.py summary`; `system_probe.py report`.

## Hardware Test Budget
90 minutes of GPU runs (builds and the cool-down waits not counted): about 20 for task 3, 55 for the six replays, the
rest for task 5.

## Completion Criteria
- The build with the tests; the quick benches; the six replays, or where the set stopped and why.

## Reporting
- Build, tests, `check_off_is_vanilla.py`; every fix with its reason.
- Quick benches: prompt tok/s and decode per length for `c3d` and `c3`, drafts accepted per length, any request error.
- Per start: the items of task 2.
- Per replay: wall time, engine decode tok/s, prompt tok/s, phase table, drafts accepted, generated tokens. The two
  `c3` runs and their difference; each config in percent against their mean.
- **Per replay and physical card (PCI address, and whether it was #1 or #2):** busy %, power average and peak,
  junction temperature average and peak, memory temperature peak, fan duty % and RPM (average over the second half
  of decoding, and peak), graphics clock while busy. The idle values and start temperatures before each replay. One
  table across the six replays, so the balance and the fan can be read beside tok/s.
- Which config gives the most even power between the R9700s and the lowest peak fan, and what it costs in tok/s.
- Non-finite events, window failures, pauses, penalty fallbacks.
