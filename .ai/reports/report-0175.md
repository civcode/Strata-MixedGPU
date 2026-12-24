# Report 0175

**Status: Completed.** Fresh clone at `31293707e`, setup twice, all six runs in the order of `plan.txt`, every after-run check normal, no failed request. GPU time: 53 of 75 minutes.
`HSA_ENABLE_SDMA=0` in every run.

- **1+1: yes, setup's config is as fast as the tested one** (32 GB): decode 125.4 against 125.5 tok/s, prompts 1,115 against 1,116.
- **1+2: decode yes, prompts no.** Decode 146.5 against 149.6 (-2.1%, undecided), but prompts **1,114 against 1,515 tok/s (-26%)**. Every short prompt takes about 0.2 s longer.
  `--kv-resident 32768` is my first suspect; not isolated.
- **Three agents, both with room: a draw.** 1+2 did 60 steps with 117 tokens/s, two R9700s 63 steps with 114. Both kept all three conversations. Report 0172's lead of 1+2 (52 against 26) came
  from the cache limit alone.

## Is what setup writes as fast?

Agent-session slice, one run each. The last two columns are report 0174's `b-late` runs of the tested configs.

| | `t12` tested | `s12` setup | | `t11` tested | `s11` setup | | 0174: `12` | 0174: `11-32` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Decode, tok/s** | 149.6 | 146.5 | -2.1% | 125.5 | 125.4 | -0.1% | 150.0 | 122.4 |
| Thinking / tool calls | 110.2 / 154.7 | 109.1 / 152.4 | | 95.5 / 130.1 | 96.4 / 129.5 | | 110.4 / 154.8 | 94.0 / 128.0 |
| **Prompt, tok/s** (median) | 1,515 (1,042) | **1,114 (714)** | **-26%** | 1,116 (744) | 1,115 (781) | -0.1% | 1,542 (1,145) | 1,125 (769) |
| Warm-up, 171K tokens, tok/s | 6,523 | 5,657 | **-13%** | 4,293 | 4,071 | -5% | 6,515 | 4,083 |
| First token, median, s | 0.57 | 0.74 | +31% | 0.78 | 0.72 | -7% | 0.52 | 0.75 |
| Wall time, s | 352 | 363 | +3% | 415 | 413 | -1% | 349 | 414 |
| Drafts accepted, % | 86 | 87 | | 82 | 82 | | 86 | 82 |

- **The merged engine reproduces report 0174:** `t12` -0.2% decode, `t11` +2.6%.
- **`s11`'s slower warm-up** had 11.2 s of driver pauses in it, `t11`'s had none. I do not count it against the config.
- **`s12`'s loss is close to a fixed cost per prompt:** all prompts of the slice together took 65.2 s instead of 48.0, over about 80 prompts. On prompts of equal length: 292 against 514 ms (under 300
  tokens), 510 against 673 (about 750), 2,063 against 2,406 (one of 5,011).
  - Of the differences below, `--kv-resident` changes the prompt path most directly. It is the same in `t11` and `s11`, which are equal.
  - Not excluded: the split at layer 31 instead of 32, the reserve, `HIP_FORCE_DEV_KERNARG`.
  - The driver is not the cause: 0.1 s of pauses in `s12`, 2.4 s in `t12`.
- **It buys nothing here:** all experts have a slot without it, 9.6 and 10.4 GB stay free on the R9700s, and it takes about 3.3 GB more RAM.

## Setup

- **CPU tests in the clone:** 142 of 142; `check_off_is_vanilla.py` 13 of 13.
- **Time:** 4 min 26 s with both engines and the picture reader built; 1 s for the second run.
- **Model, pack and drafter files:** none downloaded, changed, added or deleted (size, times and inode of every file compared). Only the bookkeeping file `verified.json` was rewritten.
- **Both configs have everything the handoff expected:** 14 and 15 layers, so the 4070 was not taken to drive a display.
- **MixedGPU messages:** "layers 0-13 on NVIDIA GeForce RTX 4070 Ti SUPER (CUDA), the rest on 2x AMD Radeon RX 9070 series / AI PRO R9700 (gfx1201) (32 GB) (HIP); one request at a time;
  experimental"; in the second run layers 0-14 and one AMD card. Before it, the hint about 15 and 14 tested layers.
- **Two warnings a user will see:**
  - "256K with IQ3_XXS needs ~70 GB of RAM by setup's estimate ... this PC has 60 ... 128K is the recommended size". For 1+2 this is wrong: the experts are not copied to RAM and
    42.8 GB stayed available.
  - No hipBLASLt tuning table for version 100401, so plain hipBLAS is used.

