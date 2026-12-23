# Report 0166

**Status: Completed.** The build with its tests, the nine replays and the two quick benches all ran as planned.

**Results** (`session-0156a` late, one run per config, `nv` two; within about 3% is undecided):

- **The cause is proven.** With the fix, `g4-a3-new` accepts 81.0% of the MTP drafts, against 76.7% before and 81.7% on the
  4070 alone. The remaining -0.7 points are inside the noise.
- **The fix brings no measurable decode gain in normal operation.** Acceptance rises by 2.9 points on 1+1 and 3.6 on 1+2;
  decode changes by -0.7% and +2.1%, both undecided.
- **The 1+1 gap stays:** `g4-new` 99.4 tok/s against 107.6 for the 4070 alone (**-7.7%**; `g4-old` -7.0%), at 2.3 times the
  prompt speed.
- **1+1's pipeline does not pay:** +0.4% decode against the serial loop, for 48 W more on the 4070 and more CPU work.
- **16 GB like for like: 1+1 is clearly ahead of one R9700.** Replay: decode +15.8%, prompts +14.0%. Quick bench: prompts
  +15 to +22%, except 16K (-1.2%, on par).
- **New: part of the gain is lost to slower drafting.** With its context the front drafter needs 3.8 ms per window instead
  of 3.0; the 4070 alone needs 2.7.

`HSA_ENABLE_SDMA=0` was set in every config and environment, and all 11 starts reported the MTP. GPU time: 79.9 of the 110
minutes. All after-run checks were normal, the kernel excerpts are empty, and no GPU process is left running.

## Build (task 1)

- **Source:** `feat/pipelined-1plus1` at `49c8d50c2`, cloned to `out/handoff-0166/src`, with report 0155's script and flags.
  Both backends built with warnings only.
- **CPU tests:** 2/2 on each backend. **`check_off_is_vanilla.py`:** 13 of 13 files.
- **Fixes:** none needed; no commit on the feature branch.

## Starts (task 2)

| Config | Engine | Drafter | 4070 slots | R9700 slots | VRAM free, MiB (4070 / R9700) | Resident K/V cells | Prompt chunk |
|---|---|---|---|---|---|---:|---:|
| `nv` (both) | new | 4070 | 5,499 of 24,576 | - | 295 / - | 32,768 | 16,384 |
| `g4-old`, `g4-new` | old, new | 4070 | 7,658 of 7,680 | 6,427 of 16,896 | 557 / 16,782 | 4,096 | 16,384 |
| `g4-new-serial` | new | 4070 | 7,680 of 7,680 | 6,519 of 16,896 | 679 / 16,694 | 4,096 | 16,384 |
| `g4-a3-new` | new | 4070 | 7,680 of 7,680 | 6,519 of 16,896 | 695 / 16,706 | 4,096 | 16,384 |
| `c3df-old`, `c3df-new` | old, new | 4070 | 7,168 of 7,168 | 9,216 of 9,216; 8,192 of 8,192 | 477 / 9,648; 10,386 | 0 (all on the cards) | 8,192 |
| `r1-16` | new | R9700 | - | 5,462 of 24,576 | - / 16,696 | 4,096 | 16,384 |

- **Context:** 262,144 everywhere. **Low-VRAM warning:** only `nv` (171 MiB), as before.
- **`g4` and `r1-16` leave the same amount unused:** 16,782 and 16,696 MiB. Their R9700 peaked at 16,051 and 16,209 MiB.
- **The "drafter's K/V is not kept" line:** in `g4-old` and `c3df-old`, in none of the new runs, as expected.

## Replays (task 3)

Every replay: 42 requests, 0 errors, 0 prompt mismatches, 53,937 tokens read, after the 175,708-token warm-up. Tok/s; phase
seconds in brackets.

