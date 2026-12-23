# Report 0172

**Status: Completed.** Four runs of 10 minutes and `12-long` (40 minutes, added by the Human User), in the planned order. All after-run checks normal, no failed
request, no non-finite event. GPU time: 92 minutes of 115. `HSA_ENABLE_SDMA=0` in every run; engines of report 0171, read ahead off in `12`, `11` and `nv`
(`2x` has no front stage).

- **1+2 is the only setup that kept all three conversations.** It did 52 steps in 10 minutes; two R9700s did 26, 1+1 did 14, the 4070 alone 6.
- **That is not a result about fast prompts.** Two R9700s lost because of a cache limit, not for lack of RAM: 45 GB were free, but the engine's automatic
  cache stops at 8 GB, and their conversations are larger (up to 3.7 GB each). They read 11 whole conversations again, half of the time.
- **A switch costs 1.3 s with a parked copy** on 1+2. Without one it costs 28 s on two R9700s, 55 s on 1+1 and 77 s on the 4070.
- **1+1 and the 4070 alone cannot keep three conversations of this size** in 62 GB of RAM.
- **Report 0131's fault did not show up:** 307 restores in five runs, 0 non-finite events.

## Before the runs

- `test_replay_clients.py`: 6 of 6, with the system's Python (the project's `.venv` has no pytest).
- First prompts: `a` 138,339, `b` 171,893, `c` 158,232 tokens. Requests left from there: 63, 73, 63, so each has the 60 asked for. No client ran out in any run.

## All setups

| | `12` | `2x` | `11` | `nv` | `12-long` |
|---|---:|---:|---:|---:|---:|
| Minutes | 10 | 10 | 10 | 10 | 40 |
| **Steps completed** | **52** | 26 | 14 | 6 | 234 |
| Steps per minute | 5.2 | 2.6 | 1.4 | 0.6 | 5.85 |
| Steps per client a / b / c | 17 / 18 / 17 | 8 / 8 / 10 | 4 / 5 / 5 | 1 / 3 / 2 | 75 / 79 / 80 |
| **Tokens written per second, all clients** | **124.9** | 66.1 | 28.2 | 28.9 | 120.4 |
| First token, s: median / 90% | 15.8 / 44.1 | 48.5 / 100.4 | 80.5 / 179.9 | 197.1 / 423.0 | 16.1 / 47.1 |
| Waiting for a turn, s: median / 90% | 14.4 / 43.2 | 36.4 / 77.7 | 62.3 / 137.6 | 118.3 / 418.1 | 14.7 / 45.8 |
| Prompt tokens read | 93,177 | 1,572,800 | 1,275,493 | 807,379 | 487,086 |
| of them read again | 78,726 | 1,570,057 | 1,274,608 | 807,166 | 291,266 |
| Prompt tok/s while reading | 1,103 | 5,262 | 2,912 | 2,031 | 1,388 |
| Decode tok/s while writing | 146.3 | 144.1 | 117.6 | 118.0 | 141.4 |
| Reading / writing, s (completed steps) | 84 / 512 | 299 / 274 | 438 / 144 | 398 / 147 | 351 / 2,044 |
| Errors / cut at the end | 0 / 3 | 0 / 3 | 0 / 3 | 0 / 3 | 0 / 3 |
| Parked / skipped | 56 / 0 | 30 / 0 | 11 / **6** | 1 / **8** | 231 / 0 |
| Restored | 54 | 17 | 6 | 1 | 229 |
| Evicted | 0 | **12** | 4 | 0 | 0 |
| Restore, ms: median / longest | 281 / 450 | 209 / 400 | 200 / 644 | 163 | 205 / 414 |
| Non-finite events | 0 | 0 | 0 | 0 | 0 |

Parks, restores and evictions include the warm-ups. Every skip has the same reason: "snapshot exceeds available budget".

