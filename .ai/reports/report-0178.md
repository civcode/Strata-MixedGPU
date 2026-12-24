# Report 0178

**Status: Completed.** Setup without a build, four replays in the order of `plan.txt`, every after-run check normal. GPU time: 33 of 40 minutes. `HSA_ENABLE_SDMA=0` in every run.

- **32 GB: the fixed cache lowers the CPU load from 57 to 37%** and keeps the speed: prompts 1,432 against 1,408 tok/s, decode 128.0 against 122.6.
- **Setup's own config (`s32`) meets the rule:** prompts 1,413 tok/s (at least 1,300), decode 126.3 (at least 119), CPU 40.5% (at most 45). **`chat/setup-1plus1-kv` is merged** (`adadef797`).
- **16 GB with a real card's window: still on par or better than the 4070 alone in decode,** 118.1 against 111.3 (+6%).
- **16 GB with the whole K/V in VRAM pays off:** prompts +15%, decode equal, 2 GB more RAM free. My recommendation is to let setup write it, after one run with the picture reader.

## 32 GB

Agent-session slice, one run each; differences within about 3% are undecided. `32a`, `32h` and `32b` are report 0177's.

| | `32a` | `32h` | `32b` | **`32p`** | **`s32`** (setup) |
|---|---:|---:|---:|---:|---:|
| Layers on the 4070 | 15 | 15 | 14 | 14 | 14 |
| K/V window: 4070 / R9700 | 32K / 32K | 32K / all | all / all | all / all | all / all |
| Expert cache on the 4070 | auto | auto | auto | 7168 | 7168 |
| **Prompt, tok/s** (median) | 1,072 (694) | 1,192 (807) | 1,408 (972) | **1,432 (1,097)** | **1,413 (998)** |
| **Decode, tok/s** | 123.7 | 125.5 | 122.6 | **128.0** | **126.3** |
| Thinking / tool calls | 96.3 / 128.0 | 102.3 / 129.5 | 95.3 / 126.8 | 99.8 / 132.4 | 96.2 / 132.3 |
| Wall time, s | 421 | 410 | 400 | 383 | 398 |
| First token, median, s | 0.80 | 0.68 | 0.58 | 0.55 | 0.55 |
| Warm-up, 171K tokens, tok/s | 3,959 | 4,124 | 4,079 | 4,322 | 4,217 |
| Prompt ms: under 300 tokens | 505 | 431 | 319 | 322 | 335 |
| 300 to 800 | 710 | 610 | 520 | 491 | 498 |
| 800 to 2,000 | 1,004 | 906 | 824 | 882 | 841 |
| over 2,000 | 1,680 | 1,629 | 1,451 | 1,414 | 1,397 |
| **CPU, % average / peak** | 24 / 55 | 34 / 57 | 57 / 89 | **37 / 57** | **41 / 56** |
| CPU package, W | 63 | 76 | 87 | 79 | 83 |
| Slots on the 4070, held of needed | 7,680 of 7,680 | 7,680 of 7,680 | 7,130 of 7,168 | **7,168 of 7,168** | **7,168 of 7,168** |
| Slots on the R9700 | 15,530 of 16,896 | 14,349 of 16,896 | 14,450 of 17,408 | 14,450 of 17,408 | 13,441 of 17,408 |
| Experts without a slot | 1,366 | 2,547 | 2,996 | 2,958 | 3,967 |
| Expert hits in decode, % | 99.8 | 99.6 | 99.5 | 99.5 | 99.2 |
| VRAM free, MiB: 4070 / R9700 | 593 / 442 | 593 / 444 | 725 / 442 | 673 / 442 | 673 / 842 |
| J per token | 3.87 | 3.93 | 3.98 | 3.88 | 3.96 |

- **Did the fixed cache lower the CPU load?** Yes, by 20 points; `32p` is still 13 points above `32a`, about where `32h` is, because the R9700 is about 3,000 experts short.
- **The peaks are gone:** `32b` was above 60% for 241 s, `32p` and `s32` never.
- **The missing 38 experts cost waiting, not computing:** the time the CPU computes experts is the same (0.11 and 0.12 ms per layer and window). In `32b` 19 logical CPUs were 20 to 80% busy, in `32p` 7.
  That fits the 4070 process's worker threads waking up and spinning for a few experts; I did not measure it per process.
