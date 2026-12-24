# Report 0177

**Status: Completed, but the 16 GB half did not test what it was meant to.** Six replays in the order of `plan.txt`, every after-run check normal. GPU time: 50 of 60 minutes.
`HSA_ENABLE_SDMA=0` in every run. No build.

- **32 GB: variant `b` is the best** (14 layers, the whole K/V in VRAM on both cards). Prompts **1,408 against 1,072 tok/s (+31%)**, decode 122.6 against 123.7 (-0.9%, undecided), wall time -4.9%.
- **Both cards' streaming costs time:** the R9700's about 11% of prompt speed, the 4070's another 18%.
- **16 GB: no answer.** The server changed `--kv-resident` to **4096** on the R9700 in all three runs. `16h` and `16b` never had the K/V in VRAM.
- **This also affects earlier reports:** the simulated 16 GB runs I checked (0150 to 0174) had a window of 4,096 cells, not the 32,768 their configs say.

## 32 GB

Agent-session slice, one run each.

| | `32a` as now | `32h` | | **`32b`** | | 0174: `11-32` | 0174: `nv` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Layers on the 4070 | 15 | 15 | | 14 | | 15 | all |
| K/V window: 4070 / R9700 | 32K / 32K | 32K / all | | all / all | | 32K / 32K | 32K |
| **Prompt, tok/s** | 1,072 | 1,192 | +11% | **1,408** | **+31%** | 1,125 | 389 |
| median | 694 | 807 | | 972 | | 769 | 267 |
| **Decode, tok/s** | 123.7 | 125.5 | +1.4% | 122.6 | -0.9% | 122.4 | 111.3 |
| Thinking / tool calls | 96.3 / 128.0 | 102.3 / 129.5 | | 95.3 / 126.8 | | 94.0 / 128.0 | 90.5 / 116.9 |
| **Wall time, s** | 421 | 410 | -2.6% | 400 | -4.9% | 414 | 556 |
| First token, median, s | 0.80 | 0.68 | | 0.58 | | 0.75 | 1.87 |
| Warm-up, 171K tokens, tok/s | 3,959 | 4,124 | | 4,079 | | 4,083 | 2,013 |
| ms per window / tokens per window | 26.5 / 3.26 | 26.4 / 3.29 | | 27.9 / 3.41 | | 26.6 / 3.25 | 28.5 / 3.16 |

- **`32a` was 4.6% slower in prompts than the same config in report 0174.** Against that run `b` still gains 25%.
- **Against the 4070 alone** `b` reads prompts 3.6 times as fast and decodes 10% faster.
- **Decode:** all differences are undecided. `b`'s windows are 5% longer; it got more tokens per window in this run, which hides part of that.
- **The long warm-up prompt** shows no clear gain. Its driver pauses differ (20.6, 7.3 and 10.1 s).

**Prompt time by length,** median ms:

| Tokens read (prompts per run) | `32a` | `32h` | `32b` | 0174: `11-32` | `nv` |
|---|---:|---:|---:|---:|---:|
| under 300 (31-34) | 505 | 431 | **319** | 492 | 1,174 |
| 300 to 800 (24) | 710 | 610 | **520** | 692 | 1,806 |
| 800 to 2,000 (8) | 1,004 | 906 | **824** | 961 | 3,298 |
| over 2,000 (16) | 1,680 | 1,629 | **1,451** | 1,625 | 4,820 |

**Which card's streaming costs the time?** Per prompt about 0.05 to 0.1 s for the R9700 (`h` against `a`) and 0.08 to 0.18 s for the 4070 (`b` against `h`, with one layer less there).

### What `b` pays

| | `32a` | `32h` | `32b` |
|---|---:|---:|---:|
| Slots on the 4070, held of needed | 7,680 of 7,680 | 7,680 of 7,680 | **7,130 of 7,168** |
| Slots on the R9700 | 15,530 of 16,896 | 14,349 of 16,896 | 14,450 of 17,408 |
| Experts without a slot | 1,366 | 2,547 | 2,996 |
| Expert hits in decode, % | 99.8 | 99.6 | 99.5 |
| VRAM free, MiB: 4070 / R9700 | 593 / 442 | 593 / 444 | 725 / 442 |
| **CPU, % average / peak** | 24 / 55 | 34 / 57 | **57 / 89** |
| CPU expert time, ms per layer and window | 0.03 | 0.09 | 0.12 |
| CPU, W | 63 | 76 | 87 |
| MemAvailable, lowest, MiB | 5,896 | 6,590 | 5,941 |
| Swap peak, MiB | 2,777 | 1,093 | 1,090 |

- **The whole K/V costs the R9700 1,181 slots,** more than the 900 estimated.
- **`b`'s CPU load is the open point:** above 80% for 42 s of the run, never in `a` and `h`. The 4070 is 38 experts short. Report 0174 saw the same jump in CPU load when the 4070 could not hold all its
  experts (16 and 17 layers). `--expert-cache 7168` for the front stage would need about 55 MiB of the 725 free; not tested.

## 16 GB: what really ran

