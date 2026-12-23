# Report 0165

**Status: Completed.** All eight replays ran in the planned order.

**Verdict: a layer split as such does not lower MTP acceptance. The drafter on the 4070 in 1+1 does.**

- **`2x` and `c3r` draft as well as the single cards** once the MTP is the only draft source and no window is guessed:
  90.7% and 91.9%, against 91.1-91.3%. Their lower values in reports 0162 and 0164 came from what lookup and guessed or
  pipelined windows took: explanation (a).
- **`g4` still accepts less:** 89.2% with one draft (about -2 points against the single cards, -2.7 against `c3r`) and
  76.7% against `nv`'s 81.7% with three (-5.0). That is explanation (b), but only where the drafter runs in the front stage.
- **Likely cause: the front-stage drafter forgets its context at every agent turn.** The engine logs it: "the drafter's K/V
  is not kept with checkpoints … after a restore its chain starts fresh at the restored position". All 41 turns after the
  first restored a checkpoint. The code and the pattern in the data fit this, but it is not proven; that needs an
  engine change.
- **It is about half of report 0164's acceptance gap** (5 of 11 points, three drafts). The rest came from (a).

## How the runs went

- `HSA_ENABLE_SDMA=0` in every config and environment; `"drafting": "mtp"` in all eight starts.
- Engines: report 0155's builds (`aea8877ab`). No engine change, no build.
- GPU time: 72.5 of the 75 minutes.
- All after-run checks were normal, the kernel excerpts are empty, and no GPU process is left running.
- Every replay: 42 requests, 0 errors, 0 prompt mismatches, 53,937 tokens read, after the 175,708-token warm-up.

## Settings and starts (task 1)

- **Lookup off:** `--suffix-draft 0` stops lookup drafts entirely. `--lookup-max-t 0` alone does not; I set both.
- **Guessed and pipelined windows off:** `--pipeline-windows 0` on `2x`, `g4` and `c3r`, so all eight runs use the same
  serial decode loop. Theta 1.1 was also set there but has no effect in that loop. The option must be 0, not left out:
  a layer split on these cards turns it on by default.
- **Extra logging in every run:** `STRATA_SPEC_DEPTH=1` (acceptance per draft position) and `STRATA_SPEC_TRACE` (drafts,
  probabilities and committed tokens of each window). Both exist in the engine.

| Run | Start log: spec / mtp_max / lookup | Drafter | Expert slots | VRAM free, MiB |
|---|---|---|---|---|
| `nv-a1` (both) | 4 / 2 / 0 | 4070 | 5,502 of 24,576 | 307 |
| `r1-a1` | 5 / 2 / 0 | R9700 | 13,068 of 24,576 | 644 |
| `2x-a1` | 5 / 2 / 0 | second R9700, with the head | all | 6,062; 3,628 |
| `g4-a1` | 4 / 2 / 0 | 4070 (front stage) | 4070 all 7,680; R9700 6,519 of 16,896 | 695; 16,706 |
| `c3r-a1` | 5 / 2 / 0 | R9700, with the head | 4070 all 7,680; R9700 5,949 of 16,896 | 1,711; 16,694 |
| `nv-a3` | 4 / 4 / 0 | 4070 | 5,502 of 24,576 | 307 |
| `g4-a3` | 4 / 4 / 0 | 4070 (front stage) | as `g4-a1` | 695; 16,706 |

- **MTP drafts per window:** `mtp_max` minus one, so one or three.
- **Counters:** no lookup window in any trace, no "suffix drafts" line and no "strata pipeline" line in any log.
- **One setting still differs:** `r1` and `2x` have `--mtp-window 16384`, the others the default 32,768. Report 0163 found no
  difference between the two.

## Acceptance (task 2)

Timed part. "Tested" drafts are those before or at the first rejection.

| Run | Accepted | Draft 1 | Draft 2 | Draft 3 | Thinking | Tool calls | Windows | Tokens / window | ms / window |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `nv-a1` (1) | 13,653 of 14,995 = 91.1% | 91.1% | - | - | 86.6% | 94.6% | 16,962 | 1.80 | 20.50 |
| `r1-a1` | 13,702 of 15,012 = 91.3% | 91.3% | - | - | 87.5% | 94.3% | 16,661 | 1.82 | 22.31 |
| `2x-a1` | 14,182 of 15,634 = 90.7% | 90.7% | - | - | 85.7% | 94.5% | 17,686 | 1.80 | 21.43 |
| `g4-a1` | 12,703 of 14,241 = **89.2%** | 89.2% | - | - | 83.6% | 92.9% | 16,210 | 1.78 | 21.28 |
| `c3r-a1` | 14,019 of 15,252 = 91.9% | 91.9% | - | - | 87.3% | 94.6% | 17,002 | 1.82 | 21.94 |
| `nv-a3` | 19,524 of 23,896 = 81.7% | 89.6% | 88.7% | 88.4% | 75.6% | 86.4% | 10,280 | 2.90 | 27.01 |
| `g4-a3` | 19,522 of 25,457 = **76.7%** | 87.1% | 84.9% | 84.6% | 68.3% | 83.3% | 11,122 | 2.76 | 27.60 |
| `nv-a1` (2) | 12,493 of 13,679 = 91.3% | 91.3% | - | - | 87.7% | 94.5% | 15,592 | 1.80 | 20.46 |

