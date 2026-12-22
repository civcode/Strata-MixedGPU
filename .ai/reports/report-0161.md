# Report 0161

**Status: Completed.** All runs completed: four replays with the R9700s reversed, two traced starts and two quick
benches.

**Results:**
- **The last stage's low clock follows the position, not the card.** Whichever R9700 is #2 runs at a median 2,350-2,440
  MHz while busy (68-83% of its busy time below 2,600 MHz). Whichever is #1 runs at 3,030-3,160 MHz.
- **The low clock does not lengthen the last stage's window.** The traces give the same last-stage window time in both
  orders, so #2 is not held back by its clock.
- **`07:00.0` is louder by itself.** At about the same power as #1 (172-190 W against 176-201 W for `03:00.0`), its
  fan runs 4-5 points higher on average and peaks 6-8 points higher. In report 0160, `03:00.0` as #1 peaked at 43.9-51%.
- **tok/s does not depend on the order.** Each split runs within 1.8% of its own reference pair in both orders, and
  J per token is the same (4.0-4.15).
- **Quick bench:** `c3df14-32` reads prompts faster than `c3` at every length. The advantage falls from +15% at 4K to
  +4% at 128K (report 0155's `c3d` was -9 to -10% at 64K/128K). Its decode is not measurably different (chat -6%,
  agent -4%, ranges overlap).

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. Every start used the MTP drafter (`"drafting":
  "mtp"`), on the 4070 in all but `q-c3`.
- Engines: report 0155's builds (`aea8877ab`).
- GPU time: about 42 minutes of the 55:
  - replays 7.4-7.6 min each;
  - traced starts 2.9 and 2.7 min;
  - quick benches 3.3 and 3.5 min.
- Checks: all eight after-run checks were normal and the kernel log excerpts are empty. No GPU process is left
  running.
- Input: `session-0156c`, `--start 45`, with the recorded pauses. `--limit 34` for the replays, `--limit 10` for the
  traces.
- No engine change and no build.

## Starts (task 1)

**Reversed order:** `"gpu": [1, 0]`, `"gpu_order": "as_given"`. The server logged "layer split across GPUs [1, 0]".
The mapping is as intended: `07:00.0` is R9700 #1 (CUDA0) and `03:00.0` is #2 (CUDA1, the last stage and the head).
- **PCIe probe:** CUDA1 probes 28.8 GB/s (the `03:00.0` link) and CUDA0 14.4 GB/s; in the usual order it is the
  other way round.
- **Peak VRAM per address** confirms it: 23,178 MiB on `07:00.0` with layers 14-31, as `03:00.0` had in report 0160.
- **The 4070 is `04:00.0`.**

