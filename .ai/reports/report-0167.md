# Report 0167

**Status: Completed.** The clock table, the four traced starts and both breakdowns. No engine change, no build.

**Both extra costs of serial 1+1 have one cause: the expert-swap copies into the R9700.**

- **The drafter on the 4070 is not slower.** A draft round takes 2.78 ms there and 2.80 ms on the 4070 alone.
- **The extra 1.2 ms of "drafting" is the row copy off the R9700.** It takes 0.05 ms by itself, but in this engine it starts just
  after the swap copies and waits behind them. With `--adapt-async 1` it drops from 1.21 to 0.06 ms.
- **What is left of the swap copies then shows as the swap wait** (1.27 ms, plus 0.13 ms joining the swap thread).
- **Together the swaps hold up serial 1+1 by about 2.6 ms per window, against 0.5 ms on the 4070 alone.** The difference of 2.0 ms is
  the 1.9 ms report 0166 found. The 4070 alone copies its swaps while the next window runs; the R9700 does not.
- **`--adapt-async 1` is accepted in 1+1 but does not remove the cost.** It moves it: 0.8 ms less waiting, 0.9 ms more in the window.
- **Clocks and link are not the cause.** The link costs 0.03 ms; the 4070 runs 5% lower clocks, with no effect on the round as a whole.

`HSA_ENABLE_SDMA=0` was set in every config and environment; all four starts reported the MTP. GPU time: 13.8 of 25 minutes. The
after-run checks were normal, the kernel excerpts are empty, and no GPU process is left running.

## The 4070's clocks (task 1)

Timed part of report 0166's replays, 4 samples a second.

| Run | Busy, average | Graphics clock while busy: median / 10th percentile | Memory clock | Held down by |
|---|---:|---|---|---|
| `nv-1` | 93.3% | 2,790 / 2,790 MHz | 10,251 MHz | nothing in 99.5% of samples, power cap 0.5% |
| `g4-new-serial` | 26.2% | **2,640 / 2,640 MHz** | 10,251 MHz | nothing 99.8%, power cap 0.2% |
| `g4-new` (pipelined) | 42.5% | 2,805 / 2,790 MHz | 10,251 MHz | nothing 99.9%, power cap 0.1% |

- Serial 1+1 runs the 4070 5.4% slower, without a throttle reason: the lighter load alone gives the lower clock.
- The four traced runs show the same: 2,805 MHz for `nv-t`, 2,640 MHz for the three 1+1 runs.

## The runs (task 2)

First 15 requests of `session-0156a` late, warm-up first, all four timers on. Every run: 15 requests, 0 errors, 0 prompt
mismatches, 16,076 tokens read. Slots, free VRAM and context are those of report 0166's sources.

| Per window | `nv-t` | `g4s-t` | `g4s-old-t` | `g4s-async-t` |
|---|---:|---:|---:|---:|
| Decode, tok/s | 104.6 | 101.2 | 100.9 | 102.3 |
| Windows | 2,539 | 2,643 | 2,346 | 2,327 |
| Window size / tokens produced | 3.42 / 2.98 | 3.39 / 2.91 | 3.45 / 2.85 | 3.46 / 2.96 |
| **Total, ms** | **28.74** | **29.10** | **28.61** | **29.23** |
| Verify | 25.40 | 23.59 | 23.85 | 24.51 |
| Drafting | 2.79 | 4.01 | 3.26 | 2.86 |
| Swap wait before the window | 0.52 | 1.27 | 1.28 | 1.80 |
| Joining the swap thread | 0.00 | 0.13 | 0.13 | 0.00 |
| Commit | 0.02 | 0.09 | 0.09 | 0.06 |

## Where the drafting milliseconds are (task 3)

ms per draft round. The parts add up to the drafting time above within 0.02 ms (a few windows draft nothing).

| Part | `nv-t` | `g4s-t` | `g4s-old-t` | `g4s-async-t` |
|---|---:|---:|---:|---:|
| 4070: round graph (first draft) | 1.259 | 1.074 | 0.781 | 1.072 |
| 4070: step graphs (further drafts) | 1.517 | 1.636 | 1.189 | 1.653 |
| Gaps between graphs | 0.005 | 0.003 | 0.003 | 0.003 |
| Rest of the draft call (staging, launches, sync) | 0.019 | 0.063 | 0.046 | 0.044 |
| **Draft call on the 4070** | **2.800** | **2.776** | **2.019** | **2.772** |
| Front process around it | - | 0.012 | 0.000 | 0.022 |
| Link, both ways, with the wake-up | - | 0.029 | 0.036 | 0.033 |
| **Row copy off the R9700** | - | **1.207** | **1.217** | **0.055** |
| Sum | 2.800 | 4.024 | 3.272 | 2.882 |
| Steps per round | 1.67 | 1.63 | 1.65 | 1.64 |
| 4070 time per step | 0.908 | 1.004 | 0.721 | 1.008 |

- **The amount of work is the same:** at 1.67 steps `g4s-t`'s graphs would take 2.75 ms, against `nv-t`'s 2.78. Rows per round follow
  the tokens produced per window (2.98 and 2.91).
- **The row copy waits for swaps.** Per request it follows the number of swaps (r = 0.83), and the fitted line gives 0.01 ms
  at zero swaps. In the code the swap thread starts right after the verify, before the row copy, on the same card.
- **What the context fix cost** is all in the attention: 0.10 ms per graph before, 0.37 after, so 0.76 ms per round. That is the
  normal price of a drafter that sees its context; the 4070 alone pays it too.

**GPU time per section**, ms per step graph (sections under 0.02 ms in "other"; the round graph shows the same pattern):

