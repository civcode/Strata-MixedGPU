# Report 0163

**Status: Completed.** All eight replays of `session-0156c`'s middle slice ran back to back, in the planned order:
`ref`, `s3`, `s4`, `s5`, `s6`, `p05`, `w32`, `ref`.

**Result:** the reference's own draft settings are the best overall: `--spec 5 --mtp-max-t 2` (at most 2 MTP drafts
per window), `--spec-min-p 0.5`, `--mtp-window 16384`.
- **Longer MTP drafts lose decode, more with each step:**

  | `s3` | `s4` | `s5` | `s6` |
  |---|---|---|---|
  | -2.0% (undecided) | -2.7% (undecided) | -7.1% | -12.3% |

- **Per phase the best length differs:**
  - **Tool calls:** best at 4 (`s4`: +3.1% against the reference, on the edge of the 3% band).
  - **Thinking:** best at the reference's 2. It loses 4% at 3 and 10-16% at 4-6.

  That points to a draft length per phase. With one run per setting it is a hint, not a finding.
- **`p05` is the reference itself** (it already runs `--spec-min-p 0.5`), so it was a third reference run.
- **`w32`** (a 32K drafter window) shows no measurable difference: -0.4%, with 7 MiB more on the 4070.

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. All eight starts used the MTP drafter (`"drafting":
  "mtp"`), on the 4070.
- Engines: report 0155's builds (`aea8877ab`).
- GPU time: about 62 minutes of the 65 (7.3-8.5 min per replay).
- Checks: all eight after-run checks were normal and the kernel log excerpts are empty. No GPU process is left
  running.
- Input: `session-0156c`, `--start 45 --limit 34`, with the recorded pauses, warm-up first.
- No engine change and no build.

## The reference's settings (task 1)

The configs come from report 0160's `c3df14-32`: 4070 layers 0-13 with all 7,168 experts and the drafter, R9700 #1
(`03:00.0`) 14-31, #2 (`07:00.0`) 32-47 + head.
- **Args:** `--spec 5 --mtp-max-t 2 --spec-min-p 0.5 --mtp-window 16384`.
- **Start log:** `INFO … spec=5 mtp_max=2 … spec_min_p=0.50`. The drafter's K/V is a ring over a pinned host copy.
- **The length variants** set `--spec N --mtp-max-t N`, so `s5` (`--spec 5 --mtp-max-t 5`) is not the reference: the
  reference caps the MTP drafts at 2.
- **The adaptive length is already 0.5** in the reference, so `p05` has the reference's exact settings. It ran as
  planned and counts as a third reference run.

| Run | Settings (start log) | Drafter (4070) | 4070 VRAM free after load |
|---|---|---:|---:|
| `ref` (both), `p05` | spec=5 mtp_max=2 spec_min_p=0.50, window 16,384 | 1,272 MiB | 477 MiB |
| `s3` | spec=3 mtp_max=3 | 1,272 MiB | 501 MiB |
| `s4` | spec=4 mtp_max=4 | 1,272 MiB | 489 MiB |
| `s5` | spec=5 mtp_max=5 | 1,272 MiB | 477 MiB |
| `s6` | spec=6 mtp_max=6 | 1,272 MiB | 465 MiB |
| `w32` | spec=5 mtp_max=2, window 32,768 | 1,279 MiB | 471 MiB |

Every start kept a context of 262,144 tokens, with no LOW warning.

## Replays (task 2)

For every run: 34 requests, 0 errors, 0 prompt mismatches, 65,137 tokens read. The warm-up is 114,203 tokens
(24.4-25.4 s).
- "Thinking" and "Tool calls" are tok/s from `/metrics`, with the seconds in brackets.
- "Tokens / window" is weighted over the requests' decode-timing lines. Roughly, the accepted drafts per window are
  this figure minus one.
- "Accepted: thinking / tool requests" groups each request by its main phase (stream chunks): 18-21 thinking requests
  and 13-16 tool-call requests.