| Timed part | `12` | `2x` | `11` | `nv` | `12-long` |
|---|---:|---:|---:|---:|---:|
| MemAvailable minimum, MiB | 34,536 | 44,883 | **2,793** | 4,754 | 34,065 |
| Swap peak, MiB | 1,372 | 1,364 | 3,340 | 1,466 | 1,453 |
| CPU, % / W | 6 / 46 | 5 / 44 | 16 / 59 | 17 / 69 | 6 / 46 |
| Cards, W | 459 | 508 | 348 | 215 | 460 |
| **J per written token** | **4.05** | 8.36 | 14.48 | 9.83 | 4.21 |
| 4070: busy %, W, fan % average / peak | 46, 144, 35 / 47 | idle | 43, 115, 35 / 43 | 100, 191, 48 / 100 | 48, 145, 36 / 45 |
| R9700 `03:00.0` | 74, 185, 42 / 50 | 78, 232, 57 / 66 | 78, 220, 53 / 59 | idle | 75, 186, 43 / 52 |
| R9700 `07:00.0` | 53, 131, 34 / 47 | 89, 265, **76 / 81** | idle | idle | 52, 129, 34 / 50 |

**Is the load shared fairly?** Yes on 1+2: 17 / 18 / 17 steps, and 75 / 79 / 80 over 40 minutes. The other setups completed too few steps to say more than that
nobody was shut out; on `nv`, client `a` got one step in 10 minutes and waited 418 s for it.

## What a switch costs

Requests of the timed part whose conversation had to be brought back. The time is the prompt time the engine reports, up to the last prompt token; median (range).

| Run | With a parked copy | Tokens read | ms | Without | Tokens read | Seconds |
|---|---:|---:|---:|---:|---:|---:|
| `12` | 53 | 911 | **1,291** (769-3,602) | 0 | | |
| `12-long` | 228 | 1,184 | **1,236** (655-3,877) | 0 | | |
| `2x` | 16 | 1,024 | 1,694 (1,012-4,034) | 11 | 158,056 | **27.6** (22.7-29.3) |
| `11` | 6 | 830 | 1,390 (1,022-3,460) | 8 | 162,819 | **54.9** (42.3-58.2) |
| `nv` | 1 | 2,823 | 4,928 | 5 | 163,219 | **76.7** (74.5-83.0) |

- **Without a copy only the first 8,674 tokens were reused,** the part that all three conversations share.
- **About 1,300 tokens per step are read again even with a copy.** Most restores continue at the last prompt's checkpoint, because the next recorded request
  contains the recorded answer, not the one this engine wrote. That is a trait of the replay; a live agent would mostly continue from the end.

## How many conversations does each setup keep?

| Run | Cache budget, MiB | One conversation in it, MiB | Parked at once, most | Conversations kept, with the live one |
|---|---:|---:|---:|---|
| `12`, `12-long` | 8,192 (the automatic maximum) | 1,933-2,660 (short ones in `12-long` from 417) | 2 | **3 of 3** |
| `2x` | 8,192 (the automatic maximum) | 2,768-3,717 | 2 | 2, sometimes 3 |
| `11` | 2,816 | 1,867-2,426 | 1 | 1 to 2 |
| `nv` | 2,816 | 2,763; the others 2,896-3,373 did not fit | 1 | 1, in the end none parked |

**The budget has to hold one conversation more than one would think.** The engine parks the leaving conversation before it takes the coming one out, so for three
conversations three copies must fit for a moment. On `2x` that is about 11 GB; the third was evicted, and it was usually the next one needed.

**Why the copies on 1+2 are smaller:** the 4070's part (14 of 48 layers) lies in the front process and **is not counted in the budget**. Also, the drafter's
K/V is not parked there, but it is on `2x` and `nv`. The RAM is still used: with three conversations 1+2 had about 10 GB less available than `2x`.

**1+2 has little room left.** Three copies of 2,660 MiB make 8.0 of 8.2 GB. In `12-long` no conversation got past 187K tokens. I expect three conversations above about
190K to run into the same evictions as `2x`; not measured.