| Run | Decode tok/s | Thinking | Tool calls | Prompt | Generated |
|---|---:|---:|---:|---:|---:|
| `nv-a1` (1) | 88.59 | 84.9 | 91.9 | 420 | 30,904 |
| `r1-a1` | 82.26 | 78.7 | 84.4 | 1,279 | 30,672 |
| `2x-a1` | 84.62 | 78.9 | 88.4 | 1,404 | 32,157 |
| `g4-a1` | 84.29 | 79.6 | 87.5 | 970 | 29,164 |
| `c3r-a1` | 83.77 | 78.7 | 86.4 | 948 | 31,348 |
| `nv-a3` | 107.88 | 96.8 | 117.1 | 419 | 30,074 |
| `g4-a3` | 100.34 | 88.5 | 110.1 | 962 | 30,914 |
| `nv-a1` (2) | 88.65 | 85.0 | 92.1 | 420 | 28,374 |

**The two `nv-a1` runs agree:** 0.3 points in acceptance, 0.1% in decode.

**Differences in points**, with a 95% interval from resampling the 42 requests:

| Pair | All | Thinking | Tool calls |
|---|---|---|---|
| `nv-a1` (2) - `nv-a1` (1) | +0.3 (-1.2 to +1.3) | +1.1 (-0.7 to +2.1) | -0.1 (-1.3 to +0.8) |
| `r1-a1` - `nv-a1` (1) | +0.2 (-1.0 to +1.1) | +1.0 (-0.9 to +2.3) | -0.3 (-1.1 to +0.5) |
| `2x-a1` - `nv-a1` (1) | -0.3 (-2.9 to +1.4) | -0.9 (-3.4 to +1.2) | -0.1 (-1.2 to +0.7) |
| `2x-a1` - `r1-a1` | -0.6 (-2.7 to +0.9) | -1.8 (-4.3 to +0.6) | +0.1 (-0.5 to +0.6) |
| `c3r-a1` - `nv-a1` (1) | +0.9 (-0.5 to +2.0) | +0.7 (-1.4 to +2.2) | 0.0 (-1.2 to +1.2) |
| **`g4-a1` - `nv-a1` (1)** | **-1.9 (-3.9 to -0.6)** | -2.9 (-5.5 to -1.0) | -1.7 (-3.2 to -0.9) |
| **`g4-a1` - `r1-a1`** | **-2.1 (-3.5 to -1.1)** | -3.9 (-5.8 to -2.1) | -1.4 (-2.5 to -0.9) |
| **`g4-a1` - `c3r-a1`** | **-2.7 (-4.2 to -1.9)** | -3.6 (-4.9 to -2.2) | -1.7 (-3.1 to -1.0) |
| **`g4-a3` - `nv-a3`** | **-5.0 (-7.8 to -3.1)** | -7.3 (-10.7 to -4.2) | -3.1 (-6.4 to -1.4) |

Only the pairs with `g4` exclude zero.

**The same text in both runs.** The runs' texts part after a while, so I also compared only windows that start at the same
position while every token so far is identical. The two drafters then answer the same question.

| Pair | Windows | First draft right | Right in one run only |
|---|---:|---|---|
| `nv-a1` (2) / `nv-a1` (1) | 994 | 84.5% / 85.1% | 6 / 12 |
| `r1-a1` / `nv-a1` (1) | 382 | 80.6% / 80.6% | 6 / 6 |
| `2x-a1` / `nv-a1` (1) | 707 | 85.9% / 85.4% | 9 / 6 |
| `c3r-a1` / `r1-a1` | 736 | 84.8% / 84.8% | 13 / 13 |
| **`g4-a1` / `nv-a1` (1)** | 489 | 82.4% / 85.9% | **5 / 22** |
| **`g4-a1` / `r1-a1`** | 354 | 71.2% / 76.8% | **5 / 25** |
| **`g4-a1` / `c3r-a1`** | 453 | 74.0% / 78.6% | **5 / 26** |
| **`g4-a3` / `nv-a3`** | 281 | 75.8% / 79.4% | **3 / 13** |

So `g4`'s drafter is worse on identical text; different replies do not explain it. `c3r-a1` has the same split and
hardware as `g4-a1`, which leaves the drafter's place as the difference.

## Why the front-stage drafter is worse

