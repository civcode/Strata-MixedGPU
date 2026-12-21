# Report 0150 — 4070 alone against 1+1 on the same replay

**Tier 2 — Done within budget.** Six replays completed in alternating order; `g4-np` was dropped to stay within the 60-minute GPU budget. No engine change. All six after-run checks were normal.

On this slice, both mixed configurations beat the 4070 alone in both measures, outside the two-run spreads: `c3r` +15.0% decode and +69.9% prompt; `g4` +13.9% and +74.0%. This is a replay, not a live agent session. Generated text differed between starts, even though the replay is greedy. Two starts per configuration do not establish a general performance range.

## Runs and phase rates

Engine decode is generated tokens divided by engine decode time; prompt is the sum of new tokens read divided by prompt time. Phase rates are from `/metrics`. There was no answering phase. Times in parentheses are phase seconds; wall is replay wall, excluding startup.

| Run | Wall s | Decode tok/s | Thinking tok/s (s) | Tool calls tok/s (s) | Overall tok/s | Prompt tok/s | Drafts accepted | Generated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| nv1 | 713.4 | 95.46 | 87.82 (89.9) | 101.30 (118.0) | 95.47 | 1652.3 | 72.41% | 21591 |
| c3r1 | 438.6 | 109.27 | 96.46 (57.1) | 117.23 (72.9) | 108.11 | 2805.4 | 69.49% | 16088 |
| g41 | 417.6 | 107.90 | 94.78 (60.4) | 117.72 (55.2) | 105.73 | 2873.6 | 70.09% | 14381 |
| nv2 | 686.4 | 94.41 | 87.47 (83.8) | 99.87 (97.4) | 94.14 | 1651.4 | 72.45% | 18786 |
| c3r2 | 487.2 | 109.16 | 100.78 (84.2) | 114.95 (93.6) | 108.23 | 2808.4 | 70.12% | 21410 |
| g42 | 472.8 | 108.35 | 99.86 (88.6) | 115.46 (80.1) | 107.27 | 2874.6 | 69.81% | 20431 |

Wall values above are rounded to 0.6 s from the summary's two-decimal minutes. Each run completed 36 requests, without request errors or prompt-token mismatches. Each read 789,288 new prompt tokens and reused 812,672. The recorded asset is `session-20261123`, requests 1–36; see `.ai/DATA.md`. The MTP drafter was loaded in each start.

| Config | Decode values; mean | Decode spread | Prompt values; mean | Prompt spread |
|---|---|---:|---|---:|
| nv | 95.46, 94.41; 94.94 | 1.11% | 1652.3, 1651.4; 1651.85 | 0.05% |
| c3r | 109.27, 109.16; 109.22 | 0.10% | 2805.4, 2808.4; 2806.9 | 0.11% |
| g4 | 107.90, 108.35; 108.13 | 0.42% | 2873.6, 2874.6; 2874.1 | 0.03% |

Spread = (maximum − minimum) / mean. Comparing means:

| Comparison | Decode | Prompt | Outside both observed spreads? |
|---|---:|---:|---|
| c3r / nv | +15.04% | +69.92% | Yes, both; ranges do not overlap |
| g4 / nv | +13.89% | +73.99% | Yes, both; ranges do not overlap |
| g4 / c3r | −1.00% | +2.39% | Yes, both; ranges do not overlap |
| g4-np / g4 | not measured | not measured | Unknown |

The front-priority contribution cannot be separated from the gate without `g4-np`. Phase rates are based on different generated text; the engine-wide rate is steadier.

## Starts and pipeline

`nv`: CUDA alone, drafter on the 4070; 5,499 expert slots and 32,768 resident KV cells. `c3r`: 4070 front / R9700 host, drafter on R9700, slots 7,680 / 5,856, 4,096 resident KV cells. `g4`: same cards, drafter on 4070, slots 7,658 / 6,427, 4,096 cells; each start logged window stream priority −2 (range 0..−5). The second R9700 held no model. These values were consistent across both starts of each config. Mixed configs use two pipeline windows and 15 front layers.

