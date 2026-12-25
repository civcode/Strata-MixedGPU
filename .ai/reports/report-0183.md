# Report 0183

## Verdict

**Part 1: yes for the primary measure, not for every component.** Until 50,000 written tokens, reading and writing took **7.78 s per 1,000 tokens** live (range 7.60–7.97) and **7.63 s** on the early replays (7.58–7.95), **−1.9%**. The handoff's sameness criterion is met. Decode was 136.43 versus 141.15 tok/s (+3.5%, same). Reads below 300 new tokens were 0.20 versus 0.24 s (+19.1%, not same); reads of 300–999 were 0.38 versus 0.41 s (+9.2%, but the replay median lies within the live range). The whole-session thinking rate was 106.77 versus 119.67 tok/s (+12.1%, not same); tool-call writing was 156.32 versus 159.02 (+1.7%, same). Phase rates are whole-session, not the 50,000-token cut.

**Part 2: no, not by all three criteria.** Each own replay met the 10% new-token and reading-time bounds, but all missed the 5% total-time bound. New tokens differed −0.09%, −0.04%, −0.14%; reading +8.8%, +4.6%, +1.8%; recorded-token total −6.3%, −7.4%, −5.8% for own-1/2/3 respectively. This is a different result from report 0180's one 4070 replay.

**Status: Completed.** Nine runs, in the requested order, no repeats, no build, no engine or server changes. All after-run checks normal. `HSA_ENABLE_SDMA=0` throughout. CPU tests: 158 passed. The first attempted transient service failed before starting the runner because its working directory was wrong; the actual `live-1` was then started once with the correct directory. The explicit sound requirement was met before the GPU run: `slm read` returned 33.6 dB(A). The specified pi-agent copies were deleted.

## Interpretation

The primary live range is 7.60–7.97 s/1,000, a 4.9% max/min spread; full-session live decode ranges 136.1–140.1 tok/s (2.9% max/min). Differences within this variation cannot be confidently attributed to the replay. The early replay is different work: its thinking share was 39.8–57.6% versus 30.4–36.2% live, median contexts 61–71K versus 63–73K in the full live sessions, and accepted drafts 81.6–82.8% versus 81.6–82.4%. Replays are greedy; live is sampled. Thinking in particular is not reproduced by the early-slice comparison, despite the close overall number. Short-read samples are few in some groups.

Own replays accepted 84.1–85.2% of drafts versus live 81.6–82.4%, and decoded at 142.45–150.25 versus 136.1–140.1 tok/s. This contributes to their shorter calculated totals. The comparison's rest term is 25.6/13.8/2.4 s live versus 5.4/5.2/3.8 s replay; it includes request overhead, not just between-request pauses. Recorded longest gaps between successive requests were only 1.6/0.7/0.7 s, so do not equate that rest difference with tool wait. The total is scaled to the live written-token count; the replay generates its own shorter answers. The untimed cache-preparation requests are excluded from that calculated total.

## Part 2: own-session comparisons

| | Live 1 | Own 1 | Live 2 | Own 2 | Live 3 | Own 3 |
|---|---:|---:|---:|---:|---:|---:|
| Requests | 52 | 52 | 53 | 53 | 49 | 49 |
| New tokens | 58,553 | 58,502 | 59,175 | 59,149 | 61,560 | 61,474 |
| Reading, s | 27.4 | 29.8 | 30.5 | 31.9 | 28.5 | 29.0 |
| Written tokens | 82,640 | 66,880 | 86,142 | 73,124 | 84,830 | 70,989 |
| Decode, tok/s | 136.8 | 142.45 | 140.1 | 150.25 | 136.1 | 145.38 |
| Rest, s | 25.6 | 5.4 | 13.8 | 5.2 | 2.4 | 3.8 |
| Total for recorded tokens, s | 657.1 | 615.4 | 659.1 | 610.4 | 654.0 | 616.4 |
| Answer cached first | — | 45 | — | 48 | — | 43 |

No prompt mismatches or requests with new-token differences over 64. No pin ignored or pin not kept messages. Untimed preparation: 40.2, 44.0, 38.1 s.

## Live sessions and checks

The first user message hash matched `session-0156a`; both system prompts had 14,586 characters and the live system prompt contained no path into this repository. All three live runs offered the same 14 tools as the reference; the sound-meter MCP tools and the SSH autocomplete extension were excluded from the copy. The pi runs executed read/write/edit/bash calls and produced working-tree files; task correctness was not independently judged. Tool execution counts (bash/read/write/edit): live-1 **18/2/41/7**, live-2 **24/4/35/23**, live-3 **10/3/44/22**. Request counts above include the final cancelled request where applicable; the performance tables omit incomplete requests.

Sound was present in every 0.25 s system sample in all nine runs, always weighting A. Unique meter readings numbered 705, 326, 679, 352, 679, 353, 558, 581, 572 in run order, approximately one per second. Largest inter-reading gap was at most 1.009 s; no gap exceeded 2 s. Distance was not provided.