- **Decode:** `32p` is 4.4% above `32b`, with windows 6% shorter (26.2 against 27.9 ms). One run each, so I would not count on the size of that gain.

### What the picture reader and the 700 MiB reserve cost

`s32` against `32p`:

- **Slots:** 1,009 fewer on the R9700, the same number as in report 0175.
- **CPU:** 41 against 37%, 4 W more.
- **Speed:** prompts -1.4%, decode -1.3%, both undecided.
- **In return** the warning about too little free VRAM is gone (366 MiB in `32p`).

`s32` also lacks some tuning and debug variables of the tested config (list below), so this is not the picture reader and the reserve alone.

## 16 GB

Simulated on the 32 GB card with a reserve of 16,550 MiB. **The windows are right this time:** `16a`'s log says "KV streaming: 32768 of 262144 cells" for both cards, `16p` and both 32 GB runs have no such line.

| | 0177: `16a` | **`16a`** | **`16p`** | `16p` against `16a` | 0174: `nv` |
|---|---:|---:|---:|---:|---:|
| Layers on the 4070 | 15 | 15 | 14 | | all |
| K/V window on both cards | 4K | 32K | all | | 32K |
| **Prompt, tok/s** (median) | 859 (637) | 838 (612) | **967 (711)** | **+15% (+16%)** | 389 (267) |
| **Decode, tok/s** | 114.1 | 118.1 | 118.9 | +0.7% | 111.3 |
| Thinking / tool calls | 87.7 / 120.4 | 93.6 / 122.2 | 92.4 / 124.3 | | 90.5 / 116.9 |
| Wall time, s | 426 | 460 | 459 | | 556 |
| Tokens written | 35,408 | 40,358 | 41,914 | | 37,530 |
| First token, median, s | 0.84 | 0.91 | **0.75** | -17% | 1.87 |
| Warm-up, tok/s | 3,484 | 3,570 | 3,529 | -1% | 2,013 |
| Prompt ms: under 300 tokens | 620 | 618 | **427** | -31% | 1,174 |
| 300 to 800 | 782 | 852 | **680** | -20% | 1,806 |
| 800 to 2,000 | 1,274 | 1,339 | 1,216 | -9% | 3,298 |
| over 2,000 | 2,448 | 2,457 | 2,319 | -6% | 4,820 |
| Slots on the 4070 | 7,680 of 7,680 | 7,680 of 7,680 | 7,168 of 7,168 | | 5,499 of 24,576 |
| Slots on the R9700 | 6,519 of 16,896 | 6,369 of 16,896 | 5,252 of 17,408 | -1,117 | - |
| Expert hits in decode, % | 93.4 | 92.9 | 89.9 | | 78.7 |
| CPU expert time, ms per layer and window | 1.28 | 1.35 | 1.94 | | 5.33 |
| CPU, % average / peak | 42 / 57 | 42 / 56 | 44 / 57 | | 39 / 57 |
| CPU package, W | 91 | 91 | 97 | | 102 |
| VRAM free on the 4070, MiB | 679 | 593 | 673 | | 295 |
| MemAvailable, lowest, MiB | 3,950 | 4,285 | **6,371** | +2,086 | 8,324 |
| J per token | 4.58 | 4.37 | 4.31 | | 4.16 |

- **Is 1+1 at 16 GB still on par in decode?** Yes: 6% above the 4070 alone, and it reads prompts 2.2 times as fast (`16p`: 2.5 times). `nv` is from an earlier session.
- **The small window did little harm to the earlier figures:** against report 0177's `16a`, prompts -2.5% and decode +3.5%. The "OVERFLOW" lines are gone (80 before), and 95% of the K/V blocks were found in VRAM instead of 81%.
- **The whole K/V costs the R9700 about 1,100 slots.** The CPU then computes more experts, which does not show in decode or energy.
- **Wall times** follow the number of tokens written and are no measure here.

### What setup should write at 16 GB