| Run | Wall s | Decode tok/s | Thinking | Tool calls | Drafts accepted | Accepted: thinking / tool requests | Avg T | Tokens / window | Prompt tok/s | Generated | GPU pauses: n, total |
|---|---:|---:|---|---|---:|---|---:|---:|---:|---:|---|
| `ref` (1) | 424.6 | 144.29 | 116.2 (126) | 158.6 (244) | 82.4% | 79.1% / 83.4% | 2.09 | 1.90 | 1,954.7 | 55,668 | 2, 1.8 s |
| `s3` | 416.1 | 140.19 | 109.8 (148) | 160.9 (212) | 76.6% | 71.8% / 78.9% | 2.75 | 2.34 | 1,881.8 | 52,723 | 13, 6.6 s |
| `s4` | 401.3 | 139.20 | 103.0 (142) | **163.7** (204) | 71.4% | 67.3% / 73.2% | 3.48 | 2.77 | 1,935.8 | 50,405 | 1, 4.5 s |
| `s5` | 436.7 | 132.79 | 101.1 (145) | 151.9 (236) | 68.4% | 63.5% / 70.4% | 3.82 | 2.93 | 1,926.5 | 52,765 | 10, 5.5 s |
| `s6` | 473.3 | 125.35 | 95.9 (160) | 142.9 (256) | 63.6% | 60.0% / 65.2% | 4.19 | 3.03 | 1,866.5 | 54,254 | 6, 6.4 s |
| `p05` (= ref) | 416.3 | 141.96 | 112.4 (137) | 159.3 (222) | 81.4% | 75.1% / 83.6% | 2.12 | 1.91 | 1,879.3 | 53,391 | 19, 13.7 s |
| `w32` | 433.9 | 142.41 | 111.7 (137) | 159.8 (239) | 82.1% | 76.5% / 84.0% | 2.09 | 1.89 | 1,934.5 | 56,184 | 2, 5.3 s |
| `ref` (2) | 402.0 | 141.71 | 112.5 (130) | 158.9 (216) | 82.4% | 76.4% / 85.3% | 2.08 | 1.89 | 1,915.6 | 51,370 | 14, 9.4 s |

**The two `ref` runs:** decode 144.29 and 141.71 (-1.8%), prompt 1,954.7 and 1,915.6 (-2.0%). Their mean is 143.00
decode, 114.4 thinking, 158.8 tool calls and 1,935.2 prompt. `p05`'s 141.96 lies between them; the three reference
runs span 1.8%.

| Against the `ref` mean | Decode | Thinking | Tool calls | Prompt |
|---|---:|---:|---:|---:|
| `s3` | -2.0% (undecided) | -4.0% | +1.4% (undecided) | -2.8% (undecided) |
| `s4` | -2.7% (undecided) | **-10.0%** | **+3.1%** | +0.0% |
| `s5` | **-7.1%** | **-11.6%** | **-4.3%** | -0.4% |
| `s6` | **-12.3%** | **-16.2%** | **-10.0%** | -3.5% |
| `p05` (= ref) | -0.7% | -1.7% | +0.3% | -2.9% |
| `w32` | -0.4% (undecided) | -2.3% | +0.6% | -0.0% |

- **Generated tokens differ by run (50,405-56,184)** under greedy sampling, as in reports 0158-0161. Wall time is
  therefore not comparable; tok/s and J per token are.
- **Draft settings cannot change the tokens:** every draft is verified. These differences come from the same numerical
  variation seen with the reference settings.

## Per card, timed part