**What the code does** (`aea8877ab`):
- After a checkpoint restore, `drafter_floor_after` (`mixed_split/include/strata/mixed_split/front_stage.hpp:108`) sets the
  drafter's first readable cell to the restored position. The drafter then sees only this turn's new text.
- Vanilla does not do this. After the same restore it keeps the drafter's cells and calls `mtp.kv_restore(resume)`, which
  refills a windowed drafter from its host copy (`generate.cpp:20164`). `nv`, `r1`, `2x` and `c3r` take that path.
- This is a known, logged limitation ("not kept yet"), not a slip in what the drafter receives. That fits Chat AI's
  finding that the drafter's inputs are correct.

**What the data show.** Acceptance by the amount of text since the restored position:

| Tokens since the restore | `g4-a1` / the five other one-draft runs | `g4-a3` / `nv-a3` |
|---|---|---|
| 0-499 | 88.3% / 91.3% (-3.0) | 75.3% / 81.2% (-5.8) |
| 500-999 | 88.7% / 90.4% (-1.7) | 74.3% / 80.3% (-6.1) |
| 1,000-1,999 | 84.6% / 89.6% (-5.0) | 72.8% / 79.3% (-6.6) |
| 2,000-2,999 | 90.1% / 90.7% (-0.6) | 75.6% / 82.0% (-6.4) |
| 3,000-3,999 | 91.3% / 90.9% (+0.5) | 82.1% / 84.5% (-2.5) |
| 4,000 and more | 92.0% / 93.2% (-1.2) | 80.9% / 83.2% (-2.4) |

The gap shrinks as the drafter gathers context, as this cause predicts. The bins are noisy, and different text falls into each
run's bins, so this is support and not proof. A remaining alternative is the copy of the residuals from the R9700 to the 4070.

## What it means for the 1+1 gap

- **Serial, MTP only, three drafts:** `g4-a3` decodes 7.0% behind `nv-a3`. It gets 5% fewer tokens per window and needs 2%
  longer for each. Equal acceptance would therefore recover about 5 of the 7 points.
- **MTP acceptance, report 0164 against this test:**

  | Drafts per window | Config | Report 0164 / 0162 | Here |
  |---|---|---:|---:|
  | three | `nv` | 81.8% | 81.7% |
  | three | `g4` | 71% | 76.7% |
  | one | `nv` | 88.5% | 91.1% |
  | one | `g4`, no guessed windows | 84.8% | 89.2% |
  | one | `c3r` | 83.5% | 91.9% |
  | one | `2x` (all drafts, lookup included) | 84.8% | 90.7% |

- **1+1's pipeline shows no decode gain on this slice.** `g4-a3` (serial, no lookup) reaches 100.3 tok/s; the pipelined `g4`
  of report 0164 had 98.7 and 100.3. These are different sessions on the same day, so this is a hint to test, not a finding.
- This test turned off lookup, guessed windows and the pipelined loop together. It cannot say how much of (a) each causes.

## Recommendation

1. **Let the front-stage drafter keep its context across a checkpoint restore**, as vanilla does. For `Restore` the cells below
   the restored position should still be valid, and the host already forwards `kv_restore` to the front stage; so the floor could
   stay where it was instead of moving up. `Unpark` (another conversation) needs the K/V saved with it, or the floor as now.
   I have only read this in the code; it needs checking and a test.
2. **Then repeat `g4-a3` against `nv-a3`.** If the gap closes, the cause is proven.
3. **Compare `g4` serial and pipelined in one session**, with lookup on and off.

## Events

- **None:** no non-finite logits, window failures, link errors, engine restarts, penalty fallbacks, `hogged` lines or
  memory watchdog stops.
- **Driver pauses in the timed part:** `r1-a1` two, 0.5 s in all; none elsewhere. In the warm-ups at most 2.9 s (`g4-a3`).
- **K/V streaming "OVERFLOW" lines** in the 1+1 runs (4,096 resident cells), as before. MemAvailable stayed at 4,720 MiB or
  more; swap peaked at 773 MiB.

## Limits

- One run per config (`nv-a1` two) on one slice.
- **Phases** are split by the `</think>` and `<tool_call>` tokens in the trace.
- **Not traced:** the first window of each engine request.

## Files

- **Runs:** `out/handoff-0165/replay-<run>/` (`nv-a1-1`, `nv-a1-2` for the two `nv-a1` runs); configs in `configs/`, window
  traces in `traces/*.spec`.
- **Summaries:** `acceptance.md` (all acceptance tables), `context.txt`, `summary-0165.md` (starts, speeds, cards, events),
  `replay-summary.md` (`replay_session.py summary`), `sys.md` (`system_probe.py report`).
- **Scripts (committed):** `.ai/runs/0165-configs.py`, `0165-accept.py`, `0165-context.py`; the runner and the summary are
  report 0164's. Driver: `out/handoff-0165/drive.sh`, log `drive.log`.