| Run | Decode | Thinking | Tool calls | Prompt (median) | Reading, s | Wall, s | Generated |
|---|---:|---|---|---:|---:|---:|---:|
| `nv` (1) | 107.72 | 96.0 (109) | 117.3 (137) | 421 (292) | 128.2 | 424.2 | 28,714 |
| `g4-old` | 100.10 | 80.9 (132) | 115.6 (148) | 965 (738) | 55.9 | 386.0 | 30,146 |
| `g4-new` | 99.35 | 83.4 (170) | 116.6 (135) | 964 (698) | 56.0 | 410.2 | 32,277 |
| `g4-new-serial` | 99.00 | 90.0 (125) | 109.5 (82) | 962 (733) | 56.1 | 313.4 | 22,620 |
| `g4-a3-new` | 101.58 | 89.0 (116) | 110.2 (149) | 958 (708) | 56.3 | 371.3 | 29,059 |
| `c3df-old` | 133.59 | 111.7 (97) | 151.6 (102) | 1,662 (1,268) | 32.5 | 281.1 | 29,384 |
| `c3df-new` | 136.43 | 114.9 (90) | 152.9 (98) | 1,645 (1,261) | 32.8 | 269.8 | 28,429 |
| `r1-16` | 85.77 | 75.4 (158) | 94.0 (175) | 845 (601) | 63.8 | 446.1 | 30,262 |
| `nv` (2) | 107.44 | 97.6 (116) | 117.3 (118) | 423 (297) | 127.6 | 411.0 | 27,311 |

**The two `nv` runs differ by 0.3%** in decode, 0.5% in prompt speed and 0.2 points in MTP acceptance: no drift.
Wall times also depend on how much each run generated.

| Run | MTP drafts accepted | Lookup drafts accepted | Tokens per window | ms per window |
|---|---|---|---:|---:|
| `nv` (1) | 82.1% of 22,226 | 67.9% of 660 | 2.91 | 27.27 |
| `g4-old` | 71.2% of 23,542 | 65.4% of 3,050 | 2.68 | 26.95 |
| `g4-new` | 74.0% of 25,463 | 61.5% of 2,097 | 2.69 | 27.30 |
| `g4-new-serial` | 79.2% of 16,648 | 67.1% of 1,756 | 2.78 | 28.39 |
| `g4-a3-new` | 81.0% of 23,214 | - | 2.88 | 28.60 |
| `c3df-old` | 82.4% of 13,901 | 70.2% of 2,649 | 1.84 | 13.88 |
| `c3df-new` | 86.0% of 13,809 | 71.5% of 1,120 | 1.82 | 13.40 |
| `r1-16` | 79.3% of 23,147 | 75.7% of 1,375 | 2.84 | 33.39 |
| `nv` (2) | 81.9% of 20,883 | 72.3% of 862 | 2.90 | 27.16 |

**Gate and guessed windows** (pipelined runs):

| Run | Windows | B launched | B held | B thrown away | B below theta | Fresh chains: drafted on for B / stopped at A's drafts |
|---|---:|---:|---:|---:|---:|---|
| `g4-old` | 11,175 | 6,474 | 3,794 (59%) | 2,680 (41%) | 4,303 | 6,227 / 1,100 |
| `g4-new` | 11,900 | 6,889 | 4,303 (62%) | 2,586 (38%) | 4,574 | 6,627 / 915 |
| `c3df-old` | 15,850 | 14,041 | 9,700 (69%) | 4,341 (31%) | 1,755 | 5,424 / 672 |
| `c3df-new` | 15,552 | 14,052 | 10,468 (74%) | 3,584 (26%) | 1,447 | 4,740 / 291 |

**Machine and cards.** Cards: busy %, average W, average fan %. Energy counts all cards plus the CPU package.