| Run | R9700 #1 `03:00.0`: busy %, W avg, fan avg / peak | R9700 #2 `07:00.0`: busy %, W avg, fan avg / peak | 4070: busy %, W avg, fan avg / peak | J per token |
|---|---|---|---|---:|
| `ref` (1) | 78.8, 191, 42.3 / 45.9 | 54.4, 131, 36.8 / 42.7 | 49.0, 150, 39.1 / 53 | 3.95 |
| `s3` | 74.4, 182, 42.1 / 44.7 | 49.4, 126, 32.0 / 44.7 | 48.8, 153, 39.5 / 46 | 4.02 |
| `s4` | 72.8, 176, 41.5 / 46.7 | 45.9, 123, 31.3 / 45.9 | 49.0, 157, 40.1 / 46 | 4.01 |
| `s5` | 70.7, 168, 40.3 / 46.7 | 44.1, 121, 30.6 / 46.7 | 47.3, 154, 39.7 / 46 | 4.05 |
| `s6` | 68.1, 157, 37.0 / 47.8 | 42.4, 119, 29.5 / 46.7 | 45.5, 149, 38.5 / 46 | 4.11 |
| `p05` | 78.1, 194, 42.9 / 47.8 | 53.9, 135, 32.8 / 46.7 | 48.0, 147, 35.4 / 43 | 4.08 |
| `w32` | 78.7, 196, 43.9 / 48.6 | 54.5, 136, 34.0 / 47.8 | 50.4, 149, 37.5 / 45 | 4.08 |
| `ref` (2) | 78.4, 195, 44.2 / 48.6 | 53.9, 135, 34.5 / 48.6 | 48.9, 148, 38.0 / 45 | 4.11 |

- **The 4070 stays about 45-50% busy** whatever the length, so the extra draft steps are not where its time goes.
- **Longer drafts lower both R9700s' busy % and power.** They verify more tokens per window but accept fewer of them,
  and the windows come more slowly.
- **Energy per token:** 3.95-4.11 J everywhere, with no measurable difference.
- **Whole machine:** CPU 5.8-6.1% and package 46.7-48.0 W on average. MemAvailable stayed at 46.5 GB or more; swap
  peaked at 513 MiB.
- **Start temperatures:** the first run started from cold cards and the rest warm, as before. The values are in
  `summary-0163.md`.

## Best length, `p05`, `w32`

- **Overall:** the reference (MTP drafts capped at 2, `--spec 5`).
  - Lengths 3 and 4 are within the 3% band (-2.0% and -2.7%); 5 and 6 are clearly slower.
  - A cap below 2 (`--mtp-max-t 1`) was not in the plan and was not run.
- **Per phase:**
  - **Tool calls** gain up to length 4. `s4` reaches 163.7 tok/s (+3.1%) at 73% accepted, against 83-85% for the
    reference. Longer drafts pay in highly predictable tool-call text.
  - **Thinking** is best at length 2 and loses 4% at 3, 10% at 4 and 16% at 6. Acceptance in thinking requests falls
    from 75-79% to 60%.
  - A different best per phase points to a draft length per phase (about 4 for tool calls, 2 for thinking). The
    tool-call gain is borderline with one run each.
- **`p05`:** it is the reference's own setting (`--spec-min-p 0.5` was already in the config), so there is nothing to
  compare. As a third reference run it gave -0.7%.
- **`w32`:** -0.4% decode, prompt unchanged, and the drafter grows by 7 MiB (1,279 against 1,272). It does not help.

## Events

- **None:** no non-finite logits, window failures or front-link errors, no engine restarts, no `hogged` lines and no
  warm-up errors.
- **No penalty fallbacks:** the replay's greedy requests carry no penalties.
- **GPU pauses** (count, total):

  | `ref` (1) | `s3` | `s4` | `s5` | `s6` | `p05` | `w32` | `ref` (2) |
  |---|---|---|---|---|---|---|---|
  | 2, 1.8 s | 13, 6.6 s | 1, 4.5 s | 10, 5.5 s | 6, 6.4 s | 19, 13.7 s | 2, 5.3 s | 14, 9.4 s |

  The longest single pause was 4.5 s, in `s4`. The count varies widely between the identical reference settings (2,
  19, 14), so the pauses are not tied to the draft settings.

## Files

- **Runs:** `out/handoff-0163/replay-<run>/`.
- **Summaries:** `summary-0163.md` (all tables), `replay-summary.md` (`replay_session.py summary`), `sys.md`
  (`system_probe.py report`).
- **Start snapshots:** `start-snapshots.jsonl`.
- **Driver:** `drive.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0163-configs.py`, `0163-runner.py`, `0163-snap.py`, `0163-summary.py`.