Pipeline and gate counts sum engine log lines including warm-up requests:

| Run | Windows | Speculative | On path | Rolled back | Below theta | Gate drafted on for B | Gate stopped at A |
|---|---:|---:|---:|---:|---:|---:|---:|
| c3r1 | 5850 | 4746 | 2257 | 2489 | 1066 | — | — |
| g41 | 5229 | 3223 | 1875 | 1348 | 1791 | 2904 | 413 |
| c3r2 | 7763 | 6332 | 3089 | 3243 | 1393 | — | — |
| g42 | 7313 | 4701 | 2673 | 2028 | 2355 | 4016 | 587 |

## System and safety

Power / utilisation while decoding uses probe samples aligned to `/metrics` generating intervals. Peak VRAM is over the entire start. CPU package power is the whole-start mean, not phase-specific. Prompt-phase power/utilisation could not be reliably isolated: per-request prompt timestamps were not saved. Whole-start GPU figures and the individual samples are in `out/handoff-0150/sys.md` and `system-*.jsonl`.

| Run | 4070 decode W / % | Active R9700 decode W / % | Idle R9700 decode W / % | Peak VRAM 4070 / active R9700 MiB | CPU package W |
|---|---:|---:|---:|---:|---:|
| nv1 | 171.8 / 100.0 | 11.5 / 1.0 | 12.8 / 0.9 | 15871 / 57 | 64.9 |
| c3r1 | 83.0 / 28.1 | 283.6 / 98.0 | 12.9 / 0.9 | 14549 / 16059 | 65.8 |
| g41 | 125.4 / 45.6 | 214.6 / 89.6 | 13.0 / 0.9 | 15581 / 16053 | 65.2 |
| nv2 | 169.0 / 100.0 | 12.0 / 1.0 | 13.0 / 0.9 | 15871 / 57 | 62.7 |
| c3r2 | 85.4 / 28.7 | 284.4 / 98.1 | 13.0 / 0.9 | 14549 / 16058 | 70.2 |
| g42 | 132.8 / 48.0 | 219.0 / 90.4 | 13.0 / 0.9 | 15581 / 16050 | 69.4 |

Idle R9700 peak VRAM was 57–58 MiB in every start. Minimum MemAvailable was 5,814 / 6,014 MiB in nv and 2,751–3,089 MiB in the mixed runs; peak swap 574–685 MiB. No PSI watchdog stop. No non-finite events, window or chain failures, or `hogged CPU` warnings found. Driver pause count / maximum ms: nv1 0 / 0, c3r1 2 / 485, g41 10 / 2708, nv2 0 / 0, c3r2 1 / 361, g42 10 / 3361. Mixed runs logged KV streaming overflow; they continued.

## Conditions and evidence

- Builds from report 0149, commit `13ec5348b`; server/tools on handoff revision `d4d7eef3d`. Configs are in `out/handoff-0150/configs/`; `nv` is 0133's `nv-fair` with the 0149 CUDA engine. All configs set `STRATA_DECODE_TIMING=1`.
- Six sequential fresh starts, 56.1 minutes including startup and checks; order nv1, c3r1, g41, nv2, c3r2, g42. At 56.1 minutes, the seventh was skipped rather than risk exceeding 60 minutes. `g4-np` was configured but not run.
- Each job used its own transient user service, `bench_set.py --tool replay --sysprobe --no-thp`, `HSA_ENABLE_SDMA=0` in config and environment, and a 40%-for-10s memory PSI cooperative-stop watchdog. Runner: `.ai/runs/0150-runner.py`; driver and logs: `out/handoff-0150/`.
- All six after-run checks normal; kernel excerpts empty. The benchmark exited 0 in each. Summaries: `out/handoff-0150/{replay-summary.md,summary.txt,sys.md}`; per-run requests, metrics, probe and engine logs under `out/handoff-0150/replay-*/`.
- Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `session-20261123` (manifest `.ai/DATA.md`). No live pi run was requested or performed.