## Sound, fans and power

Sound dB(A), Leq / median / L90. GPU columns are mean W / fan %, in physical order R9700 `03:00`, R9700 `07:00`, 4070. Live interval is first request start to last request end. Replay interval is approximated from the summary's modification time and reported wall plus untimed preparation duration; it therefore **includes untimed preparation and pauses**, and is not an isolated timed-request-only sound measurement. It excludes most startup but is not directly equivalent to the live interval. Sound can contain other room sources; especially large Leq/median gaps should not be attributed to fans without further evidence.

| Run | Leq / median / L90 | 03 W / fan | 07 W / fan | 4070 W / fan |
|---|---|---|---|---|
| live-1 | 44.2 / 44.2 / 40.1 | 178.8 / 41.1 | 139.0 / 37.6 | 155.5 / 30.9 |
| early-a | 41.8 / 40.8 / 35.4 | 136.2 / 35.3 | 114.3 / 32.2 | 120.4 / 27.8 |
| live-2 | 52.4 / 46.2 / 42.6 | 186.9 / 42.0 | 152.4 / 38.5 | 158.3 / 31.7 |
| early-b | 56.1 / 46.7 / 42.6 | 172.2 / 40.3 | 137.6 / 34.0 | 148.7 / 31.8 |
| live-3 | 48.0 / 44.7 / 42.5 | 184.6 / 41.9 | 144.2 / 36.6 | 157.2 / 32.1 |
| early-c | 49.0 / 44.3 / 41.8 | 174.8 / 41.1 | 139.3 / 35.0 | 151.1 / 31.7 |
| own-1 | 48.7 / 44.9 / 41.7 | 176.1 / 41.4 | 141.8 / 36.5 | 152.8 / 32.3 |
| own-2 | 51.3 / 48.8 / 43.6 | 180.0 / 42.0 | 147.1 / 37.9 | 154.5 / 32.3 |
| own-3 | 54.5 / 51.2 / 45.7 | 178.6 / 42.0 | 143.1 / 37.1 | 154.8 / 32.0 |

## Hardware and evidence

No non-finite messages, window-failure or link-error matches in engine logs; no abnormal after-run check. Driver pauses, count / total seconds in run order: 0/0, 1/0.39, 0/0, 1/0.29, 6/2.79, 0/0, 2/0.93, 1/0.24, 4/1.08. Minimum MemAvailable across the nine runs was 46,126 MiB; peak swap use was zero. Full per-run system probe and logs are in `out/handoff-0183/`; recordings remain private in `out/handoff-0183/recordings/`. Inputs: `session-0156a`, `session-0156b`, `session-0156c` in `.ai/DATA.md`. The copy of the user's pi agent was under the corresponding `out/handoff-0183/pi-live-*/` run directory and was deleted.

## Comparison tables

The following are the unmodified numbers from `0183-compare.py`; its cut includes the entire request crossing 50,000 tokens. “The same” means medians within 5%, or the replay median within the live range.


### Live, 10 minutes each

| | live-1 | live-2 | live-3 |
|---|---:|---:|---:|
| requests | 51 | 52 | 49 |
| written tokens | 82,640 | 86,142 | 84,830 |
| new tokens | 58,553 | 59,175 | 61,560 |
| context, median | 63,307 | 72,641 | 69,306 |
| reading s | 27.4 | 30.5 | 28.5 |
| Prompts, average of all, tok/s | 2,135 | 1,940 | 2,158 |
| decode tok/s | 136.8 | 140.1 | 136.1 |
| thinking tok/s | 103.8 | 111.0 | 106.8 |
| tool calls tok/s | 156.3 | 161.7 | 154.5 |
| thinking, % of tokens | 31.0 | 36.2 | 30.4 |
| drafts accepted % | 82.4 | 81.6 | 82.4 |
| reads of 0 to 300 new tokens: number | 34 | 34 | 34 |
| reads of 0 to 300 new tokens: median s | 0.16 | 0.21 | 0.17 |
| reads of 300 to 1,000 new tokens: number | 4 | 5 | 3 |
| reads of 300 to 1,000 new tokens: median s | 0.31 | 0.35 | 0.43 |
| reads of 1,000 to 4,000 new tokens: number | 9 | 7 | 7 |
| reads of 1,000 to 4,000 new tokens: median s | 0.90 | 0.79 | 0.76 |
| reads of 4,000 and more new tokens: number | 4 | 6 | 5 |
| reads of 4,000 and more new tokens: median s | 3.00 | 2.15 | 3.15 |
| reading and writing, s per 1,000 written tokens | 7.64 | 7.49 | 7.68 |

### Live, until 50,000 tokens were written