| Run | 4070 | R9700 `03:00.0` | R9700 `07:00.0` | CPU % | CPU W | J per token | MemAvailable min, MiB |
|---|---|---|---|---:|---:|---:|---:|
| `nv` (1) | 93.3, 156, 41.5 | idle | idle | 38.9 | 100.5 | 4.15 | 7,247 |
| `g4-old` | 39.5, 118, 31.9 | 80.2, 191, 42.5 | idle | 57.8 | 98.7 | 5.39 | 5,784 |
| `g4-new` | 42.5, 129, 33.9 | 79.9, 190, 43.2 | idle | 58.4 | 100.2 | 5.49 | 4,689 |
| `g4-new-serial` | 26.2, 81, 30.0 | 75.8, 184, 42.4 | idle | 40.3 | 90.4 | 5.10 | 4,686 |
| `g4-a3-new` | 27.7, 82, 30.0 | 77.8, 191, 42.6 | idle | 41.9 | 91.9 | 4.82 | 4,658 |
| `c3df-old` | 43.1, 134, 36.5 | 69.7, 172, 40.1 | 47.6, 117, 32.4 | 5.3 | 42.6 | 4.45 | 46,371 |
| `c3df-new` | 44.1, 139, 37.5 | 67.9, 170, 40.9 | 48.6, 120, 32.6 | 5.4 | 43.4 | 4.49 | 46,370 |
| `r1-16` | idle | 88.2, 231, 52.8 | idle | 42.9 | 104.4 | 5.29 | 9,060 |
| `nv` (2) | 92.8, 155, 42.0 | idle | idle | 38.5 | 98.1 | 4.18 | 7,470 |

## Is the cause proven? Yes

MTP the only draft source, serial loop, three drafts. The two old-engine runs are report 0165's.

| Run | Accepted | Draft 1 | Draft 2 | Draft 3 | Thinking | Tool calls |
|---|---|---:|---:|---:|---:|---:|
| `nv-a3` (0165) | 81.7% | 89.6% | 88.7% | 88.4% | 75.6% | 86.4% |
| `g4-a3` (0165) | 76.7% | 87.1% | 84.9% | 84.6% | 68.3% | 83.3% |
| **`g4-a3-new`** | **81.0%** | 89.2% | 88.4% | 88.2% | 73.5% | 86.4% |

Differences in points, with a 95% interval from resampling the 42 requests:

| Pair | All | Thinking | Tool calls |
|---|---|---|---|
| `g4-a3-new` - `g4-a3` | **+4.3 (+2.3 to +6.1)** | +5.2 (+2.7 to +7.9) | +3.1 (+1.8 to +5.5) |
| `g4-a3-new` - `nv-a3` | -0.7 (-3.1 to +0.6) | -2.1 (-4.6 to +0.7) | 0.0 (-2.1 to +1.4) |
| `g4-a3` - `nv-a3` | -5.0 (-7.8 to -3.1) | -7.3 (-10.7 to -4.2) | -3.1 (-6.4 to -1.4) |

Accepted, by tokens since the restored position (41 restores in each run):

| Tokens since the restore | `nv-a3` | `g4-a3` | `g4-a3-new` | New - old | New - `nv-a3` |
|---|---:|---:|---:|---:|---:|
| 0-499 | 81.2% | 75.3% | 82.6% | +7.2 | +1.4 |
| 500-999 | 80.3% | 74.3% | 76.9% | +2.6 | -3.4 |
| 1,000-1,999 | 79.3% | 72.8% | 78.8% | +6.0 | -0.6 |
| 2,000-2,999 | 82.0% | 75.6% | 80.7% | +5.1 | -1.3 |
| 3,000-3,999 | 84.5% | 82.1% | 87.9% | +5.8 | +3.3 |
| 4,000 and more | 83.2% | 80.9% | 83.5% | +2.6 | +0.2 |

- The steady deficit after a restore is gone; what is left has no direction.
- **One small doubt:** on identical text (207 windows) the first draft was right only in `nv-a3` 8 times and only in
  `g4-a3-new` twice (before the fix 13 and 3). That is too few windows to call a remaining defect.

## What the fix gives in normal operation

