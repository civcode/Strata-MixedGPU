# Report 0174

**Status: Completed.** All 50 runs, in the order of `plan.txt`, every one with a normal after-run check and no error. GPU time: 371 of 440 minutes, 23:39 to 05:51.
`HSA_ENABLE_SDMA=0` in every run. Engines of report 0173, read ahead on in every mixed config. No build, no engine change.

**The nine slices, median, against the 4070 alone of the same night:**

| Setup | Decode, tok/s | Difference (range over the slices) | Prompt, tok/s | Difference | Verdict on decode |
|---|---:|---|---:|---|---|
| `nv` (4070 alone) | 111.4 | | 511 | | |
| **`11-16`** (1+1, 16 GB) | 113.1 | **+1.2%** (-1.1 to +4.5) | 1,196 | **+127%** (+112 to +140) | **on par** |
| **`11-32`** (1+1, 32 GB) | 124.6 | **+10.8%** (+7.9 to +16.4) | 1,594 | **+198%** (+172 to +222) | **clearly ahead**, 9 of 9 |
| `12` (1+2) | 143.5 | +28.7% (+23.0 to +34.7) | 1,964 | +278% (+219 to +300) | clearly ahead, 9 of 9 |

- **1+1 at 16 GB has closed the gap of report 0157:** -6.8% then, +1.2% now. It is not a lead: at an equal mix of thinking and tool calls it is +0.7%.
- **1+1 at 32 GB leads on every slice,** decode and prompts, also at an equal mix (+9.8%).
- **13 layers instead of 14 on 1+2:** 3 to 4% faster long prompts, decode unchanged. No clear reason to change.
- **1+1 at 16 GB: stay at 15 layers.** 16 and 17 read long prompts 4 to 6% faster but take the CPU to 71% and make every decode window 9 to 14% longer.
- **1+2 holds its prompt speed to the full context:** 7,042 tok/s at 192K and 7,111 at 256K.

## Part 3: the nine slices

### Decode, tok/s

Mix = thinking / tool calls in report 0157's table.

| Slice | Mix, % | `nv` | `11-16` | | `11-32` | | `12` | |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| a early | 76 / 24 | 111.9 | 113.1 | +1.1% | 125.7 | +12.3% | 137.6 | +23.0% |
| a middle | 35 / 65 | 111.4 | 110.2 | -1.1% | 124.8 | +12.0% | 143.5 | +28.8% |
| a late | 49 / 51 | 107.4 | 109.0 | +1.5% | 119.1 | +10.8% | 136.4 | +26.9% |
| b early | 45 / 55 | 111.6 | 116.7 | **+4.5%** | 122.6 | +9.9% | 145.3 | +30.2% |
| b middle | 24 / 76 | 115.7 | 114.9 | -0.6% | 124.8 | +7.9% | 148.9 | +28.7% |
| b late | 28 / 72 | 111.3 | 112.7 | +1.2% | 122.4 | +9.9% | 150.0 | +34.7% |
| c early | 51 / 49 | 114.7 | 114.6 | -0.1% | 124.6 | +8.7% | 141.5 | +23.4% |
| c middle | 35 / 65 | 110.1 | 113.3 | +2.9% | 122.6 | +11.4% | 141.5 | +28.5% |
| c late | 35 / 65 | 108.0 | 111.0 | +2.8% | 125.7 | +16.4% | 144.3 | +33.6% |
| **Median** | | **111.4** | **113.1** | **+1.2%** | **124.6** | **+10.8%** | **143.5** | **+28.7%** |

- **`11-16`:** above `nv` on 6 of 9 slices, but only one difference is larger than 3%. On par is the honest word.
- **`11-32`, `12`:** the same sign on all nine.

### Prompt, tok/s

| Slice | `nv` | `11-16` | | `11-32` | | `12` | |
|---|---:|---:|---:|---:|---:|---:|---:|
| a early | 790 | 1,670 | +111% | 2,150 | +172% | 2,520 | +219% |
| a middle | 570 | 1,274 | +124% | 1,696 | +198% | 2,089 | +267% |
| a late | 422 | 956 | +127% | 1,240 | +194% | 1,595 | +278% |
| b early | 624 | 1,346 | +116% | 1,784 | +186% | 2,031 | +225% |
| b middle | 429 | 1,028 | +140% | 1,353 | +216% | 1,715 | +300% |
| b late | 389 | 853 | +120% | 1,125 | +189% | 1,542 | +297% |
| c early | 609 | 1,458 | +140% | 1,960 | +222% | 2,171 | +257% |
| c middle | 511 | 1,196 | +134% | 1,594 | +212% | 1,964 | +284% |
| c late | 410 | 930 | +127% | 1,231 | +200% | 1,569 | +282% |

### Do recordings and segments agree?

Median difference to `nv`, decode / prompt, three slices each:

| | `11-16` | `11-32` | `12` |
|---|---|---|---|
| `0156a` | +1.1% / +124% | +12.0% / +194% | +26.9% / +267% |
| `0156b` | +1.2% / +120% | +9.9% / +189% | +30.2% / +297% |
| `0156c` | +2.8% / +134% | +11.4% / +212% | +28.5% / +282% |
| early | +1.1% / +116% | +9.9% / +186% | +23.4% / +225% |
| middle | -0.6% / +134% | +11.4% / +212% | +28.7% / +284% |
| late | +1.5% / +127% | +10.8% / +194% | +33.6% / +282% |

By the project's rule (all three recordings rank it the same way) the results for `11-32` and `12` are solid.

### Thinking and tool calls apart

Median tok/s over the slices, and the median (range) of the differences to `nv`:

| | `nv` | `11-16` | `11-32` | `12` |
|---|---:|---|---|---|
| Thinking | 95.0 | 94.2; +0.6% (-2.8 to +2.1) | 101.4; +5.9% (+1.6 to +13.7) | 112.7; +20.0% (+16.1 to +21.9) |
| Tool calls | 121.6 | 122.1; +0.4% (-1.6 to +3.5) | 135.5; +9.5% (+6.9 to +15.1) | 159.4; +32.4% (+25.2 to +38.4) |
| At `nv`'s mix in each slice | | **+0.7%** (-1.7 to +2.0) | **+9.8%** (+5.9 to +14.3) | +27.5% (+20.7 to +32.4) |

At the equal mix the spread for `11-16` shrinks to -1.7 to +2.0%, so its +4.5% on `b early` was mostly the mix.

### The setups against each other

Median of the differences over the nine slices:

| | Decode | Prompt | Wall time |
|---|---:|---:|---:|
| `11-32` against `11-16` | +8.7% | +32% | -3% |
| `12` against `11-16` | +25.1% | +64% | -19% |
| `12` against `11-32` | +15.0% | +23% | -16% |

### Against report 0157

Median difference to the same night's `nv`. 1+1 there is `g4`; both nights use the same slices.

| | Report 0157 | Now |
|---|---:|---:|
| 1+1 at 16 GB, decode | -6.8% | **+1.2%** |
| 1+1 at 16 GB, prompt | +126% | +127% |
| 1+2, decode | +27.2% | +28.7% |
| 1+2, prompt | +283% | +278% |

- **1+1 improved on all nine slices,** by 1.5 to 12 points. It also accepts as many drafts as `nv` now (79 against 80%; 70 against 80% then).
- **The prompt figures did not move,** because the requests of a session read mostly a few hundred to a few thousand tokens. The read ahead shows in long prompts.
- `nv` itself is within -3.0 and +1.2% of report 0157 (median -0.7%).

## The agent-session slice (`b late`)

| | `nv` | `11-16` | `11-32` | `12` |
|---|---:|---:|---:|---:|
| **Decode, tok/s** | 111.3 | 112.7 | **122.4** | **150.0** |
| Thinking / tool calls | 90.5 / 116.9 | 89.5 / 117.3 | 94.0 / 128.0 | 110.4 / 154.8 |
| Prompt, tok/s (median) | 389 (267) | 853 (645) | 1,125 (769) | 1,542 (1,145) |
| First token, median, s | 1.87 | 0.88 | 0.75 | 0.52 |
| Wall time, s | 556 | 473 | 414 | 349 |
| Warm-up, 171K tokens, tok/s | 2,013 | 3,601 | 4,083 | 6,516 |
| J per token | 4.16 | 4.50 | 3.92 | 4.15 |
| Report 0171, read ahead off: decode; prompt | 111.1, 111.3; 387, 387 | 112.2, 114.2; 859, 854 | - | 146.0; 1,531 |
| Report 0173, read ahead on: decode; prompt | - | 114.5; 819 | - | 148.6; 1,490 |

## Drift

- **`nv` on `b late`:** 111.3 against 111.1 and 111.3 in report 0171. No drift.
- **`nv` on `a late`:** 107.4; report 0171 did not run that slice. Reports 0157 and 0169 had 106.1 and 105.3.
- **14 layers, first and last:** 138.9 and 137.1 (-1.3%). **15 layers:** 110.4 and 106.5 (**-3.6%**), prompts -0.9%. The second run accepted fewer drafts (77 against 81%) while its
  windows were 1.7% shorter, so it is what the model wrote, not the machine.

## Part 1: 13 against 14 layers on 1+2

Quick benches, median (range) of three. The two longest prompts have 191,838 and 254,481 tokens. All expert slots are held in both.