### Differences from the tested configs

As `0175-configs.py` prints them. The two `expert-profile.bin` files are identical.

| `s12` against `t12` | Tested | Setup |
|---|---|---|
| `--kv-resident` | 0 | 32768 |
| `--vram-reserve-mib` | 500 | 700 |
| `layer_split` | 32 | auto (chose 31) |
| `HIP_FORCE_DEV_KERNARG` | 0 | - |
| `STRATA_WINDOW_WAIT_MS`, `STRATA_DECODE_TIMING` | 120000, 1 | - |
| `draft_vocab` | cjk | - (the file is the cjk one) |

| `s11` against `t11` | Tested | Setup |
|---|---|---|
| `--vram-reserve-mib` | 300 | 700 |
| Vision on the GPU | no | yes |
| `--mtp-max-t`, `--lookup-max-t` | 4, 6 | - (the engine reports the same values) |
| Drafter on the 4070 by | `STRATA_MTP_STAGE0=1` | `STRATA_MIXED_FRONT_DRAFTER=1` |
| `STRATA_MIXED_CHAIN_GATE`, `STRATA_MIXED_FRONT_PRIO` | 1, 1 | - |
| `STRATA_PIPELINE_THETA`, `STRATA_PIPELINE_DEBUG` | 0.4, 1 | - |
| `STRATA_WINDOW_WAIT_MS`, `STRATA_DECODE_TIMING`, `STRATA_SPLIT_TIMING` | 120000, 1, 1 | - |
| `draft_vocab` | cjk | - |

### What the engines loaded

| | `t12` | `s12` | `t11` | `s11` |
|---|---:|---:|---:|---:|
| Slots on the 4070, held of needed | 7,168 of 7,168 | 7,168 of 7,168 | 7,680 of 7,680 | 7,680 of 7,680 |
| First R9700 | 9,216 of 9,216 | 8,704 of 8,704 | 15,530 of 16,896 | **14,521 of 16,896** |
| Second R9700 | 8,192 of 8,192 | 8,704 of 8,704 | - | - |
| Drafter | 4070 | 4070 | 4070 | 4070 |
| VRAM free, MiB: 4070 / R9700s | 477 / 9,648 / 10,386 | 1,175 / 11,548 / 10,016 | 593 / 442 | 593 / 844 |
| MemAvailable, lowest, MiB | 46,148 | 42,820 | 4,543 | 4,697 |

`s11` holds 1,009 experts fewer because of the picture reader on the card and the larger reserve. That raises the CPU load from 25 to 33% but costs no speed here. In return `t11`'s warning about too
little free VRAM (366 MiB) is gone.

## Three agents at once

10 minutes, the same three recordings. Both new runs with `--conversation-cache-mib 12288`, report 0172's with the automatic 8 GB.

| | **`m12`** (1+2) | **`m2x`** (2x R9700) | 0172: `12` | 0172: `2x` |
|---|---:|---:|---:|---:|
| **Steps completed** | 60 | 63 | 52 | 26 |
| Steps per client a / b / c | 16 / 20 / 24 | 20 / 21 / 22 | 17 / 18 / 17 | 8 / 8 / 10 |
| **Tokens written per second, all clients** | 117.2 | 114.5 | 124.9 | 66.1 |
| First token, s: median / 90% | 11.2 / 44.5 | 11.2 / 46.1 | 15.8 / 44.1 | 48.5 / 100.4 |
| Waiting for a turn, s: median / 90% | 9.7 / 43.2 | 9.4 / 45.0 | 14.4 / 43.2 | 36.4 / 77.7 |
| Decode tok/s while writing | 143.1 | 137.0 | 146.3 | 144.1 |
| Prompt tok/s while reading | 962 | 1,154 | 1,103 | 5,262 |
| Prompt tokens read | 97,004 | 107,319 | 93,177 | 1,572,800 |
| of them read again | 82,027 | 90,123 | 78,726 | 1,570,057 |
| Seconds spent reading | 101 | 93 | 84 | 299 |
| Parked / skipped / evicted / restored | 64 / 0 / 0 / 62 | 66 / 0 / 0 / 64 | 56 / 0 / 0 / 54 | 30 / 0 / **12** / 17 |
| A switch with a parked copy, s | 1.39 | 1.17 | 1.29 | 1.69 |
| Driver pauses, timed part, s (longest) | **38.2** (6.0) | 7.6 (0.9) | - | - |
| MemAvailable, lowest, MiB | 35,110 | 41,443 | 34,536 | 44,883 |
| J per written token | 4.23 | 4.46 | 4.05 | 8.36 |