| | `16a` | `16h` | `16b` | 0174: `11-16` | 0174: `nv` |
|---|---:|---:|---:|---:|---:|
| K/V window asked: 4070 / R9700 | 32K / 32K | 32K / all | all / all | 32K / 32K | 32K |
| **K/V window in the log** | **4K / 4K** | 32K / **4K** | **4K / 4K** | 4K / 4K | 32K |
| Layers on the 4070 | 15 | 15 | 14 | 15 | all |
| Prompt, tok/s (median) | 859 (637) | 846 (618) | 833 (558) | 853 (645) | 389 (267) |
| Decode, tok/s | 114.1 | 116.6 | 111.6 | 112.7 | 111.3 |
| Thinking / tool calls | 87.7 / 120.4 | 90.8 / 120.7 | 87.9 / 118.0 | 89.5 / 117.3 | 90.5 / 116.9 |
| Wall time, s | 426 | 435 | 445 | 473 | 556 |
| Warm-up, tok/s | 3,484 | 3,429 | 3,501 | 3,601 | 2,013 |
| First token, median, s | 0.84 | 0.88 | 0.92 | 0.88 | 1.87 |
| Prompt ms: under 300 / 300-800 | 620 / 782 | 594 / 819 | 584 / 853 | 600 / 813 | 1,174 / 1,806 |
| 800-2,000 / over 2,000 | 1,274 / 2,448 | 1,339 / 2,420 | 1,436 / 2,487 | 1,334 / 2,445 | 3,298 / 4,820 |
| Slots on the 4070 | 7,680 of 7,680 | 7,680 of 7,680 | 7,168 of 7,168 | 7,680 of 7,680 | 5,499 of 24,576 |
| Slots on the R9700 | 6,519 of 16,896 | 6,519 of 16,896 | 6,566 of 17,408 | 6,519 of 16,896 | - |
| VRAM free on the 4070, MiB | 679 | 593 | 1,443 | 679 | 295 |
| CPU, % / its expert time, ms per layer and window | 42 / 1.28 | 42 / 1.33 | 42 / 1.31 | 43 / 1.27 | 39 / 5.33 |
| MemAvailable, lowest / swap peak, MiB | 3,950 / 1,087 | 3,559 / 1,084 | 3,480 / 1,082 | 4,612 / 1,276 | 8,324 / 2,667 |

- **What it does show:** 32K instead of 4K on the 4070 alone (`h` against `a`) changes nothing measurable (prompts -1.5%, decode +2.2%). 14 against 15 layers (`b` against `a`) is about equal too
  (-3.1%, -2.2%).
- **The logs complain:** "OVERFLOW (too few resident cells)" 80 to 85 times per run, only 81% of the K/V blocks found in VRAM, about 19 GB read from RAM.

### Why: the server checks the wrong card

I reproduced it without starting an engine. `fit_start` in `strata_control/vram_fit.py` (vanilla) lowers `--kv-resident` when one card is short of VRAM.

1. The server asks which hardware the PC has and gets "cuda", because there is an NVIDIA card. It then takes the **4070's 16,376 MiB** as the size of the card.
2. It subtracts the **R9700's** options from that, here the 16,550 MiB reserve that simulates 16 GB. Nothing is left, so it writes the smallest window, 4,096.
3. At 32 GB the reserve is 300, so nothing changes there.

- **Who is affected beside the simulation?** Calculated with setup's reserve of 700 MiB: a 12 or 16 GB NVIDIA card is not, an **8 GB NVIDIA card is**, whatever AMD card is beside it. With two AMD cards the check is
  skipped.
- **So a real 16 GB AMD card would run with the 32K window.** Our 16 GB figures, report 0174's "on par" included, come from a smaller window and somewhat more expert slots than a user gets. I cannot say in
  which direction that moves them.

## What setup should write for 1+1

- **32 GB: `b`,** that is 14 layers and no `--kv-resident`, with `--expert-cache 7168` for the 4070. **One run of exactly that config first:** setup also puts the picture reader on the R9700 and
  reserves 700 MiB. That cost 1,009 slots in report 0175, on top of the K/V's.
- **16 GB: leave it as it is** until it is tested.

## Next steps

1. **Fix the server's check for MixedGPU:** use the AMD card's size with the host's options, or skip it when `--front-exe` is there.
2. **Then repeat the 16 GB runs,** `16a` included, since its window changes too. A workaround for `16b` without the fix: `"user_args": ["--kv-resident", "0"]` keeps the 0 (checked on the arguments only). It does not
   work for `16h`: it also removes the front stage's `--kv-resident` and leaves a broken `--front-arg`.
3. **The 32 GB confirmation run** above.

## Machine and events

| | `32a` | `32h` | `32b` | `16a` | `16h` | `16b` |
|---|---:|---:|---:|---:|---:|---:|
| 4070: busy %, W, fan % average / peak | 30, 91, 30 / 40 | 31, 92, 30 / 39 | 27, 87, 30 / 34 | 27, 85, 30 / 34 | 28, 86, 30 / 32 | 28, 83, 30 / 33 |
| R9700 `03:00.0` | 76, 200, 44 / 51 | 76, 202, 46 / 60 | 76, 200, 46 / 61 | 79, 192, 44 / 61 | 78, 193, 45 / 59 | 79, 194, 45 / 61 |
| J per token | 3.87 | 3.93 | 3.98 | 4.58 | 4.48 | 4.66 |
| Driver pauses, whole run: number, s (longest) | 7, 27.0 (11.7) | 16, 20.3 (6.5) | 6, 12.3 (8.4) | 5, 14.7 (9.3) | 13, 16.8 (10.5) | 2, 7.9 (5.9) |
| of these in the timed part, s | 6.4 | 13.0 | 2.2 | 3.2 | 6.2 | 2.0 |

- **None:** non-finite logits, window failures, link errors, restarts, stalls, kernel errors, failed requests, prompt mismatches.
- **Different K/V values in the two processes** (`h`) ran without a fault.
- **Low-VRAM warning** in all three 32 GB runs (366 to 368 MiB free), as in report 0174: the config's 300 MiB reserve.
- **Hottest junction:** 97 to 100 C on `03:00.0`.

## Files

- **Runs:** `out/handoff-0177/replay-<run>/`; `drive.sh`, `drive.log`; configs in `configs/`.
- **Tables:** `summary-0177.md`, `replay-summary.md`, `prompts.txt`, `sys.md`.
- **Script (committed):** `.ai/runs/0177-prompts.py`.