**14 layers, no `--kv-resident`, `--expert-cache 7168` on the 4070,** the same as at 32 GB. No change made. **One run first:** `16p` had no picture reader on the card and a 300 MiB reserve. With setup's values about
4,240 of 17,408 slots would be left (calculated from `s32`'s 1,009), and nobody has measured decode there. The simulated config: a reserve of 16,950 MiB and vision on the GPU.

## Setup

- **CPU tests:** 145 of 145 in the clone, and again on the release branch after the merge.
- **No build:** the source hash of `chat/setup-1plus1-kv` is the one both engines were built from. Setup said "already built" for both, and the binaries are unchanged. It took under 1 s.
- **Model, pack and drafter files:** none downloaded, changed, added or deleted. Only the bookkeeping file `mtp/tensors/verified.json` was rewritten, with the same size.
- **It wrote what the handoff expects:** 14 layers, `--expert-cache 7168`, no `--kv-resident`, "KV streaming off: the cards hold the whole KV cache".
- **A user still sees** the warning "256K with IQ3_XXS needs ~70 GB of RAM by setup's estimate ... this PC has 60". The lowest MemAvailable in `s32` was 6.5 GB.
- **The clone** stays on `chat/setup-1plus1-kv` with the new run config; the one from report 0176 is in `out/handoff-0178/setup/`.

**What `0178-configs.py` printed:**

```
32p: 14 layers, --kv-resident 0, reserve 300, 4070 cache 7168
s32: 14 layers, --kv-resident -, reserve 700, 4070 cache 7168
16a: 15 layers, --kv-resident 32768, reserve 16550, 4070 cache auto
16p: 14 layers, --kv-resident 0, reserve 16550, 4070 cache 7168
```

| `s32` against `32p` | Tested | Setup |
|---|---|---|
| `--kv-resident` | 0 | - |
| `--vram-reserve-mib` | 300 | 700 |
| Vision on the GPU | no | yes |
| `--mtp-max-t`, `--lookup-max-t` | 4, 6 | - |
| Drafter on the 4070 by | `STRATA_MTP_STAGE0=1` | `STRATA_MIXED_FRONT_DRAFTER=1` |
| `STRATA_MIXED_CHAIN_GATE`, `STRATA_MIXED_FRONT_PRIO` | 1, 1 | - |
| `STRATA_PIPELINE_THETA`, `STRATA_PIPELINE_DEBUG` | 0.4, 1 | - |
| `STRATA_DECODE_TIMING`, `STRATA_SPLIT_TIMING`, `STRATA_WINDOW_WAIT_MS` | 1, 1, 120000 | - |
| `--expert-profile` | the file of `out/handoff-0127/mixed` | the clone's |

Without `STRATA_DECODE_TIMING` there is no time per window for `s32`.

## Machine and events

Timed part, unless stated.

| | `32p` | `s32` | `16a` | `16p` |
|---|---:|---:|---:|---:|
| 4070: busy %, W, fan % average / peak | 26, 90, 30 / 41 | 27, 90, 30 / 38 | 27, 86, 30 / 34 | 24, 83, 30 / 33 |
| R9700 `03:00.0` | 78, 209, 46 / 52 | 78, 211, 48 / 60 | 78, 193, 45 / 60 | 81, 200, 46 / 61 |
| Hottest junction, whole run, C | 95 | 98 | 99 | 100 |
| Driver pauses, whole run: number, s | 1, 0.6 | 2, 0.6 | 2, 4.0 | 0 |
| MemAvailable, lowest, MiB | 6,213 | 6,546 | 4,285 | 6,371 |
| Swap peak, MiB | 977 | 977 | 2,373 | 985 |

- **None:** non-finite logits, window failures, link errors, restarts, stalls, kernel errors, failed requests, prompt mismatches.
- **Driver pauses** were all in the warm-up prompt, none in the timed part. Report 0177's runs had 2 to 13 s there, which may explain part of the small differences to them.
- **`16a` used 9.3 GB of swap for a moment** while loading (10 s after the start), 2.4 GB from 28 s on. Report 0177's `32a` had a smaller peak at the same point. The runs with the whole K/V in VRAM had none.

## Files

- **Runs:** `out/handoff-0178/replay-<run>/`; `drive.sh`, `drive.log`; configs in `configs/`, setup's in `setup/`.
- **Tables:** `summary-0178.md`, `replay-summary.md`, `prompts.txt`, `sys.md`.
- **Script (committed):** `.ai/runs/0178-prompts.py`.
