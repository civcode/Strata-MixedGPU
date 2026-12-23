# Report 0157

**Status: Completed.** All 40 replays ran in the planned order: nine slices with `nv`, `g4`, `2x` and `c3df14-32`,
then the four configs once more on `0156c` middle. No run was added, dropped or repeated.

**Results:**
- **The recordings replay cleanly:** 0 prompt mismatches and 0 request errors in all 40 runs.
- **Two runs of a slice are close:** decode differs by 0.1-1.8%, prompt by at most 0.7%.
- **All nine slices agree on the sign, for both pairs:**

  | Pair | Decode: median (range) | Prompt: median (range) |
  |---|---|---|
  | 1+1, `g4` against `nv` | **-6.8%** (-10.9 to -2.7) | **+126%** (+114 to +141) |
  | 1+2, `c3df14-32` against `2x` | **+7.4%** (+4.4 to +9.8) | **+12.7%** (+9.5 to +18.7) |

- **1+1 at 16 GB is not on par in decode on these recordings.** Thinking is where it loses (median -12.2%); tool calls
  are at -2.6%.
- **0157 is conclusive by handoff 0162's rule. Handoff 0162 uses `0156a` late** (`--start 66 --limit 42`).
- **`0156c` middle, the slice of reports 0158-0163, is not typical for 1+1:** its decode difference (-2.9%) is 3.8
  points better than the median.

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. Every start reported `"drafting": "mtp"`.
- GPU time: 326 minutes of the 420 (4.9-11.9 min per replay with its start and warm-up).
- Checks: all 40 after-run checks were normal, the kernel excerpts are empty, and no GPU process is left running.
- Input: `session-0156a/b/c` and their slices from `.ai/DATA.md`, greedy, with the recorded pauses.
- No engine change and no build.
- The first launch attempt ended before any run: the driver's own check for a leftover engine matched the shell that
  launched it. The check was changed and the set started again.

## Configs (task 1)

All four hold 262,144 tokens as they are, so no config needed a copy with a raised context. The longest prompt was
243,873 tokens. The figures below were the same in every start of a config.

| Config | Engines | Layers and expert slots of all experts there | Experts without a slot | Drafter | VRAM free after load, MiB |
|---|---|---|---:|---|---|
| `nv` | 0149 | 4070: 0-47, 5,499 of 24,576 | 19,077 | 4070 | 295 |
| `g4` | 0149 | 4070: 0-14, 7,658 of 7,680; `03:00.0`: 15-47, 6,427 of 16,896 | 10,491 | 4070 | 557; 16,782 (16,550 of it reserved, to act as a 16 GB card) |
| `2x` | 0155 | `03:00.0`: 0-23, 12,288 of 12,288; `07:00.0`: 24-47, 12,288 of 12,288 | 0 | `07:00.0` | 5,880; 3,558 |
| `c3df14-32` | 0155 | 4070: 0-13, 7,168 of 7,168; `03:00.0`: 14-31, 9,216 of 9,216; `07:00.0`: 32-47, 8,192 of 8,192 | 0 | 4070 | 477; 9,648; 10,386 |

- **Changes to the source configs:** the run-state paths, and for `2x` the engine path (report 0152's build to 0155's,
  as the handoff says).
- **`c3df14-32.json` does not exist under that name.** Report 0160 has its two runs, `c3df14-321` and `-322`, which are
  the same config; I used the first.
- **Low-VRAM warning:** every `nv` start warns once ("only 171 MiB of VRAM free"). The others do not.

## Per slice

