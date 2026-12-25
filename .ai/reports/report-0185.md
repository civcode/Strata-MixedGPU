# Report 0185

## Verdict

**Yes: the replay with pi's own answer limit and sampling behaves like the live session. All four criteria hold on the median of the three sessions.**

| criterion | session 1 / 2 / 3 | median | limit | holds |
|---|---|---:|---:|---|
| share of thinking | +13.3 / -5.7 / -1.4 points | -1.4 points | 5 points | yes |
| thinking tok/s | +0.4 / +1.1 / -2.3% | +0.4% | 5% | yes |
| tool calls tok/s | -0.6 / -0.3 / +0.8% | -0.3% | 5% | yes |
| decode tok/s | -5.4 / +1.7 / +0.4% | +0.4% | 5% | yes |

- **Single sessions scatter.** Session 1 is outside the limit in share of thinking (+13.3 points) and in decode (-5.4%), session 2 slightly outside in share (-5.7). Each session was replayed once, with sampling; one replay is not a finding.
- **The gain over the old replays is in the speeds:** thinking tok/s +9.9% -> +0.4% and decode +6.8% -> +0.4% (medians against live). The share of thinking does not tell the two apart here: the old replays of these three sessions were already at
  -0.1 points on the median (-0.1 / -7.1 / +0.8), unlike the 15 to 18% seen on the agent-session slice.

Status: completed. `real-1`, `real-2`, `real-3` once each, in this order, no build, no repeat, no engine or server change, `HSA_ENABLE_SDMA=0` in every run. 165 CPU tests passed. 38.8 minutes of runs (budget 50).

## Comparison (`0185-compare.py`)

#### Session 1

| | live | old replay | new replay |
|---|---:|---:|---:|
| answers | 51 | 51 | 51 |
| tokens written | 82,640 | 64,761 | 87,913 |
| thinking, % of the stream | 32.3 | 32.1 | 45.6 |
| thinking tok/s | 103.8 | 114.2 | 104.3 |
| tool calls tok/s | 156.3 | 158.7 | 155.4 |
| decode tok/s | 136.8 | 143.2 | 129.4 |
| drafts accepted % | 82.4 | 84.5 | 80.4 |
| tokens per step | 1.78 | 1.80 | 1.74 |
| ms per step | 13.05 | 12.60 | 13.42 |
| answers with a lowered thinking limit | 0 | 52 | 1 |

#### Session 2

| | live | old replay | new replay |
|---|---:|---:|---:|
| answers | 52 | 52 | 52 |
| tokens written | 86,142 | 72,100 | 103,286 |
| thinking, % of the stream | 39.7 | 32.6 | 34.0 |
| thinking tok/s | 111.0 | 121.0 | 112.2 |
| tool calls tok/s | 161.7 | 164.9 | 161.2 |
| decode tok/s | 140.1 | 150.5 | 142.5 |
| drafts accepted % | 81.6 | 85.3 | 83.1 |
| tokens per step | 1.84 | 1.89 | 1.84 |
| ms per step | 13.13 | 12.58 | 12.92 |
| answers with a lowered thinking limit | 0 | 53 | 1 |

#### Session 3

| | live | old replay | new replay |
|---|---:|---:|---:|
| answers | 49 | 49 | 49 |
| tokens written | 84,830 | 70,989 | 85,703 |
| thinking, % of the stream | 35.0 | 35.8 | 33.6 |
| thinking tok/s | 106.8 | 122.3 | 104.3 |
| tool calls tok/s | 154.5 | 158.4 | 155.7 |
| decode tok/s | 136.1 | 145.4 | 136.6 |
| drafts accepted % | 82.4 | 84.1 | 83.0 |
| tokens per step | 1.78 | 1.84 | 1.77 |
| ms per step | 13.09 | 12.67 | 12.96 |
| answers with a lowered thinking limit | 0 | 49 | 0 |

#### Old replays (greedy, recorded length) against live

| | session 1 / 2 / 3 | median | limit | within |
|---|---|---:|---:|---|
| thinking, % of the stream | -0.1 / -7.1 / +0.8 | -0.1 points | 5 points | yes |
| thinking tok/s | +9.9 / +9.0 / +14.6 | +9.9% | 5% | no |
| tool calls tok/s | +1.5 / +2.0 / +2.5 | +2.0% | 5% | yes |
| decode tok/s | +4.7 / +7.4 / +6.8 | +6.8% | 5% | no |

Not all four hold.

#### New replays (pi's own limit and sampling) against live

| | session 1 / 2 / 3 | median | limit | within |
|---|---|---:|---:|---|
| thinking, % of the stream | +13.3 / -5.7 / -1.4 | -1.4 points | 5 points | yes |
| thinking tok/s | +0.4 / +1.1 / -2.3 | +0.4% | 5% | yes |
| tool calls tok/s | -0.6 / -0.3 / +0.8 | -0.3% | 5% | yes |
| decode tok/s | -5.4 / +1.7 / +0.4 | +0.4% | 5% | yes |

