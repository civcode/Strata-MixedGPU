# Report 0176

**Status: Completed.** Fresh clone at `22bdb5755`, setup, three replays in the order of `plan.txt`, every after-run check normal. The rule was met, `chat/setup-kv0` is merged (`ed88818cb`).
GPU time: 21 of 30 minutes. `HSA_ENABLE_SDMA=0` in every run.

**The cause: `--kv-resident 32768`, which keeps most of the context's K/V in RAM, makes every prompt about 0.2 to 0.35 s slower.** Changing only this option moves the loss both ways:

- setup's config with 0 reads **1,518 tok/s** (rule: at least 1,440), as fast as the tested one (1,515);
- the tested config with 32768 reads **1,128 tok/s** (rule: at most 1,300), as slow as setup's (1,114).

`HIP_FORCE_DEV_KERNARG=0` changes nothing (1,123). With 0 fixing it alone, split 31 and the 700 MiB reserve cost nothing either.

## The replays

Agent-session slice, one run each. `t12` and `s12` are report 0175's, the same day.

| | `t12` tested | **`s12-kv0`** | `s12` setup | `t12-kv32` | `s12-karg` |
|---|---:|---:|---:|---:|---:|
| `--kv-resident` | 0 | 0 | 32768 | 32768 | 32768 |
| **Prompt, tok/s** (median) | 1,515 (1,042) | **1,518 (1,144)** | 1,114 (714) | 1,128 (766) | 1,123 (791) |
| Decode, tok/s | 149.6 | 148.4 | 146.5 | 142.3 | 146.7 |
| Thinking / tool calls | 110.2 / 154.7 | 109.7 / 154.3 | 109.1 / 152.4 | 105.0 / 150.1 | 107.2 / 151.8 |
| Warm-up, 171K tokens, tok/s | 6,523 | 6,370 | 5,657 | 5,512 | 5,527 |
| First token, median, s | 0.57 | 0.55 | 0.74 | 0.76 | 0.74 |
| Wall time, s | 352 | 348 | 363 | 386 | 365 |
| All prompts of the slice, s | 48.0 | 47.8 | 65.2 | 64.3 | 64.6 |
| Drafts accepted, % | 86 | 87 | 87 | 87 | 87 |
| J per token | 4.11 | 4.14 | 4.36 | 4.37 | 4.36 |

- **Decode:** `s12-kv0` is 0.8% behind `t12`: undecided. The three runs with 32768 are 2 to 5% behind `t12`; `t12-kv32`'s 5% include 18.8 s of driver pauses, so I would not state a figure for decode.
- **Warm-up:** 32768 also costs 13 to 15% on one long prompt.

**Prompt time by length,** median ms. The medians hide small differences in which short prompts each run had.

| Tokens read (prompts per run) | `t12` | `s12-kv0` | `s12` | `t12-kv32` | `s12-karg` |
|---|---:|---:|---:|---:|---:|
| under 300 (30-34) | 314 | 317 | 529 | 523 | 524 |
| 300 to 800 (24) | 496 | 490 | 677 | 700 | 682 |
| 800 to 2,000 (8) | 753 | 753 | 1,032 | 946 | 993 |
| over 2,000 (16) | 1,282 | 1,297 | 1,635 | 1,601 | 1,670 |

## Memory with 0 and 32768

Every expert has a slot in all five runs; the drafter is on the 4070.

| | `s12-kv0` | `s12`, `s12-karg` | `t12` | `t12-kv32` |
|---|---:|---:|---:|---:|
| `--kv-resident` | 0 | 32768 | 0 | 32768 |
| Slots: 4070 / first / second R9700 | 7,168 / 8,704 / 8,704 | the same | 7,168 / 9,216 / 8,192 | the same |
| VRAM free, MiB: 4070 | **477** | 1,175 | 477 | 1,175 |
| R9700s | 10,898 / 9,136 | 11,548 / 10,016 | 9,648 / 10,386 | 10,528 / 11,036 |
| MemAvailable after loading, MiB | 48,751 | 45,226; 45,493 | 48,656 | 45,244 |
| MemAvailable, lowest, MiB | 46,162 | 42,820; 42,798 | 46,148 | 43,070 |

0 needs 650 to 880 MiB more on each R9700 and 700 MiB more on the 4070, and saves about 3.4 GB of RAM. The 4070 then has 477 MiB left, as in every 1+2 run of the tested config so far.

## The conversation cache

All three logs name **11,520 MiB** (report 0175's engine: 8,192).

- **What the rule gives:** 40% of the free RAM above the 2.5 GB floor reaches the 16,384 MiB maximum from 42.5 GB free. The host's share is 34 of 48 layers: 11,605, in steps of 256: 11,520. It fits.
- **The free RAM at that moment is not in the log.** 44 to 48 GB were available right after loading, above the 42.5 GB in all three runs.
- **Not tested:** filling it. One conversation at a time ran here.

## Build, tests, setup

- **CPU tests:** 2 of 2 on each backend (`test_cache_budget` is in the first), 143 of 143 Python tests, `check_off_is_vanilla.py` 13 of 13. After the merge again: 143 and 13 of 13.
- **Setup:** 4 min 25 s with the builds. **The RAM warning is gone.** The config is the same as report 0175's `s12`.
- **After the merge:** setup in the pulled clone took 1 s. Its config has no `--kv-resident`; everything else is the same, compared key by key. I did not start this config: `s12-kv0` ran with `--kv-resident 0`
  written out, which `0176-configs.py` treats as the same thing.
- **Model, pack and drafter files:** nothing downloaded, changed, added or deleted; only `verified.json` was rewritten.
- **One message is now wrong on 1+2:** setup still says "KV streaming on: the context's KV cache lives in RAM (3.6 GB), more experts fit in VRAM", and then leaves the option out.

## Events

- **None:** non-finite logits, window failures, link errors, restarts, stalls, kernel errors, failed requests, prompt mismatches.
- **Driver pauses, whole run:** `s12-kv0` 18 (8.2 s, the longest 2.5), `t12-kv32` 13 (25.5 s, 6.3), `s12-karg` 16 (11.5 s, 4.3). `s12` had one of 0.1 s and is just as slow, so they are not the cause.
- **Hottest junction:** 108 C on `07:00.0` in `s12-karg`, 105 C there in `t12-kv32`, 91 C in `s12-kv0`.

## Next steps

1. **Setup's K/V message:** leave it out where the option is left out.
2. **Three agents with the automatic cache** would confirm the 11,520 MiB under load, when a client run is due anyway.
3. **Not looked at: 1+1.** Setup keeps 32768 there because VRAM is short. Whether prompts lose there too, and what 0 would cost in expert slots, is open.

## Files

- **Runs:** `out/handoff-0176/replay-<run>/`; `drive.sh`, `drive.log`; setup's logs, both configs and the file lists in `setup/`; `ctest-hip.log`, `ctest-cuda.log`.
- **Tables:** `configs.txt`, `summary-0176.md`, `sys.md`.