| Slice | Thinking / tool calls % | `g4` vs `nv`: decode | prompt | `c3df14-32` vs `2x`: decode | prompt |
|---|---|---:|---:|---:|---:|
| 0156a early | 75.7 / 24.2 | -10.9% | +113.9% | +4.8% | +18.7% |
| 0156a middle | 34.8 / 65.0 | -2.7% (undecided) | +125.7% | +9.8% | +9.5% |
| 0156a late | 49.3 / 50.6 | -8.2% | +126.1% | +7.4% | +12.7% |
| 0156b early | 44.9 / 55.0 | -6.8% | +119.9% | +7.4% | +18.3% |
| 0156b middle | 24.2 / 75.7 | -9.1% | +137.6% | +4.8% | +14.2% |
| 0156b late | 27.6 / 72.2 | -3.9% | +122.1% | +9.7% | +12.3% |
| 0156c early | 51.4 / 48.5 | -8.2% | +141.3% | +4.4% | +16.9% |
| 0156c middle | 35.0 / 65.0 | -2.9% (undecided) | +138.1% | +6.7% | +12.3% |
| 0156c late | 35.4 / 64.6 | -3.8% | +130.9% | +7.4% | +11.7% |
| **Median of the nine** | | **-6.8%** | **+126.1%** | **+7.4%** | **+12.7%** |

**Do the recordings and the segments agree?** Medians of three slices each:

| | 1+1 decode | 1+1 prompt | 1+2 decode | 1+2 prompt |
|---|---:|---:|---:|---:|
| `0156a` | -8.2% | +125.7% | +7.4% | +12.7% |
| `0156b` | -6.8% | +122.1% | +7.4% | +14.2% |
| `0156c` | -3.8% | +138.1% | +6.7% | +12.3% |
| early | -8.2% | +119.9% | +4.8% | +18.3% |
| middle | -2.9% | +137.6% | +6.7% | +12.3% |
| late | -3.9% | +126.1% | +7.4% | +12.3% |

- **Sign:** the same in every slice, recording and segment.
- **Size:** it varies far more between slices than between two runs. Decode spans 8.2 points for 1+1 and 5.4 for 1+2;
  prompts span 27 and 9 points.
- **1+2:** the three recordings agree within 0.7 points in decode. Early slices show a smaller decode gain and a larger
  prompt gain.
- **1+1:** the recordings differ by 4.4 points in decode, so one slice can give "undecided" or "-11%".

**Per phase** (tok/s from `/metrics`, median and range over the nine slices):

| Pair | Thinking | Tool calls |
|---|---|---|
| `g4` vs `nv` | -12.2% (-20.3 to -3.0) | -2.6% (-6.4 to +0.6) |
| `c3df14-32` vs `2x` | +1.5% (-1.5 to +6.8) | +9.1% (+5.4 to +12.2) |

- **`g4` accepts fewer drafts than `nv`:** median 70% against 80%, both with up to 4 MTP drafts. I did not
  investigate why. `2x` and `c3df14-32` are at 85% and 82% with up to 2.

## The slice for handoff 0162

1. **No prompt mismatch** in any replay: met.
2. **Two runs on `0156c` middle within 3% in decode:** met (table below).
3. **At least one slice within 3 points (decode) and 10 points (prompt) of both medians:** met by four slices.

| Slice | 1+1 decode, points off | 1+1 prompt | 1+2 decode | 1+2 prompt | Meets (3) | Sum |
|---|---:|---:|---:|---:|---|---:|
| **0156a late** | 1.43 | 0.00 | 0.02 | 0.00 | yes | **0.484** |
| 0156b early | 0.00 | 6.21 | 0.00 | 5.54 | yes | 1.175 |
| 0156c late | 2.96 | 4.81 | 0.05 | 0.99 | yes | 1.582 |
| 0156b late | 2.91 | 4.01 | 2.37 | 0.45 | yes | 2.206 |
| 0156a middle | 4.10 | 0.40 | 2.47 | 3.27 | no | 2.556 |
| 0156c middle | 3.84 | 12.00 | 0.69 | 0.41 | no | 2.752 |
| 0156b middle | 2.36 | 11.53 | 2.62 | 1.45 | no | 2.958 |
| 0156c early | 1.43 | 15.19 | 3.01 | 4.18 | no | 3.418 |
| 0156a early | 4.12 | 12.14 | 2.59 | 5.97 | no | 4.047 |

**Conclusive: handoff 0162 uses `0156a` late.** Two properties of that slice to keep in mind:
- It is the shortest one (7.9 recorded minutes, 53,937 tokens read, 26,000-33,000 generated).
- Its `g4` run had 10.3 s of driver pauses in the timed part, at most 2.6% of its engine time. They can account for
  only part of its -8.2%.