- **Does each keep all three?** Yes: every switch in both runs found its parked copy.
- **No winner:** `m2x` +5% steps, `m12` +2.4% tokens per second. The two served a different mix of steps, so neither difference means much.
- **1+2 lost up to 38 s to driver pauses,** two R9700s 8 s. Without them 1+2 might be slightly ahead; that is an estimate, not a measurement. Report 0172 also saw more pauses on 1+2 when it parks.
- **What are fast prompts worth then?** Little. With all copies kept, reading takes 16 to 17% of the time, in pieces of about 800 tokens. Two R9700s read those 20% faster and gained 8 s in 10 minutes. One
  lost conversation costs 28 s (report 0172).

## The automatic maximum of the conversation cache: a proposal

**Raise it from 8,192 to 16,384 MiB;** keep the rule beside it (40% of the free RAM above the 2.5 GB floor).

| | `m12` | `m2x` |
|---|---:|---:|
| One conversation in the budget, MiB | 1,933-2,830 | 2,768-3,855 |
| Most held at once, during a switch, MiB | 7,380 | **10,320** |
| MemAvailable, lowest, MiB | 35,110 | 41,443 |

- **8 GB is too small for two R9700s** and nearly full on 1+2.
- **12 GB is what I tested.** It fits three conversations of about 200K tokens on two R9700s (3 x 3,855 = 11,565 MiB), not three at 256K: about 4.7 GB each, 14 GB together (projected).
- **RAM left with 16 GB full (calculated):** about 35 GB on two R9700s, about 23 GB on 1+2. On 1+2 the 4070's part is still not counted in the budget; I assumed 40% on top.
- **Smaller machines are safe:** the 40% rule gives 16 GB only from about 42.5 GB of free RAM. 1+1 with 60 GB of RAM has about 7 GB free after loading and is not affected.

## Machine

Timed part; the 4070 is idle in `m2x`.

| | `t12` | `s12` | `t11` | `s11` | `m12` | `m2x` |
|---|---:|---:|---:|---:|---:|---:|
| 4070: busy %, W, fan % average / peak | 45, 142, 37 / 63 | 45, 137, 34 / 48 | 30, 91, 30 / 40 | 30, 91, 30 / 39 | 45, 141, 34 / 57 | 0, 11, 0 / 0 |
| R9700 `03:00.0` | 69, 167, 40 / 44 | 65, 157, 37 / 47 | 76, 203, 47 / 66 | 76, 201, 46 / 61 | 73, 181, 42 / 56 | 71, 201, 47 / 60 |
| R9700 `07:00.0` | 51, 123, 33 / 41 | 52, 132, 36 / 59 | idle | idle | 51, 128, 33 / 53 | 84, 255, **72 / 80** |
| CPU, % / W | 6 / 44 | 6 / 44 | 25 / 65 | 33 / 76 | 6 / 46 | 5 / 44 |
| J per token | 4.11 | 4.36 | 3.86 | 3.96 | 4.23 | 4.46 |
| Swap peak, MiB | 973 | 1,136 | 986 | 985 | 2,169 | 985 |

- **Noise:** at equal work two R9700s run the second card's fan at 72% on average, 1+2 at 33%.
- **Hottest junction, whole run:** 106 C on `07:00.0` in `s12`, 102 C there in `m2x`; the others 94 to 101 C.

## Events

- **None in six runs:** non-finite logits, window failures, link errors, restarts, stalls, kernel errors, prompt mismatches.
- **Driver pauses, whole run:** `t12` 2 (2.4 s), `s12` 1 (0.1 s), `t11` none, `s11` 4 (14.5 s, one of 10.2 s in the warm-up), `m2x` 34 (8.1 s), `m12` 45 (46.3 s, the longest 7.4 s).

## Next steps

1. **Find what costs `s12` its prompt speed:** `s12` with `--kv-resident 0` first, then `HIP_FORCE_DEV_KERNARG=0` and split 32. If it is the first, setup should write 0 where the cards hold every expert.
2. **Raise the cache maximum** and count the 4070's part in it.
3. **Setup's RAM warning:** leave it out where it writes `--mmap-experts`.

## Files

- **Runs:** `out/handoff-0175/replay-<run>/`; `drive.sh`, `drive.log`; the clone in `clone/`, setup's logs, configs and file lists in `setup/`.
- **Tables:** `configs.txt`, `replay-summary.md`, `summary-0175.md`, `compare.md`, `machine.md`, `sys.md`.
- **Script (committed):** `.ai/runs/0172-compare.py` stopped when the cache size came from the option; it now reads that too.