| Pair | Decode | Thinking | Tool calls | MTP acceptance | Tokens per window | ms per window |
|---|---:|---:|---:|---:|---:|---:|
| `g4-new` vs `g4-old` | -0.7% (undecided) | +3.1% | +0.9% | +2.9 points | +0.5% | +1.3% |
| `c3df-new` vs `c3df-old` | +2.1% (undecided) | +2.9% | +0.8% | +3.6 points | -1.4% | -3.5% |
| `g4-old` vs `nv` mean | -7.0% | -16.4% | -1.4% | -10.8 points | -7.7% | -1.0% |
| **`g4-new` vs `nv` mean** | **-7.7%** | -13.8% | -0.6% | -7.9 points | -7.3% | +0.3% |

- The acceptance gains look real: `g4` on the old engine had 70.6%, 71.2% and 71.3% in three runs, now 74.0%.
- On 1+2 more guesses hold (74% instead of 69%), which shortens the average window. Fewer windows came from lookup, whose
  drafts are longer, so tokens per window did not rise.

## Where the rest of the 1+1 gap is

**Time per serial window**, ms, from the engine's decode timing (`.ai/runs/0166-window-time.py`):

| Run | Total | Verify | Drafting | Waiting for expert swaps ("adapt wait") | Tokens per window |
|---|---:|---:|---:|---:|---:|
| `nv` (1) / (2) | 27.27 / 27.16 | 24.18 / 24.08 | 2.72 / 2.70 | 0.36 / 0.37 | 2.91 / 2.90 |
| `nv-a3` (0165) | 26.98 | 23.88 | 2.72 | 0.36 | 2.89 |
| `g4-a3` (0165) | 27.57 | 23.15 | 3.04 | 1.20 | 2.75 |
| `g4-a3-new` | 28.60 | 23.30 | **3.83** | 1.31 | 2.88 |
| `g4-new-serial` | 28.39 | 23.27 | **3.74** | 1.23 | 2.78 |

- **The fix costs time:** +0.8 ms of drafting per window, of +1.0 ms in all. That is 3.7% on the window against 4.5% more
  tokens, so little is left. The comparison spans two sessions, but `nv` was stable across them.
- **Against the 4070 alone,** serial 1+1 verifies faster (-0.9 ms) but loses 1.0 ms in drafting and 0.9 ms waiting for swaps.
- **Why the same drafter on the same card is 1.0 ms slower in 1+1 is not known.** The extra time appeared when it got its
  context back, which points to its attention over the restored cells. Differences from `nv` to look at: the front stage
  uses the cell-floor variant of the attention window, the link round trip per draft call, and a 4070 that is mostly idle.
- **In the pipelined loop acceptance is still lower** than in the serial one: 74.0% against 79.2%, with the same engine and settings.

## Does the pipeline pay in 1+1? No

| `g4-new` vs `g4-new-serial` | |
|---|---|
| Decode | +0.4% (undecided) |
| Thinking / tool calls | -7.3% / +6.5% |
| Prompt | +0.2% |
| Tokens per window / ms per window | -3.3% / -3.8% |
| Energy per token | 5.49 against 5.10 J |
| CPU / 4070 | 58% against 40% / 129 against 81 W |

The shorter windows and the lower acceptance cancel out. `g4-new-serial` generated less (22,620 tokens), with a larger share
of thinking; weighting both runs to the same mix does not change the result.

## 16 GB like for like: 1+1 against one R9700

| Replay | `g4-new` | `r1-16` | Difference |
|---|---:|---:|---:|
| Decode, tok/s | 99.35 | 85.77 | **+15.8%** |
| Thinking / tool calls | 83.4 / 116.6 | 75.4 / 94.0 | +10.7% / +24.1% |
| Prompt, tok/s | 964 | 845 | **+14.0%** |
| Seconds spent reading | 56.0 | 63.8 | -12.3% |

Quick bench (`--long 64k,128k --think`, 3 runs from one start each), tok/s, median (range), beside report 0119's pair:

| | `g4-new` | `r1-16` | Difference | Ranges overlap | Report 0119 |
|---|---|---|---:|---|---:|
| 4K | 1,806 (1,796-1,815) | 1,479 (1,471-1,480) | **+22.1%** | no | +10.1% |
| 16K | 2,752 (2,722-2,764) | 2,786 (2,751-2,786) | -1.2% | yes | -5.8% |
| 32K | 3,134 (3,056-3,204) | 2,723 (2,706-2,744) | **+15.1%** | no | +13.4% |
| 64K | 3,291 (3,289-3,316) | 2,793 (2,762-2,799) | **+17.8%** | no | +13.1% |
| 128K | 3,203 (3,200-3,241) | 2,758 (2,752-2,758) | **+16.2%** | no | +11.4% |
| Chat decode (n=9) | 100.2 (88.9-117.2) | 82.5 (76.1-90.0) | +21.5% | yes | (+12.3%) |
| Agent decode (n=15) | 101.4 (73.4-123.9) | 82.9 (67.5-116.6) | +22.3% | yes | (+5.7%) |

- `r1-16` reads at the speed report 0119 measured (within about 2%); the 1+1 side got faster since.
- Report 0119's decode figures ran without `--think` and are not comparable; its differences are in brackets.
- This meets the main line's 10% bar in the replay for decode and prompts, and in the quick bench at every length but 16K.
- `r1-16` still beats the 4070 alone at prompts (+100%), but not in decode (-20.3%).

## Recommendation

1. **Take the fix into the main line.** It restores vanilla's behaviour and raises acceptance on 1+1 and 1+2; I saw no regression.
2. **Keep the serial loop as the 1+1 default.** It is as fast as the pipeline and uses less CPU and power.
3. **Look at the front drafter's time next** (3.8 against 2.7 ms), then the swap wait (1.2 against 0.4 ms). Bringing both to the
   4070's own values would shorten the serial window by about 1.9 ms of 28.4 (7%), roughly the size of the gap.

## Events

- **None in any run:** non-finite logits, window failures, link errors, engine restarts, memory watchdog stops.
- **Penalty fallback:** none in the replays; one notice in the `g4-new` quick bench (a request with repetition penalties
  decodes serially).
- **Driver pauses, timed part:** `g4-old` seven (2.1 s), `c3df-old` five (1.2 s), `c3df-new` three (3.5 s), the others none. In
  the warm-ups at most 2.5 s.
- **Driver pauses in the quick benches:** `r1-16` five (1.8 s in all), `g4-new` fourteen. One of `g4-new`'s was long: logged as
  13.7 s, it delayed the first reply of the third agent session to 5.8 s (0.9 and 1.2 s in the other two). That request is in
  neither the prompt nor the agent-decode figures above; the others cost at most 0.65 s each. 1+1 at 16 GB leaves little RAM free.
- **K/V streaming "OVERFLOW" lines** in every run with 4,096 resident cells, `r1-16` included.
- **Swap** peaked at 1.9 GB in `g4-old` and the `g4-new` quick bench, 0.6-0.7 GB elsewhere. `g4-old`'s decode still agrees with
  report 0164's two runs. The lowest MemAvailable was 3,721 MiB (`g4-new` quick bench).

## Limits

- One run per config on one slice, whose absolute rates are low. `r1-16` simulates a 16 GB card with a memory reservation.
- Phase speeds depend on the text, which differs between runs.

## Files

- **Runs:** `out/handoff-0166/replay-<run>/` (`nv-1`, `nv-2` for the two `nv` runs) and `quick-{g4-new,r1-16}/`; configs in `configs/`.
- **Summaries:** `summary-0166.md` (starts, cards, events, memory, start temperatures), `compare.md`, `acceptance.md`,
  `context.txt`, `window-time.md`, `replay-summary.md` (`replay_session.py summary`), `sys.md` (`system_probe.py report`).
- **Scripts (committed):** new `.ai/runs/0166-configs.py`, `0166-compare.py`, `0166-window-time.py`; `0157-runner.py` can now also run
  the quick bench, and `0165-accept.py` / `0165-context.py` know `g4-a3-new`. Driver: `out/handoff-0166/drive.sh`, log `drive.log`.
