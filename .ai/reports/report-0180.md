# Report 0180

**Status: Completed.** Two replays in the order of `plan.txt`, both after-run checks normal. GPU time: 19 of 35 minutes. `HSA_ENABLE_SDMA=0` in every run. No build, no change to the engine or the server.

## Verdict: yes, the corrected replay reproduces the live session

`nv-live` meets all three conditions, on the agent-session slice (`session-0156b` late, 73 requests, one run):

| | Live, recorded | `nv-live` | Difference | Allowed | |
|---|---:|---:|---:|---:|---|
| New prompt tokens | 26,872 | 26,758 | **-0.4%** | 10% | holds |
| Reading, s | 91.4 | 92.7 | **+1.4%** | 10% | holds |
| Total for the recorded tokens, s | 594.1 | 587.6 | **-1.1%** | 5% | holds |

- **What is left of a difference:** decode is 3.1% faster in the replay (109.0 against 105.7 tok/s; more drafts accepted, 82 against 79%, as expected of a greedy run). The rest is 6.5 s longer.
- **1+2 on this slice: 1.46x the speed of the 4070 alone,** not the 1.62x to 1.66x of the uncorrected replays. For the three whole sessions my estimate from these runs is **about 1.35x to 1.4x,** which agrees with
  Chat AI's 1.4x.
- **The pinned state works beside a front stage too:** 69 of 69 in both runs.

## The replays beside the recording

| | Live, recorded | `nv-live` | 0174: `b-late-nv` (uncorrected) | `12-live` | 0174: `b-late-12` (uncorrected) |
|---|---:|---:|---:|---:|---:|
| New prompt tokens | 26,872 | 26,758 | 72,824 | 26,758 | 72,799 |
| **Reading, s** | 91.4 | **92.7** | 187.5 | **27.0** | 47.2 |
| Prompts, average of all, tok/s | 294 | 289 | 389 | 993 | 1,542 |
| Prompts, median prompt, tok/s | - | 135 | 267 | 333 | - |
| First token, median, s | - | 1.14 | 1.87 | 0.40 | 0.52 |
| **Decode, tok/s** | 105.7 | **109.0** | 111.3 | **146.9** | 150.0 |
| Thinking / tool calls, tok/s | - | 85.6 / 115.5 | 90.5 / 116.9 | 110.1 / 155.4 | 110.4 / 154.8 |
| Tokens written | 49,933 | 34,654 | 37,530 | 38,658 | 40,690 |
| Rest (pauses), s | 30.3 | 36.8 | 31.0 | 35.8 | 30.3 |
| **Total for the recorded tokens, s** | 594.1 | **587.6** (-1.1%) | 666.9 (+12.3%) | **402.7** | 410.5 |
| **Speedup against the 4070 alone** | | 1 | 1 | **1.46x** | 1.62x |

- **Requests with a different number of new tokens** (more than 64 apart): **none** in `nv-live` and `12-live`, 66 of 73 in `b-late-nv`. Most requests are 2 tokens shorter than live.
- **Reading time by size of the request, live against `nv-live`:** under 64 new tokens 8.0 / 7.9 s, 64 to 300 24.4 / 25.3 s, 300 to 1,000 24.5 / 24.6 s, over 1,000 34.4 / 34.8 s. So it is right at every size.
- **The average prompt speed falls with the correction** (389 to 289 tok/s): the reading that is left is short prompts with a fixed cost each. Prompt speeds of corrected and uncorrected replays must not
  be compared.