## Spread (task 3)

| Config | Decode, run 1 / 2 | Difference | Prompt, run 1 / 2 | Difference |
|---|---|---:|---|---:|
| `nv` | 112.54 / 112.39 | -0.1% | 510.2 / 509.6 | -0.1% |
| `g4` | 109.24 / 108.33 | -0.8% | 1,214.6 / 1,213.9 | -0.1% |
| `2x` | 134.13 / 136.51 | +1.8% | 1,745.3 / 1,744.0 | -0.1% |
| `c3df14-32` | 143.09 / 142.65 | -0.3% | 1,960.3 / 1,946.4 | -0.7% |

- **Drift:** none measurable between the two `nv` runs, which started 73 minutes apart. The `nv` runs on other slices
  cannot show drift over the whole night, because each slice has its own rate.
- `c3df14-32` matches report 0163's reference on this slice (143.0 / 1,935).

## Replays (task 2)

Run names are recording, segment, config; `c-middle2` is the second run. Decode and prompt are tok/s on the engine's
clock; the wall time is the timed part, with the recorded pauses. Every run had 0 errors and 0 mismatches. Early slices
have no warm-up. Answering took under one second in every run and is left out.

| Run | Wall s | Warm-up tokens / s | Req. | Decode | Accepted | Prompt (median) | Tokens read | Generated | Thinking tok/s (s) | Tool calls tok/s (s) | Pauses, timed: n, total s |
|---|---:|---|---:|---:|---:|---|---:|---:|---|---|---|
| a-early-nv | 456.5 | - | 27 | 115.29 | 77.7% | 787 (517) | 92,512 | 30,865 | 107.1 (161) | 129.5 (93) | 0 |
| a-early-g4 | 352.7 | - | 27 | 102.73 | 70.1% | 1,683 (1,157) | 92,512 | 23,353 | 85.3 (118) | 121.3 (95) | 1, 0.9 |
| a-early-2x | 326.4 | - | 27 | 132.02 | 83.7% | 2,117 (1,777) | 92,512 | 28,036 | 118.5 (122) | 150.8 (77) | 0 |
| a-early-c3df14-32 | 306.3 | - | 27 | 138.34 | 81.1% | 2,513 (2,065) | 92,512 | 27,530 | 121.7 (118) | 164.6 (66) | 13, 5.8 |
| a-middle-nv | 586.1 | 110,886 / 58.3 | 30 | 111.16 | 80.7% | 568 (329) | 64,147 | 50,143 | 94.3 (168) | 122.4 (266) | 0 |
| a-middle-g4 | 442.7 | 110,886 / 37.3 | 30 | 108.19 | 73.9% | 1,283 (927) | 64,147 | 40,092 | 79.5 (123) | 123.2 (231) | 0 |
| a-middle-2x | 456.6 | 110,886 / 21.1 | 30 | 132.67 | 85.7% | 1,822 (1,319) | 64,147 | 52,959 | 107.4 (144) | 147.5 (240) | 0 |
| a-middle-c3df14-32 | 398.1 | 110,886 / 24.4 | 30 | 145.73 | 84.4% | 1,994 (1,542) | 64,147 | 50,122 | 108.2 (95) | 160.9 (231) | 13, 11.0 |
| a-late-nv | 401.2 | 175,708 / 90.0 | 42 | 106.14 | 80.5% | 422 (297) | 53,937 | 25,922 | 96.5 (110) | 115.7 (114) | 0 |
| a-late-g4 | 422.1 | 175,708 / 62.0 | 42 | 97.43 | 69.3% | 955 (698) | 53,937 | 32,815 | 80.7 (159) | 112.6 (158) | 11, 10.3 |
| a-late-2x | 302.0 | 175,708 / 31.5 | 42 | 126.9 | 84.7% | 1,436 (1,070) | 53,937 | 29,888 | 110.3 (96) | 138.7 (120) | 0 |
| a-late-c3df14-32 | 282.1 | 175,708 / 36.8 | 42 | 136.28 | 81.5% | 1,619 (1,169) | 53,937 | 29,974 | 112.0 (87) | 152.8 (111) | 11, 7.4 |
| b-early-nv | 435.9 | - | 54 | 113.86 | 78.7% | 628 (362) | 93,609 | 32,268 | 91.9 (75) | 124.3 (182) | 0 |
| b-early-g4 | 413.9 | - | 54 | 106.15 | 70.2% | 1,381 (890) | 93,609 | 36,408 | 89.2 (148) | 118.9 (170) | 2, 0.8 |
| b-early-2x | 332.8 | - | 54 | 132.35 | 83.8% | 1,771 (1,203) | 93,609 | 36,622 | 114.0 (120) | 147.5 (131) | 1, 0.2 |
| b-early-c3df14-32 | 278.0 | - | 54 | 142.11 | 81.5% | 2,095 (1,412) | 93,609 | 32,686 | 112.3 (68) | 155.5 (136) | 10, 3.9 |
| b-middle-nv | 590.3 | 108,446 / 57.8 | 59 | 114.53 | 81.5% | 428 (327) | 70,448 | 46,409 | 92.8 (69) | 120.2 (306) | 0 |
| b-middle-g4 | 487.0 | 108,446 / 37.2 | 59 | 104.07 | 70.7% | 1,017 (794) | 71,174 | 41,256 | 78.6 (101) | 112.4 (269) | 15, 9.4 |
| b-middle-2x | 400.7 | 108,446 / 20.7 | 59 | 136.7 | 86.0% | 1,485 (1,149) | 70,293 | 45,519 | 107.7 (60) | 142.7 (248) | 0 |
| b-middle-c3df14-32 | 356.6 | 108,446 / 23.6 | 59 | 143.2 | 82.9% | 1,695 (1,324) | 70,448 | 42,184 | 108.6 (56) | 151.0 (213) | 7, 5.6 |
| b-late-nv | 544.6 | 171,143 / 83.8 | 73 | 112.14 | 83.6% | 387 (271) | 73,090 | 36,364 | 90.2 (56) | 117.6 (233) | 0 |
| b-late-g4 | 498.9 | 171,143 / 58.5 | 73 | 107.81 | 74.0% | 859 (613) | 72,858 | 41,342 | 79.2 (77) | 115.4 (272) | 15, 16.5 |
| b-late-2x | 390.6 | 171,143 / 30.7 | 73 | 134.76 | 87.5% | 1,342 (995) | 72,799 | 41,238 | 104.7 (55) | 141.0 (220) | 1, 0.3 |
| b-late-c3df14-32 | 360.3 | 171,143 / 36.3 | 73 | 147.89 | 83.6% | 1,506 (1,073) | 72,525 | 41,635 | 111.9 (50) | 154.7 (202) | 1, 0.1 |
| c-early-nv | 526.9 | - | 41 | 115.43 | 76.6% | 608 (476) | 95,796 | 42,237 | 101.1 (153) | 128.0 (193) | 0 |
| c-early-g4 | 485.9 | - | 41 | 105.96 | 67.0% | 1,466 (1,250) | 95,796 | 44,218 | 90.5 (200) | 120.2 (194) | 1, 2.5 |
| c-early-2x | 374.7 | - | 41 | 135.13 | 83.0% | 1,876 (1,643) | 95,796 | 43,269 | 119.4 (143) | 148.6 (154) | 0 |
| c-early-c3df14-32 | 316.1 | - | 41 | 141.03 | 79.5% | 2,194 (2,005) | 95,796 | 37,957 | 118.9 (113) | 157.7 (137) | 5, 4.3 |
| c-middle-nv | 601.7 | 114,203 / 58.7 | 34 | 112.54 | 79.1% | 510 (338) | 65,137 | 52,703 | 96.4 (171) | 123.3 (282) | 0 |
| c-middle-g4 | 501.7 | 114,203 / 38.0 | 34 | 109.24 | 71.7% | 1,215 (986) | 65,137 | 48,338 | 85.1 (154) | 123.0 (272) | 0 |
| c-middle-2x | 456.8 | 114,203 / 21.5 | 34 | 134.13 | 85.4% | 1,745 (1,339) | 65,137 | 55,526 | 109.8 (145) | 147.7 (253) | 0 |
| c-middle-c3df14-32 | 439.2 | 114,203 / 24.4 | 34 | 143.09 | 82.2% | 1,960 (1,616) | 65,137 | 57,305 | 114.6 (139) | 159.5 (244) | 1, 2.8 |
| c-late-nv | 604.5 | 167,791 / 83.3 | 56 | 109.34 | 80.8% | 410 (287) | 69,429 | 43,948 | 92.1 (132) | 119.2 (243) | 0 |
| c-late-g4 | 455.6 | 167,791 / 58.4 | 56 | 105.17 | 70.5% | 946 (741) | 69,429 | 36,726 | 84.3 (130) | 118.8 (190) | 5, 5.7 |
| c-late-2x | 390.5 | 167,791 / 30.1 | 56 | 132.6 | 85.9% | 1,445 (1,131) | 69,429 | 41,093 | 104.6 (81) | 143.1 (201) | 1, 0.3 |
| c-late-c3df14-32 | 336.7 | 167,791 / 34.5 | 56 | 142.44 | 82.7% | 1,614 (1,334) | 69,429 | 37,180 | 108.5 (84) | 160.7 (151) | 12, 6.3 |
| c-middle2-nv | 613.4 | 114,203 / 58.7 | 34 | 112.39 | 79.6% | 510 (350) | 65,137 | 53,916 | 95.2 (172) | 123.3 (293) | 0 |
| c-middle2-g4 | 497.3 | 114,203 / 38.1 | 34 | 108.33 | 70.7% | 1,214 (974) | 65,137 | 47,451 | 87.3 (165) | 121.6 (257) | 0 |
| c-middle2-2x | 435.5 | 114,203 / 21.5 | 34 | 136.51 | 85.7% | 1,744 (1,358) | 65,137 | 53,596 | 110.8 (126) | 149.3 (251) | 0 |
| c-middle2-c3df14-32 | 408.6 | 114,203 / 25.6 | 34 | 142.65 | 82.1% | 1,946 (1,624) | 65,137 | 52,739 | 114.9 (134) | 159.6 (219) | 6, 5.2 |