| Section | `nv-t` | `g4s-t` | `g4s-old-t` |
|---|---:|---:|---:|
| Attention | 0.287 | **0.370** | 0.110 |
| Draft head | 0.300 | 0.299 | 0.299 |
| Query norm and rope | 0.057 | 0.057 | 0.057 |
| Experts | 0.048 | 0.049 | 0.043 |
| Reads of the hyper-connection (three) | 0.088 | 0.096 | 0.086 |
| Gate and output projection | 0.030 | 0.037 | 0.031 |
| Embedding | 0.022 | 0.022 | 0.021 |
| Other | 0.067 | 0.069 | 0.066 |
| **Total** | **0.899** | **0.999** | **0.714** |

- **The steps are 11% slower in 1+1, and the clock does not explain it.** The clock ratio is 1.06, but the attention takes 1.29 times
  as long and the head exactly the same. I do not know why. It costs about 0.26 ms per round.
- **It does not show in the total,** because `nv-t`'s round graph starts about 0.3 ms late (1.259 ms from event to event, 0.963 inside
  the graph). The likely reason is other work still on that card; I did not trace it.

## Where the swap wait is (task 4)

| | `nv-t` | `g4s-t` | `g4s-old-t` | `g4s-async-t` |
|---|---|---|---|---|
| Swap mode | asynchronous, chosen by the engine during the session | blocking | blocking | asynchronous (`--adapt-async 1`) |
| Swaps per window | 22.5 | 19.2 | 19.4 | 19.1 |
| Swap wait, ms per window | 0.52 | 1.27 | 1.28 | 1.80 |
| **All waiting for swaps** (wait, join, row copy above 0.055) | **0.52** | **2.56** | **2.58** | **1.80** |
| The same per swapped expert | 0.02 | 0.13 | 0.13 | 0.09 |

- **Settings:** no config sets `--adapt-every` or `--adapt-swaps`, so all use the defaults: a round every 4 windows, up to 96 swaps.
  Overlap is off and the lag is 1 in all.
- **Which card:** only the R9700's experts are swapped in 1+1. The 4070 holds all 7,680 experts of its layers.
- **Why the modes differ:** the engine tries the asynchronous mode by itself only in CUDA builds; on HIP it must be asked for. That helps
  the 4070 alone a great deal: its link manages 6.7 GB/s, so a round takes over 20 ms, hidden under the next window.
- **The R9700's swap copies are slow.** A round of 77 experts (128 MiB) keeps the next window waiting until about 13 ms after the
  commit, or 0.17 ms per expert. That is about 10 GB/s, on a link the engine measures at 28.8 GB/s.
- **One R9700 alone has the same problem:** report 0166's `r1-16` gives 9.5 GB/s and waits 3.6 ms per window. So it belongs to
  the R9700's swap copies, not to the split.
- **Likely reason:** many single copies of 1.7 MiB, made by the GPU's shaders because SDMA is off. Not proven. SDMA stays off (first rule).

**What `--adapt-async 1` does** against `g4s-t`: the row copy is free again (-1.15 ms), the swap wait grows (+0.53), verify grows (+0.92),
and the window takes 0.13 ms longer. Per token that is 9.88 against 9.98 ms (-1%, undecided). A small part of the
longer verify comes from slightly larger windows (3.46 against 3.39 tokens). The rest fits copies that compete with the window for the R9700:
its own window time rises by 0.84 ms.

## What this suggests

No row here has been measured yet. The first three are settings that already exist in vanilla.

| Option | What it targets | Expectation |
|---|---|---|
| `STRATA_HIP_ADAPT_KERNEL_COPY=1` | Copies swaps with one kernel each instead of the runtime's copy | The most direct test of the slow copies; works with SDMA off |
| `--adapt-swaps 48`, or `--adapt-every 8` | Half the swap traffic | About half the wait, for a somewhat lower expert hit rate (now 92%) |
| `STRATA_ADAPT_OVERLAP=1` | The window starts at once and waits per layer | Allowed in serial 1+1; may compete with the window as the asynchronous mode does |
| Engine: copy the rows before the swap thread starts | The 1.15 ms in "drafting" | **Little on its own:** the next window still waits for the same swap copies, so the time would move into the swap wait |

- **The upper limit:** removing all waiting for swaps would save about 2.5 of 29.1 ms per window (9%). At the 4070 alone's level it would be
  2.0 ms (7%), about the size of the 1+1 decode gap (7.7%).
- **One R9700 alone would gain too,** so this may not improve 1+1's lead at 16 GB.
- **My recommendation:** one replay each of `g4-new-serial` with the first two options, then the better one on `r1-16`.
- **Leave the drafter as it is.** Its remaining attention difference (0.26 ms) is smaller and unexplained.

## Events

- **None:** non-finite logits, window failures, link errors, engine restarts, penalty fallbacks, memory watchdog stops.
- **Driver pauses:** none in the timed parts; in the warm-ups up to 4.8 s in all (`g4s-t`).
- **K/V streaming "OVERFLOW" lines** in the 1+1 runs, as before. MemAvailable stayed at 5,232 MiB or more; swap peaked at 642 MiB.

## Limits

- One start per config and 15 requests: good for where the time goes, not for ranking configs. The timers add a little time themselves.
- The draft timer prints every 300 rounds, so the last rounds of each run (up to 299) are missing from its rows.
- The swap round's 13 ms is derived, not timed: it assumes the window starts when the last copy lands. It is an upper limit for the copies.

## Files

- **Runs:** `out/handoff-0167/replay-<run>/`; configs in `configs/`; driver `drive.sh`, log `drive.log`.
- **Tables:** `clocks.md`, `breakdown.md`, `swaps.md`, `summary-0167.md`.
- **Scripts (committed):** `.ai/runs/0167-configs.py`, `0167-clocks.py`, `0167-breakdown.py`, `0167-swaps.py`.