- **69 of 73 requests** had their answer cached first. The other four (6, 56, 61, 67) read 767 to 2,215 tokens, as they did live.
- **The last request** has no usage in the recording (its client cancelled it), so its 22 tokens count only in the replays.
- **The replays write fewer tokens than the session** (-31% and -23%): the model writes its own answers, and many end before the recorded length. The total is therefore calculated for the recorded number, as the tool does.
- **`b-late-12` is not quite the config of `12-live`:** it is report 0174's tested one, `12-live` is setup's (report 0176's `s12-kv0`). 0174's 1.62x comes out of the tool as it is now; I did not trace the difference to
  Chat AI's 1.66x.

### The 6.5 s of extra rest

About 4.6 s of it lie inside the timed requests: 8.9 s between the client's and the engine's clock, against 4.3 s live and in `b-late-nv`. A likely cause is that the server renders and tokenizes the long history a
second time to find the pinned position, about 0.06 s a request (from the code, not measured). It is the same in both setups (8.2 s in `12-live`), so it makes the speedup slightly too small, not too large.

## 1+2: the speedup

- **On this slice: 587.6 / 402.7 = 1.46x.** Reading is 3.4 times as fast, decode 35% faster.
- **This slice favours 1+2:** reading is 15% of its live time, against 10% over the whole sessions.
- **The three whole sessions, estimated:** scaling their live reading and writing times with this slice's figures gives 5,577 s against 3,948 s, **1.41x** (1.39, 1.44 and 1.41 for a, b and c). With report
  0174's nine-slice decode median (+28.7% instead of +35%) it is **1.36x**. A corrected nine-slice run would replace both.

## The live sessions

`replay_session.py recorded`: the 4070 alone, as Strata reported it while recording.

| Recording or slice | Requests | New prompt tokens | Written tokens | Reading, s | Writing, s | Rest, s | Total, s | Reading, share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`session-0156a`** | 108 | 94,975 | 163,355 | 158 | 1,579 | 122 | 1,859 | **8.5%** |
| **`session-0156b`** | 183 | 109,157 | 170,861 | 223 | 1,584 | 52 | 1,859 | **12.0%** |
| **`session-0156c`** | 133 | 81,684 | 175,376 | 173 | 1,629 | 57 | 1,859 | **9.3%** |
| **All three** | 424 | 285,816 | 509,592 | 554 | 4,792 | 231 | 5,577 | **9.9%** |
| a early | 27 | 68,389 | 42,090 | 81 | 426 | 70 | 577 | 14% |
| a middle | 30 | 5,957 | 58,874 | 19 | 555 | 22 | 596 | 3% |
| a late | 42 | 13,752 | 40,236 | 46 | 402 | 28 | 476 | 10% |
| b early | 54 | 57,407 | 56,410 | 71 | 519 | 3 | 593 | 12% |
| b middle | 59 | 18,514 | 56,513 | 53 | 518 | 20 | 592 | 9% |
| b late | 73 | 26,872 | 49,933 | 91 | 472 | 30 | 594 | 15% |
| c early | 41 | 57,787 | 52,902 | 91 | 492 | 3 | 587 | 16% |
| c middle | 34 | 3,709 | 61,147 | 18 | 565 | 5 | 588 | 3% |
| c late | 56 | 19,152 | 53,731 | 61 | 505 | 32 | 598 | 10% |

- **Writing is 86% of a live session.** Even infinitely fast prompt reading would make these sessions only 1.11 times as fast.
- **The nine slices** have 271,539 new tokens live, against 678K in the replays: 2.5 times. (The slices overlap a little and leave some requests out.)

## Pinning and the untimed requests

| | `nv-live` | `12-live` |
|---|---:|---:|
| Timed requests that resumed exactly at the pinned state | 69 of 69 | 69 of 69 |
| `pin=... ignored` or not kept | 0 | 0 |
| Conversations parked / restored | 0 / 0 | 0 / 0 |
| Untimed requests: tokens read | 47,223 | 47,223 |
| **Untimed requests, s in all** | **146.7** | **51.7** |

- **The engine writes no line when a pin works,** only when it fails. The proof is the position: every timed request resumed 15 tokens before the end of what the untimed one had just read, the length of the
  stand-in message after the recorded answer.
- **Parking:** 71 times per run "the reply this request replaces is not parked", never a park. So the timed requests lose no time to it.
- **Cost of the correction:** 2.4 minutes more for the 4070, 0.9 for 1+2, for a slice of 10 minutes.

## Machine and events

| | `nv-live` | `12-live` |
|---|---:|---:|
| MemAvailable, lowest, MiB | 5,696 | 44,601 |
| Swap peak, MiB | 984 | 984 |
| CPU, % average / W | 41 / 108 | 5 / 42 |
| 4070: busy %, W, fan % average / peak | 92, 145, 39 / 48 | 41, 133, 34 / 46 |
| R9700 `03:00.0` | idle | 61, 147, 38 / 44 |
| R9700 `07:00.0` | idle | 49, 125, 36 / 45 |
| Warm-up, 171K tokens, tok/s | 2,036 | 6,360 |
| Driver pauses, whole run: number, s | 0 | 5, 16.6 |

- **None in both:** failed requests, prompt mismatches, non-finite logits, window failures, link errors, restarts, kernel errors.
- **Driver pauses in `12-live`:** 5.9 s in the warm-up, three of about 0.1 s in untimed requests, and one reported as 10.3 s in the first timed request. That request wrote 4,978 tokens at 143 tok/s, against 157 in
  `b-late-12`, so it lost about 3 s at most. Without it the speedup would be about 1.47x.
- **The low-VRAM warning** of `nv-live` (171 MiB) is the same as in report 0174.
- **CPU tests:** 155 of 155.

## Script fix

`.ai/runs/0180-compare.py` reported "0 requests" with different new tokens for `b-late-nv`. Replays made before `--as-live` do not store the recording's cached tokens, and the script skipped such requests. It
now takes them from the recording.

## Next steps

1. **Use `--as-live` in every replay from now on,** and state speedups only from such runs.
2. **The nine slices with `--as-live`** for the published figures, 1+1 included: its speedups are still estimates. The setups measured so far read much faster than the 4070 alone, so the uncorrected speedups of all of
   them are too large.

## Files

- **Runs:** `out/handoff-0180/replay-<run>/`; `drive.sh`, `drive.log`; configs in `configs/`.
- **Tables:** `recorded.txt`, `compare.txt`, `summary-0180.md`, `replay-summary.md`, `sys.md`.