| Length | 14 layers, tok/s | 13 layers, tok/s | Difference | Ranges overlap | First token, s: 14 / 13 | Driver pauses in the three runs, s: 14 / 13 |
|---|---:|---:|---:|---|---:|---:|
| 4K | 2,473 (2,447-2,778) | 2,841 (2,809-2,842) | +14.9% | no | 1.66 / 1.45 | 0.6 / 0 |
| 16K | 4,112 (4,100-4,334) | 4,268 (3,930-4,451) | +3.8% | yes | 3.95 / 3.80 | 2.4 / 1.4 |
| 32K | 5,681 (5,619-5,746) | 5,595 (4,010-5,657) | -1.5% | yes | 5.74 / 5.76 | 0 / 7.9 |
| 64K | 6,616 (6,396-6,818) | 6,996 (6,505-7,063) | +5.7% | yes | 9.81 / 9.28 | 1.3 / 1.6 |
| 128K | 7,132 (6,601-7,185) | 7,439 (7,325-7,496) | +4.3% | no | 18.01 / 17.28 | 6.3 / 0.9 |
| 192K | 7,042 (6,995-7,442) | 7,261 (6,974-7,411) | +3.1% | yes | 27.33 / 26.61 | 2.5 / 6.8 |
| 256K | 7,111 (7,064-7,344) | 7,309 (7,240-7,369) | +2.8% | yes | 35.89 / 34.93 | 5.1 / 7.5 |

- **The speed holds beyond 128K:** about 4 to 5% below the projected 7,400 with 14 layers, 1 to 2% below with 13.
- **13 layers read long prompts about 3 to 5% faster,** as report 0170 calculated. Against report 0173's 14-layer run the gain at 128K is 2.9% (7,228 there), and pauses blur the ranges.
- **4K:** this 14-layer run was slow; report 0173 had 2,622 and 2,754. So the 15% are not a finding.
- **Decode, development slice:** 137.1 with 13 layers against 138.9 and 137.1 (-0.7%, undecided). Prompts there 1,506 against 1,572 and 1,555 (-3.7%).

| Development slice | 4070: busy %, W, fan % average / peak | R9700 `03:00.0` | R9700 `07:00.0` |
|---|---|---|---|
| 14 layers, first | 45, 139, 38 / 56 | 67, 169, 41 / 54 | 49, 120, 34 / 58 |
| 14 layers, last | 44, 139, 38 / 56 | 68, 170, 42 / 59 | 48, 119, 35 / 59 |
| 13 layers | 42, 133, 36 / 54 | 65, 162, 41 / 58 | 51, 128, 36 / 59 |

13 layers move about 8 W from the first R9700 to the second and leave the 4070 0.7 GB more free. **Recommendation:** keep 14; 13 is a fair choice where long prompts matter most.

## Part 2: layers on the 4070 in 1+1 at 16 GB

| | 14 | 15 | 16 | 17 |
|---|---:|---:|---:|---:|
| Slots on the 4070, held of needed | 7,168 of 7,168 | 7,680 of 7,680 | **7,754 of 8,192** | **7,755 of 8,704** |
| Slots on the R9700 | 6,566 of 17,408 | 6,519 of 16,896 | 6,513 of 16,384 | 6,462 of 15,872 |
| VRAM free on the 4070, MiB | 1,443 | 679 | 453 | 453 |
| **Decode, tok/s** (15: first / last) | 107.9 | **110.4 / 106.5** | 99.6 | 104.5 |
| Difference to the two 15s | -0.5% | | **-8.1%** | -3.6% |
| Thinking | 93.9 | 96.6 / 98.1 | 86.8 | 101.6 |
| Tool calls | 116.8 | 117.6 / 117.0 | 108.2 | 107.7 |
| **ms per window** | 27.5 | 27.4 / 26.9 | 29.7 | 31.0 |
| Tokens per window | 2.94 | 3.00 / 2.83 | 2.93 | 3.21 |
| **CPU, %** | 43 | 42 / 40 | **71** | **72** |
| Prompt in the slice, tok/s | 949 | 963 / 955 | 922 | 914 |
| Host CPU's expert time, ms per layer and window (the log's figure) | 1.21 | 1.21 / 1.14 | 1.04 | 1.01 |

The R9700 keeps 16.7 GB free by design, to act as a 16 GB card.

- **What happens from 16 on:** the 4070 cannot hold all experts of its layers (438 missing at 16, 949 at 17). The CPU has to compute them beside the R9700's share. Its load rises by 30 points, a 4070
  window takes 5.5 and 6.1 ms instead of 4.4 (quick benches), and each window gets 9 and 14% longer.
- **17 looks better than 16 only by its drafts:** it got 3.21 tokens per window. Its windows are the longest of all.

Quick benches, median (range). **`q11-15` was hit by long driver pauses** (51 s in its prompts, one of 16.3 s), so I put report 0173's run of the same config beside it.