## What are fast prompts worth with several clients?

**This plan cannot answer it for `12` against `2x`,** because only one of them kept the conversations. What can be said:

- **Keeping the conversations is worth more than any difference in prompt speed.** `2x` reads five times as many tokens per second as 1+2 does here (long prompts against short
  rests), and still got half as much done.
- `2x` spent 11 x 27.6 s, about 300 of 600 s, on whole re-reads. Without them it would probably have come close to `12`, since both decode equally fast (144 and 146 tok/s).
- **Where nothing can be kept, prompt speed decides:** `11` reads 1.4 times as fast as `nv` and completed 14 steps against 6. It also had 6 parked copies to use against 1. The
  tokens per second are equal (28), because `nv` happened to get the steps with long answers.

## The 40 minutes on 1+2

- **228 switches, every one with a parked copy,** no eviction, no skip, no error. The conversations grew from 9,844 to 187K, 138K and 180K tokens.
- **The speed held:** 120.4 tokens per second over all clients against 124.9 in the short run.
- **RAM:** MemAvailable fell from 43 to 34 GB while the conversations grew, more slowly towards the end. I see no sign of a leak, but 40 minutes with growing
  conversations cannot rule one out.
- **The longest wait for a turn** was 90 s.

## Settings that would help

| Setup | Option | Effect | Cost in RAM |
|---|---|---|---|
| `2x` | `--conversation-cache-mib 12288` | three conversations of about 180K tokens fit | about 4 GB more, 45 GB are free |
| `12` | the same | room for three longer conversations | the same, plus the 4070's parts; 34 GB are free |
| `nv` | `--conversation-cache-mib 4096` | keeps one conversation of this size reliably; today's budget is too small for most | about 1.3 GB more; leaves about 3.5 GB, 1 GB above the floor |
| `11` | the budget alone does not help | two copies need about 4.9 GB in the host plus the 4070's parts; with 2.8 GB left there is no room | |
| `11`, `nv` | `--prompt-cache 2` instead of 6 | up to about 0.5 GB less per conversation | after a change in the history more is read again |

- **None of these keeps three conversations of 150K tokens on 1+1 or the 4070.** Two of them need over 6 GB beside the 41 GB of experts in RAM; after loading 7.5 GB are available, of which
  the engine keeps 2.5 free.
- For these two setups several agents mean: shorter conversations, fewer agents, or more RAM.
- All of this is calculated from the logs, not tested.

## Events

- **None in any run:** failed requests, non-finite logits, window failures, link errors, restarts, stalls, kernel errors.
- **Driver pauses the engine reported, whole run:** `12` 23 with 24.3 s, `2x` 14 with 5.7 s, `11` 2 with 1.6 s, `nv` none, `12-long` 56 with 39.5 s (the longest 2.8 s). Parking moves
  gigabytes of RAM on 1+2, which may be why it has more; not looked into.
- The 4070's fan reached 100% in `nv`, where the card read prompts most of the time.

## Next steps

1. **Repeat `2x` with a larger cache,** and give `12` the same: only then is it a fair test of fast prompts with several clients. About 25 minutes.
2. **Count the 4070's part in the cache's budget,** or say so in the documentation: today 1+2 uses more RAM than the option states.
3. **Consider a higher automatic maximum** than 8 GB for machines with this much free RAM, or have setup write the option.

## Files

- **Runs:** `out/handoff-0172/replay-<run>/` (clients in `results/<run>/clients/`); `drive.sh`, `drive.log`; configs in `configs/`.
- **Tables:** `compare.md`, `machine.md`, `sys.md`, `pauses.md`.
- **Scripts (committed):** new `.ai/runs/0172-compare.py`. In `replay_clients.py` I corrected the count of evictions: the engine gives evictions for the budget no line of their own,
  and the tool showed 0 for `2x` instead of 12.