| | live-1 | live-2 | live-3 |
|---|---:|---:|---:|
| requests | 36 | 34 | 31 |
| written tokens | 50,974 | 54,376 | 51,322 |
| new tokens | 51,908 | 51,890 | 56,997 |
| context, median | 48,282 | 60,237 | 53,204 |
| reading s | 22.8 | 24.6 | 24.1 |
| Prompts, average of all, tok/s | 2,275 | 2,113 | 2,365 |
| decode tok/s | 136.4 | 140.0 | 133.4 |
| drafts accepted % | 81.9 | 80.9 | 81.3 |
| reads of 0 to 300 new tokens: number | 21 | 18 | 17 |
| reads of 0 to 300 new tokens: median s | 0.16 | 0.22 | 0.20 |
| reads of 300 to 1,000 new tokens: number | 4 | 4 | 3 |
| reads of 300 to 1,000 new tokens: median s | 0.31 | 0.38 | 0.43 |
| reads of 1,000 to 4,000 new tokens: number | 7 | 7 | 6 |
| reads of 1,000 to 4,000 new tokens: median s | 0.85 | 0.79 | 0.74 |
| reads of 4,000 and more new tokens: number | 4 | 5 | 5 |
| reads of 4,000 and more new tokens: median s | 3.00 | 2.08 | 3.15 |
| reading and writing, s per 1,000 written tokens | 7.78 | 7.60 | 7.97 |

### Replays of the first slices

| | early-a | early-b | early-c |
|---|---:|---:|---:|
| requests | 27 | 54 | 41 |
| written tokens | 42,090 | 56,410 | 52,902 |
| new tokens | 68,341 | 57,307 | 57,719 |
| context, median | 61,137 | 70,948 | 62,115 |
| reading s | 27.8 | 28.5 | 28.8 |
| Prompts, average of all, tok/s | 2,461 | 2,012 | 2,002 |
| decode tok/s | 137.2 | 141.3 | 141.2 |
| thinking tok/s | 120.9 | 118.3 | 119.7 |
| tool calls tok/s | 164.0 | 158.7 | 159.0 |
| thinking, % of tokens | 57.6 | 39.8 | 41.0 |
| drafts accepted % | 82.4 | 82.8 | 81.6 |
| reads of 0 to 300 new tokens: number | 9 | 40 | 22 |
| reads of 0 to 300 new tokens: median s | 0.24 | 0.16 | 0.24 |
| reads of 300 to 1,000 new tokens: number | 7 | 5 | 4 |
| reads of 300 to 1,000 new tokens: median s | 0.41 | 0.42 | 0.40 |
| reads of 1,000 to 4,000 new tokens: number | 6 | 4 | 10 |
| reads of 1,000 to 4,000 new tokens: median s | 1.06 | 0.80 | 0.82 |
| reads of 4,000 and more new tokens: number | 5 | 5 | 5 |
| reads of 4,000 and more new tokens: median s | 3.34 | 3.09 | 2.36 |
| reading and writing, s per 1,000 written tokens | 7.95 | 7.58 | 7.63 |

### Replays against live: the whole 10 minutes

| | live: median (range) | replays: median (range) | difference | the same? |
|---|---:|---:|---:|---|
| reading and writing, s per 1,000 written tokens | 7.64 (7.49 to 7.68) | 7.63 (7.58 to 7.95) | -0.2% | yes |
| decode tok/s | 136.80 (136.13 to 140.13) | 141.15 (137.24 to 141.32) | +3.2% | yes |
| thinking tok/s | 106.77 (103.85 to 111.01) | 119.67 (118.30 to 120.88) | +12.1% | no |
| tool calls tok/s | 156.32 (154.52 to 161.65) | 159.02 (158.71 to 163.97) | +1.7% | yes |
| reads of 0 to 300 new tokens: median s | 0.17 (0.16 to 0.21) | 0.24 (0.16 to 0.24) | +37.2% | no |
| reads of 300 to 1,000 new tokens: median s | 0.35 (0.31 to 0.43) | 0.41 (0.40 to 0.42) | +18.4% | yes |

### Replays against live: until 50,000 written tokens

| | live: median (range) | replays: median (range) | difference | the same? |
|---|---:|---:|---:|---|
| reading and writing, s per 1,000 written tokens | 7.78 (7.60 to 7.97) | 7.63 (7.58 to 7.95) | -1.9% | yes |
| decode tok/s | 136.43 (133.37 to 139.96) | 141.15 (137.24 to 141.32) | +3.5% | yes |
| reads of 0 to 300 new tokens: median s | 0.20 (0.16 to 0.22) | 0.24 (0.16 to 0.24) | +19.1% | no |
| reads of 300 to 1,000 new tokens: median s | 0.38 (0.31 to 0.43) | 0.41 (0.40 to 0.42) | +9.2% | yes |

"The same": the medians are within 5%, or the median of the replays lies inside the range of the live sessions.