| Run | #1 / #2 | 4070 layers, slots | #1 layers, slots of all | #2 layers (+ head), slots of all | VRAM free after load MiB: 4070 / #1 / #2 | Context | LOW |
|---|---|---|---|---|---|---:|---|
| `c3df14-32r` (both) | 07:00.0 / 03:00.0 | 0-13, 7168/7168 | 14-31, 9216/9216 | 32-47, 8192/8192 | 477 / 9,648 / 10,386 | 262,144 | no |
| `c3df14-31r` | 07:00.0 / 03:00.0 | 0-13, 7168/7168 | 14-30, 8704/8704 | 31-47, 8704/8704 | 477 / 10,898 / 9,136 | 262,144 | no |
| `c3df14-30r` | 07:00.0 / 03:00.0 | 0-13, 7168/7168 | 14-29, 8192/8192 | 30-47, 9216/9216 | 477 / 12,140 / 7,902 | 262,144 | no |
| `tr-c3df14-32`, `q-c3df14-32` | 03:00.0 / 07:00.0 | 0-13, 7168/7168 | 14-31, 9216/9216 | 32-47, 8192/8192 | 477 / 9,648 / 10,386 | 262,144 | no |
| `tr-c3df14-32r` | 07:00.0 / 03:00.0 | as `c3df14-32r` | | | | 262,144 | no |
| `q-c3` (0155's `c3`) | 03:00.0 / 07:00.0 | 0-14, 7680/7680 | 15-30, 8192/8192 | 31-47 + drafter, 8704/8704 | 1,005 / 11,682 / 7,848 | 262,144 | no |

Free VRAM is per card, so it is the same in both orders.

## Replays (task 2)

For every run: 34 requests, 0 errors, 0 prompt mismatches, 65,137 tokens read. The warm-up is 114,203 tokens
(24.4-24.8 s). Thinking and tool-call figures are tok/s from `/metrics`, with the seconds in brackets.

| Run | Wall s | Decode tok/s | Thinking | Tool calls | Overall | Drafts accepted | Prompt tok/s | Generated | GPU pauses: n, longest, total | J/token |
|---|---:|---:|---|---|---:|---:|---:|---:|---|---:|
| `c3df14-32r` (1) | 407.3 | 143.22 | 115.8 (146) | 162.3 (205) | 143.0 | 82.7% | 1,930.2 | 52,726 | 16, 0.85 s, 7.6 s | 4.01 |
| `c3df14-31r` | 410.0 | 144.31 | 112.2 (121) | 161.5 (232) | 144.6 | 83.0% | 1,952.5 | 53,538 | 12, 2.6 s, 9.9 s | 4.04 |
| `c3df14-30r` | 418.9 | 143.08 | 113.4 (147) | 163.0 (214) | 142.7 | 81.5% | 1,901.6 | 54,242 | 9, 2.2 s, 9.1 s | 4.07 |
| `c3df14-32r` (2) | 405.5 | 140.70 | 112.0 (137) | 159.3 (212) | 140.7 | 81.2% | 1,936.7 | 51,558 | 7, 3.8 s, 7.9 s | 4.15 |

**The two `c3df14-32r` runs:** decode 143.22 and 140.70 (-1.8%), prompt 1,930.2 and 1,936.7 (+0.3%). Their mean is
141.96 / 1,933.5, against report 0160's `c3df14-32` mean of 142.43 / 1,925.2 (another session).

| Split | Reversed, vs `c3df14-32r` mean: decode / prompt | Report 0160 usual order, vs its `c3df14-32` mean: decode / prompt |
|---|---|---|
| 31 | +1.7% / +1.0% (undecided) | -0.6% / -1.3% |
| 30 | +0.8% / -1.6% (undecided) | -0.8% / +1.1% |

- **Generated tokens differ by run (51,558-54,242)** under greedy sampling, as before. Wall time is therefore not
  comparable; tok/s and J per token are.
- **More GPU pauses with the R9700s reversed:** 7-16 per replay, 7.6-9.9 s in all, against 2-7 and 4.1-5.6 s in report
  0160. The pause lines do not name a card.

## Per physical card, timed part

Positions are this run's. "Clock while busy" is the median graphics clock at 50% busy or more, with the share of the
busy samples below 2,600 MHz. Report 0160's same split in the usual order is beside each run.

| Run | Card | Busy % | W avg / peak | Junction avg / peak °C | Fan % avg / peak | Fan histogram (5-point bands, share of the timed part) | Clock while busy MHz (< 2,600) |
|---|---|---:|---|---|---|---|---|
| `32r` (1) | 07:00.0 #1 | 78.8 | 188 / 317 | 81.5 / 100 | 46.7 / 57.6 | 40-45: 42%, 45-50: 37%, 50-55: 14%, 55-60: 2% | 3,156 (5%) |
| | 03:00.0 #2 | 53.2 | 135 / 313 | 67.1 / 92 | 38.6 / 43.9 | 30-35: 22%, 35-40: 26%, 40-45: 51% | 2,361 (82%) |
| `0160 32` (1) | 03:00.0 #1 | 77.9 | 191 / 338 | 81.5 / 97 | 42.8 / 46.7 | 40-45: 89%, 45-50: 6% | 3,120 (4%) |
| | 07:00.0 #2 | 53.6 | 131 / 281 | 71.5 / 99 | 35.9 / 44.7 | 25-30: 10%, 30-35: 28%, 35-40: 32%, 40-45: 26% | 2,314 (87%) |
| `31r` | 07:00.0 #1 | 76.2 | 180 / 282 | 84.1 / 98 | 47.0 / 53.7 | 40-45: 28%, 45-50: 62%, 50-55: 10% | 3,092 (8%) |
| | 03:00.0 #2 | 57.1 | 152 / 330 | 79.8 / 98 | 36.7 / 47.8 | 25-30: 11%, 30-35: 26%, 35-40: 26%, 40-45: 32%, 45-50: 3% | 2,429 (68%) |
| `0160 31` | 03:00.0 #1 | 74.8 | 181 / 328 | 83.8 / 97 | 42.6 / 46.7 | 40-45: 92%, 45-50: 5% | 3,039 (6%) |
| | 07:00.0 #2 | 57.5 | 144 / 307 | 80.3 / 101 | 38.0 / 55.7 | 30-35: 22%, 40-45: 31%, 45-50: 10%, 50-55: 6% | 2,352 (77%) |
| `30r` | 07:00.0 #1 | 74.9 | 172 / 313 | 83.1 / 99 | 45.3 / 51.8 | 40-45: 57%, 45-50: 38%, 50-55: 3% | 3,029 (9%) |
| | 03:00.0 #2 | 59.1 | 159 / 322 | 81.8 / 99 | 37.9 / 49.8 | 30-35: 19%, 35-40: 26%, 40-45: 35%, 45-50: 9% | 2,438 (68%) |
| `0160 30` | 03:00.0 #1 | 74.9 | 176 / 320 | 83.0 / 98 | 41.7 / 43.9 | 40-45: 94% | 3,008 (6%) |
| | 07:00.0 #2 | 59.8 | 150 / 295 | 81.2 / 102 | 39.3 / 55.7 | 40-45: 33%, 45-50: 13%, 50-55: 5% | 2,399 (71%) |
| `32r` (2) | 07:00.0 #1 | 78.3 | 190 / 291 | 85.7 / 101 | 50.8 / 56.9 | 45-50: 42%, 50-55: 53%, 55-60: 3% | 3,149 (5%) |
| | 03:00.0 #2 | 53.2 | 142 / 313 | 81.2 / 99 | 33.1 / 44.7 | 25-30: 26%, 30-35: 39%, 35-40: 21%, 40-45: 10% | 2,350 (83%) |
| `0160 32` (2) | 03:00.0 #1 | 78.7 | 201 / 331 | 85.3 / 96 | 45.6 / 51.0 | 40-45: 50%, 45-50: 50% | 3,133 (4%) |
| | 07:00.0 #2 | 55.1 | 137 / 280 | 79.7 / 99 | 35.2 / 48.6 | 25-30: 16%, 30-35: 31%, 35-40: 22%, 40-45: 18% | 2,318 (83%) |

**The 4070 in every run:** 47-50% busy, about 150 W average, core temperature at most 71 °C, fan peak 45-53%, 2,790-2,805
MHz.

**Power gap and J per token.** "Loudest R9700 fan peak" is the peak of whichever card it is.

| Split | #2 minus #1 W: reversed / usual (0160) | Loudest R9700 fan peak: reversed / usual | J per token: reversed / usual |
|---|---|---|---|
| 32 | -53.0, -48.1 / -60.5, -63.8 | 57.6, 56.9 (07) / 46.7, 51.0 (03) | 4.01, 4.15 / 4.09, 4.10 |
| 31 | -27.6 / -36.8 | 53.7 (07) / 55.7 (07) | 4.04 / 4.09 |
| 30 | **-12.5** / -25.3 | 51.8 (07) / 55.7 (07) | 4.07 / 4.07 |

**Whole machine:** CPU 6.0% and package 46.4-46.6 W on average in every reversed run.

**Values at each start** (snapshots taken just before each `bench_set.py` call):

| Run | 03:00.0: edge / junction / mem °C, W, fan % (RPM) | 07:00.0: edge / junction / mem °C, W, fan % (RPM) | 4070: °C, W, fan % |
|---|---|---|---|
| `32r` (1) | 31 / 31 / 32, 11, 24.7 (1,167) | 28 / 30 / 30, 13, 24.7 (1,098) | 44, 10.5, 0 |
| `31r` | 63 / 63 / 68, 18, 28.6 (1,418) | 56 / 59 / 68, 21, 45.9 (2,183) | 47, 57.5, 38 |
| `30r` | 69 / 70 / 74, 16, 28.6 (1,459) | 58 / 60 / 68, 17, 42.7 (2,045) | 46, 55.4, 41 |
| `32r` (2) | 68 / 69 / 75, 15, 31.8 (1,609) | 57 / 60 / 68, 16, 37.6 (1,748) | 47, 56.5, 39 |
| `tr-c3df14-32` | 72 / 73 / 78, 15, 29.8 (1,503) | 57 / 60 / 68, 17, 47.8 (2,272) | 46, 57.3, 42 |

Snapshots of the later starts (`tr-c3df14-32r`, `q-*`) are in `out/handoff-0161/start-snapshots.jsonl`.

## Card or position

- **The low clock follows the position.** In both orders, #2 runs at 2,314-2,438 MHz while busy, with 68-87% of its
  busy samples below 2,600 MHz, and #1 at 3,008-3,156 MHz. Whichever card is the last stage is about 53-60% busy and
  sits at the lower clock level.
- **The traces show the low clock does not lengthen #2's window.** These are medians in ms from
  `.ai/runs/0152-tokens.py`, which was used unchanged:

  | Median ms | Usual (`03` #1, `07` #2) | Reversed (`07` #1, `03` #2) |
  |---|---:|---:|
  | Last-stage launch to the next last-stage launch | 7.54 | 7.37 |
  | Last stage's window, fresh / speculative | 7.31 / 6.95 | 7.16 / 6.87 |
  | R9700 #1, fresh window launch to done | 10.70 | 10.63 |
  | R9700 #1, speculative (on the path) | 6.99 | 6.91 |
  | Verdict to the next last-stage launch | 0.12 | 0.11 |
  | Last stage of A to its verdict | 7.16 | 7.03 |
  | Clock while busy, #1 / #2 MHz | 3,093 / 2,306 | 3,132 / 2,363 |
  | Busy below 2,600 MHz, #1 / #2 | 10% / 83% | 14% / 76% |

  Both cards give the last stage the same window time at the low clock: the stage's load sets the clock and the clock
  does not set its time. That #2 is not limited by its clock is an inference from these timings; the project does not
  change the cards' power settings to test it.
- **The fan follows the card.**
  - As #1 at about the same power (172-190 W against `03:00.0`'s 176-201 W), `07:00.0` runs its fan 45.3-50.8% on
    average with peaks of 51.8-57.6%. `03:00.0` as #1 runs 41.7-45.6% with peaks of 43.9-51.0%. That is about 4-5
    points more on average and 6-8 more at peak.
  - As #2 (131-159 W) the two are close on average (`03:00.0` 33.1-38.6%, `07:00.0` 35.2-39.3%), but `07:00.0` peaks
    higher with splits 31 and 30 (55.7% against 47.8-49.8%).
  - So the louder fan is `07:00.0` itself (its place in the case, its cooler or its fan curve), and it is loudest when
    it carries the larger stage.
- **The quietest setup puts `07:00.0` on the smaller load:** the usual order with split 32 (loudest peak 46.7-51.0%).
  The most even power is the reversed order with split 30 (-12.5 W, loudest peak 51.8%). Neither costs measurable
  tok/s.

## Quick benches (task 4)

Each is one call of `--long 64k,128k --think` with 3 runs. Both had 0 failed requests and no restart. Prompt figures
are tok/s, median (range).

| Length | `c3df14-32` | `c3` | `c3df14-32` vs `c3` | Drafts accepted: `c3df14-32` / `c3` |
|---|---|---|---:|---|
| 4K | 2,927.5 (2,657.5-2,929.6) | 2,535.8 (2,295.7-2,553.3) | +15.4% | 83% / 83% |
| 16K | 4,495.6 (4,400.8-4,593.4) | 3,947.6 (3,905.2-3,973.6) | +13.9% | 88% / 88% |
| 32K | 5,066.0 (5,006.9-5,092.6) | 4,569.2 (4,555.1-4,627.2) | +10.9% | 91% / 91% |
| 64K | 5,495.9 (5,487.7-5,505.8) | 5,099.6 (5,096.3-5,209.7) | +7.8% | 91% / 91% |
| 128K | 5,501.7 (5,483.8-5,542.4) | 5,286.0 (4,916.2-5,376.2) | +4.1% | 88% / 86% |
| Chat decode | 111.6 (106.4-138.5) | 118.7 (103.9-139.3) | -6.0% (overlap) | 70% / 71% |
| Agent decode | 120.3 (97.7-129.2) | 125.0 (74.6-146.7) | -3.8% (overlap) | |

- **Prompt ranges are apart at every length** except 128K, where they overlap.
- **The long-prompt loss of report 0155's `c3d`** (6,881 of 7,680 experts on the 4070, -9 to -10% at 64K/128K) is
  gone with 14 front layers and all their experts.
- **Card power over each whole quick bench** (busy %, average / peak W, fan peak):

  | Card | `c3df14-32` | `c3` |
  |---|---|---|
  | `03:00.0` | 54%, 162/378 W, 48% | 45%, 137/387 W, 45% |
  | `07:00.0` | 49%, 136/341 W, 55% | 53%, 148/330 W, 51% |
  | 4070 | 53%, 144/237 W | 51%, 138/237 W |

## Events

- **None:** no non-finite logits, window failures or front-link errors, no engine restarts, no LOW warnings, no
  `hogged` lines and no warm-up errors in any start.
- **Penalty fallbacks:** none in the replays and traces (greedy, no penalties). One serial-decode notice per quick
  bench (a request with repetition penalties), as in reports 0152-0155.
- **GPU pauses:** replays as in the table above; traces 6 each; quick benches 8 (`c3df14-32`) and 11 (`c3`).

## Files

- **Runs:** `out/handoff-0161/replay-<run>/`, `quick-q-<run>/`.
- **Traces:** `traces/*.trace`, analysis in `trace-analysis.txt`.
- **Summaries:** `summary-0161.md` (all tables, with report 0160 beside), `quick-summary.md`, `replay-summary.md`
  (`replay_session.py summary`), `sys.md` (`system_probe.py report`, all eight starts).
- **Start snapshots:** `start-snapshots.jsonl`.
- **Driver:** `drive.sh`, `all.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0161-configs.py`, `0161-runner.py`, `0161-snap.py`, `0161-summary.py`.