- **Generated tokens differ by run** under greedy sampling, as before, so wall times are not comparable between configs.
- **Tokens read on `0156b` middle and late** differ by up to 1.3% between configs, because the server found a slightly
  different part of the prompt cached.

## Cards, timed part

Per card: busy %, average W; fan duty average / peak, RPM average / peak (the 4070 reports no RPM); seconds until the
fan stays within 5 points of its last two minutes. "Idle" is 1% busy or less: the R9700s then draw 11-14 W with the
fan at 24.7%, the 4070 about 11 W with the fan off.

| Run | R9700 `03:00.0` | R9700 `07:00.0` | 4070 |
|---|---|---|---|
| a-early-nv | idle | idle | 82%, 152 W; 40 / 52%; 332 s |
| a-early-g4 | 67%, 161 W; 36 / 47%, 1753 / 2300; 187 s | idle | 34%, 104 W; 29 / 38%; 83 s |
| a-early-2x | 57%, 160 W; 38 / 52%, 1851 / 2564; 308 s | 67%, 207 W; 55 / 79%, 2654 / 3932; 233 s | idle |
| a-early-c3df14-32 | 59%, 145 W; 38 / 48%, 1837 / 2369; 215 s | 40%, 102 W; 42 / 73%, 1969 / 3670; 294 s | 37%, 120 W; 32 / 43%; 205 s |
| a-middle-nv | idle | idle | 96%, 176 W; 45 / 51%; 471 s |
| a-middle-g4 | 84%, 201 W; 43 / 49%, 2099 / 2441; 443 s | idle | 42%, 123 W; 32 / 38%; 363 s |
| a-middle-2x | 72%, 200 W; 47 / 54%, 2306 / 2659; 456 s | 84%, 260 W; 72 / 80%, 3580 / 4001; 455 s | idle |
| a-middle-c3df14-32 | 74%, 184 W; 43 / 50%, 2088 / 2487; 386 s | 52%, 128 W; 37 / 60%, 1713 / 2895; 390 s | 46%, 144 W; 40 / 52%; 368 s |
| a-late-nv | idle | idle | 93%, 153 W; 42 / 100%; 353 s |
| a-late-g4 | 81%, 192 W; 43 / 50%, 2083 / 2485; 403 s | idle | 40%, 118 W; 32 / 41%; 278 s |
| a-late-2x | 66%, 185 W; 45 / 60%, 2236 / 2987; 277 s | 78%, 237 W; 67 / 80%, 3288 / 4051; 302 s | idle |
| a-late-c3df14-32 | 69%, 173 W; 41 / 49%, 2000 / 2408; 252 s | 47%, 119 W; 32 / 45%, 1493 / 2098; 282 s | 44%, 134 W; 36 / 51%; 281 s |
| b-early-nv | idle | idle | 99%, 167 W; 44 / 52%; 222 s |
| b-early-g4 | 86%, 208 W; 42 / 50%, 2074 / 2487; 242 s | idle | 43%, 127 W; 33 / 42%; 188 s |
| b-early-2x | 72%, 203 W; 45 / 52%, 2227 / 2599; 146 s | 85%, 261 W; 67 / 80%, 3325 / 3979; 270 s | idle |
| b-early-c3df14-32 | 75%, 188 W; 43 / 47%, 2121 / 2332; 0 s | 52%, 129 W; 39 / 67%, 1833 / 3328; 257 s | 48%, 146 W; 38 / 44%; 54 s |
| b-middle-nv | idle | idle | 96%, 166 W; 45 / 50%; 422 s |
| b-middle-g4 | 83%, 198 W; 43 / 49%, 2106 / 2404; 316 s | idle | 40%, 122 W; 31 / 39%; 487 s |
| b-middle-2x | 69%, 196 W; 46 / 56%, 2273 / 2796; 280 s | 83%, 254 W; 70 / 80%, 3467 / 4055; 374 s | idle |
| b-middle-c3df14-32 | 73%, 181 W; 42 / 48%, 2073 / 2382; 328 s | 51%, 126 W; 36 / 58%, 1638 / 2808; 356 s | 47%, 142 W; 39 / 53%; 356 s |
| b-late-nv | idle | idle | 94%, 153 W; 42 / 100%; 495 s |
| b-late-g4 | 81%, 194 W; 43 / 50%, 2093 / 2485; 479 s | idle | 39%, 120 W; 31 / 37%; 70 s |
| b-late-2x | 66%, 186 W; 45 / 61%, 2221 / 3056; 235 s | 80%, 238 W; 66 / 80%, 3252 / 3944; 282 s | idle |
| b-late-c3df14-32 | 70%, 177 W; 42 / 47%, 2031 / 2333; 168 s | 50%, 126 W; 34 / 55%, 1574 / 2611; 347 s | 43%, 138 W; 36 / 53%; 174 s |
| c-early-nv | idle | idle | 99%, 175 W; 45 / 52%; 146 s |
| c-early-g4 | 88%, 216 W; 44 / 52%, 2145 / 2563; 49 s | idle | 42%, 131 W; 33 / 37%; 0 s |
| c-early-2x | 72%, 205 W; 46 / 53%, 2273 / 2627; 116 s | 86%, 264 W; 69 / 80%, 3403 / 4006; 266 s | idle |
| c-early-c3df14-32 | 76%, 190 W; 44 / 50%, 2142 / 2493; 275 s | 51%, 128 W; 42 / 71%, 1951 / 3521; 316 s | 49%, 147 W; 37 / 39%; 9 s |
| c-middle-nv | idle | idle | 99%, 179 W; 47 / 51%; 409 s |
| c-middle-g4 | 88%, 216 W; 46 / 53%, 2228 / 2623; 214 s | idle | 45%, 130 W; 34 / 40%; 72 s |
| c-middle-2x | 74%, 206 W; 48 / 54%, 2361 / 2667; 305 s | 88%, 272 W; 74 / 80%, 3680 / 4037; 313 s | idle |
| c-middle-c3df14-32 | 79%, 196 W; 45 / 50%, 2198 / 2461; 0 s | 55%, 136 W; 37 / 61%, 1724 / 2937; 430 s | 49%, 150 W; 41 / 54%; 333 s |
| c-late-nv | idle | idle | 94%, 159 W; 43 / 100%; 604 s |
| c-late-g4 | 80%, 193 W; 43 / 49%, 2088 / 2409; 435 s | idle | 41%, 120 W; 32 / 36%; 66 s |
| c-late-2x | 66%, 184 W; 45 / 59%, 2232 / 2951; 317 s | 80%, 240 W; 69 / 79%, 3394 / 3955; 363 s | idle |
| c-late-c3df14-32 | 70%, 175 W; 42 / 48%, 2055 / 2373; 334 s | 48%, 122 W; 34 / 45%, 1547 / 2133; 324 s | 44%, 136 W; 38 / 52%; 210 s |
| c-middle2-nv | idle | idle | 99%, 179 W; 47 / 100%; 417 s |
| c-middle2-g4 | 88%, 214 W; 45 / 54%, 2207 / 2703; 360 s | idle | 45%, 130 W; 34 / 41%; 353 s |
| c-middle2-2x | 75%, 213 W; 49 / 54%, 2414 / 2724; 287 s | 88%, 272 W; 74 / 80%, 3681 / 4044; 293 s | idle |
| c-middle2-c3df14-32 | 78%, 196 W; 45 / 51%, 2196 / 2507; 271 s | 54%, 135 W; 37 / 60%, 1714 / 2891; 408 s | 50%, 149 W; 40 / 53%; 302 s |