All four hold: the replay behaves like the live session.

## Against live, per request

Requests with figures in the live session.

| session | new tokens live / replay | reading s live / replay | prompt mismatches | answers over 2x recorded |
|---|---|---|---:|---:|
| 1 | 58,553 / 58,465 (-0.2%) | 27.4 / 28.2 (+2.9%) | 0 | 12 |
| 2 | 59,175 / 59,081 (-0.2%) | 30.5 / 30.9 (+1.3%) | 0 | 6 |
| 3 | 61,560 / 61,474 (-0.1%) | 28.5 / 28.8 (+0.8%) | 0 | 4 |

The answers over twice the recorded length are part of the sampling: the replay writes something else than the session did.

## pi's own limits

- **Answer limit (49,152 tokens):** no answer ran into it, live or replayed.
- **Thinking budget (8,192 tokens, from pi's requests):** reached once each in `live-3`, `real-2` and `real-3`; not in the other three.
- The one "length" finish is in `real-2`: the session's last request, which pi cancelled live and which keeps its recorded length (1,024).
- **The lowered thinking limit** (`thinking capped at N of max_tokens M`, M above 1) appeared once in `real-1` (1590 of 2119) and once in `real-2` (512 of 1024), M being that cancelled last request's recorded length in each.
  The check after the first ten requests of `real-1` passed: only M = 1 (the untimed requests), no errors.

## J/tok

| | session 1 | session 2 | session 3 | median (range) |
|---|---:|---:|---:|---|
| live\* | 3.90 | 4.00 | 3.98 | 3.98 (3.90-4.00) |
| new replay\* | 4.04 | 3.84 | 3.95 | 3.95 (3.84-4.04) |

\* The CPU's base draw of 15.8 W (measured idle, no model loaded) is subtracted, because the tokens do not cause it. Cards not in use are not counted.

Tokens written in the test: live 84,829 / 87,168 / 85,739, replay 89,602 / 104,310 / 85,703 (all requests, the cut-off one included in the replays). The idle minute is report 0181's.

## Timed part: sound, cards, events

From the first timed request to the end of the last, without the untimed requests. Cards: mean W, fan average / peak %, hottest °C (R9700s junction, 4070 core). The meter's distance was **not given** ("... cm"). Sound may hold other noises in the room
(the loudest readings of `live-2` and `live-3`).

| run | timed s | median dB(A) | L90 | loudest | 03:00 W, fan avg/peak %, hottest C | 07:00 | 4070 | min MemAvailable MiB | pauses n / s | non-finite, window, link |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| live-1 | 656 | 44.2 | 40.1 | 54.0 | 178.8, 41.1/45.9, 89 | 139.0, 37.6/45.9, 95 | 155.6, 30.9/32.0, 66 | 46264 | 0 / 0.00 | 0, 0, 0 |
| live-2 | 658 | 46.2 | 42.6 | 71.2 | 186.9, 42.0/47.8, 96 | 152.4, 38.5/56.9, 100 | 158.4, 31.7/34.0, 71 | 46183 | 0 / 0.00 | 0, 0, 0 |
| live-3 | 659 | 44.7 | 42.5 | 66.0 | 184.7, 41.9/45.9, 97 | 144.5, 36.6/45.9, 102 | 157.3, 32.1/33.0, 70 | 46126 | 6 / 2.79 | 0, 0, 0 |
| real-1 | 730 | 43.9 | 41.4 | 57.2 | 179.1, 41.1/44.7, 92 | 136.3, 35.7/46.7, 95 | 152.4, 32.0/33.0, 70 | 46282 | 0 / 0.00 | 0, 0, 0 |
| real-2 | 770 | 44.4 | 42.5 | 59.9 | 187.0, 42.2/47.8, 97 | 148.7, 37.4/53.7, 103 | 156.4, 32.3/34.0, 70 | 46167 | 2 / 0.95 | 0, 0, 0 |
| real-3 | 659 | 44.4 | 42.2 | 62.2 | 183.9, 41.6/45.9, 98 | 145.8, 35.9/47.8, 103 | 154.8, 32.4/34.0, 71 | 46282 | 0 / 0.00 | 0, 0, 0 |

Pauses are the engine log's "paused the GPU" lines over the whole run. Swap peak 0 in all six. After-run checks of the three runs: normal. No prompt mismatches.

## Checks

- **Sound meter:** `slm read` gave 34.8 dB(A) before any GPU run. The `slm-serve` service was not running; started as in report 0181 before `real-1` and stopped again after `real-3`.
- **Sound data:** about one reading a second, all dB(A), none missing from the system samples: 783 readings in 782 s (`real-1`, checked before `real-2`), 826 in 825 s, 710 in 709 s.

## Evidence

`out/handoff-0185/`: the three run folders, `compare.md`, `timed.md`, `system.md` (the probe's whole-run tables, live and replay). Live sessions and old replays: `out/handoff-0183/`. Script added: `.ai/runs/0185-timed.py`.