| Length | 14 | 15 | 15 in report 0173 | 16 | 17 |
|---|---:|---:|---:|---:|---:|
| 4K | 1,671 (1,570-1,745) | 1,372 (1,223-1,712) | 1,662 | 1,809 (1,782-1,824) | 1,784 (1,664-1,820) |
| 16K | 2,601 (2,594-2,620) | 2,645 (2,565-2,655) | 2,665 | 2,649 (2,610-2,700) | 2,575 (2,536-2,591) |
| 32K | 3,123 (3,043-3,157) | 3,109 (2,037-3,162) | 3,168 | 3,227 (3,226-3,242) | 3,164 (3,023-3,207) |
| 64K | 3,550 (3,529-3,561) | 3,303 (3,099-3,522) | 3,570 | 3,753 (3,708-3,756) | 3,719 (3,717-3,774) |
| 128K | 3,698 (3,685-3,699) | 3,580 (3,533-3,622) | 3,739 | 3,961 (3,950-3,993) | 3,957 (3,946-4,036) |
| Pauses in the prompts, s | 5 | 51 | 9 | 0 | 3 |

- **16 and 17 read 64K and 128K about 4 to 6% faster than report 0173's 15 layers,** no faster at 16K.
- **14 is no better than 15 anywhere.** 15 stays the right number: the most layers whose experts all fit.

## Machine, over the nine slices

Median (range); per card the average over the slices, and the highest peak of the fan.

| | `nv` | `11-16` | `11-32` | `12` |
|---|---:|---:|---:|---:|
| First token, s | 2.68 (1.87-3.99) | 1.08 (0.79-1.67) | 0.84 (0.62-1.19) | 0.61 (0.52-1.00) |
| Warm-up (six slices), tok/s | 1,940 | 3,603 | 4,191 | 6,277 |
| Wall time against `nv` | | -23% | -25% | -37% |
| Drafts accepted, % | 80 | 79 | 81 | 86 |
| ms per window | 27.4 | 27.1 | 25.0 | 13.2 |
| **J per token** | 4.06 (3.56-4.16) | 4.48 (4.18-4.67) | **3.76** (3.57-4.00) | 4.20 (4.05-4.54) |
| Cards, W | 190 | 307 | 323 | 454 |
| CPU, % / W | 40 / 103 | 45 / 94 | 24 / 63 | 6 / 44 |
| MemAvailable, lowest, MiB | 7,262 | 4,612 | 4,703 | 46,420 |
| Swap, highest, MiB | 2,667 | 1,291 | 1,285 | 1,280 |
| 4070: busy %, W, fan % average / peak | 95, 164, 44 / 100 | 29, 87, 29 / 46 | 31, 92, 29 / 40 | 47, 145, 37 / 55 |
| R9700 `03:00.0` | idle | 81, 199, 43 / 52 | 79, 211, 46 / 62 | 71, 176, 41 / 57 |
| R9700 `07:00.0` | idle | idle | idle | 50, 121, 35 / 45 |

- **`11-32` holds 15,530 of the 16,896 experts** on the R9700 against 6,519 at 16 GB. That takes most of the work from the CPU and makes it the most economical setup per token.
- **Hottest spots on the R9700s:** 98 to 101 C (junction) in all mixed setups.

## Events

- **None in 50 runs:** non-finite logits, window failures, link errors, restarts, engine errors, stalls, kernel errors, prompt mismatches, failed requests. No setup had to be left out.
- **Driver pauses, timed part of the 36 replays:** `nv` none (no AMD card in use). `11-16` 31 with 22.9 s on five of nine slices, `11-32` 22 with 21.7 s on five, `12` 49 with 65.8 s on eight. The longest
  was 8.2 s (`c late`, `12`). They make the mixed setups look slightly worse than they are; I did not correct for them.
- **Long pauses in quick benches:** 16.3 s in `q11-15` and 7.9 s in `q12-13`, each inside one 32K prompt. The runs went on by themselves.

## Next steps

1. **State the figures:** 1+1 at 32 GB is clearly ahead of the 4070 alone; at 16 GB it is on par in decode with prompts at 2.3 times the speed.
2. **Keep 14 and 15 layers** as the standard.
3. **For a lead at 16 GB** the windows have to get shorter: they are as long as `nv`'s (27.1 against 27.4 ms). The R9700 has 10,377 experts without a slot there, against 1,366 in
   `11-32`.
4. **The driver pauses** are now the largest disturbance in the measurements. Report 0170's suggestion to test `vm.compaction_proactiveness=0` still waits for the Human User.

## Files

- **Runs:** `out/handoff-0174/{quick,replay}-<run>/`; `drive.sh`, `drive.log`; configs in `configs/`.
- **Tables:** `compare.md` (all of the above), `summary-0174.md`, `sys.md`, `replay-summary.md`.
- **Script (committed):** new `.ai/runs/0174-compare.py`.