- **`2x` is the loudest:** `07:00.0` (last stage, head and drafter) averages 55-74% fan with peaks of 79-80%.
- **`c3df14-32` takes that load off:** the same card draws 102-136 W instead of 207-272 W and averages 33-42% fan. Its
  peaks of 55-73% in most runs come at the start, carried over from the `2x` run just before.
- **Fan averages carry the previous run's heat,** since the runs are back to back. The settle times (often 200-480 s)
  are a large part of a slice. The 4070's 100% peaks in four `nv` runs are the first 5-6 s after the warm-up.

**Whole machine**, medians over the nine slices:

| | `nv` | `g4` | `2x` | `c3df14-32` |
|---|---:|---:|---:|---:|
| CPU % | 40.7 | 58.3 | 4.6 | 5.6 |
| J per token (cards and CPU package) | 3.87 | 5.13 | 4.51 | 4.26 |

MemAvailable never fell below 7.3 GB with `nv`, 4.7 GB with `g4`, 51.0 GB with `2x` and 46.5 GB with `c3df14-32`. The
memory watchdog never fired.

## Events

- **None:** no non-finite logits, window failures, link errors, engine restarts, penalty fallbacks or `hogged` lines.
- **Driver pauses, timed part:** none with `nv`, at most 0.3 s with `2x`, up to 16.5 s with `g4` (`b-late`) and 11.0 s
  with `c3df14-32` (`a-middle`). That is at most 3.5% of a run's engine time.
- **Longest pauses fell in warm-ups:** 12.2 s (`a-late-g4`) and 7.2 s (`c-middle2-c3df14-32`), outside the figures.
- **`g4` logs K/V streaming "OVERFLOW"** (4,096 resident cells) on most requests, as in report 0150.

## Files

- **Runs:** `out/handoff-0157/replay-<run>/`; configs in `configs/`, order in `plan.txt`.
- **Summaries:** `summary-0157.md` (all tables, with temperatures at each start), `figures.json`, `replay-summary.md`
  (`replay_session.py summary`), `sys.md` (`system_probe.py report`, whole starts).
- **Driver:** `drive.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0157-configs.py`, `0157-runner.py`, `0157-snap.py`, `0157-summary.py`.
