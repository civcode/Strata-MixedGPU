# Report 0129

**Incomplete: one session ended early with an engine error.** All nine after-run checks were normal, but `1+2-stage0-2` ran pi for only 11.28 minutes: its final response reported `verify: the window never finished; its GPU waits were released and the GPU finished (#267)`. Pi nevertheless exited 0, so the benchmark summary and the automatic report initially mislabeled the set as completed. The table includes that shortened session and is preliminary; it does not meet the requested three 15-minute sessions for that variant.

## Measurements

Three independent live pi sessions per variant, where present; `1+2-stage0-2` is shortened as noted above. Values are median (min–max; sample count). Rates exclude within-phase stalled intervals; stalls are seconds. The workloads are live trajectories, not identical requests. Draft accepted and offered counts have separate medians and ranges. Ranges are observed run ranges, not confidence intervals.

| Variant | Thinking tok/s | Tool-call tok/s | Accepted / offered | Stalled seconds thinking / tool | Requests | Effective tok/s |
|---|---|---|---|---|---|---|
| 2xr9700 (0128) | 86.6 (82.1–90.2; n=3) | 139.1 (133.9–141.0; n=3) | 66818 (59753–68360; n=3) / 92747 (83958–95383; n=3) | 0.0 (0.0–0.0; n=3) / 0.0 (0.0–0.0; n=3) | 68 (51–73; n=3) | 114.9 |
| 2xr9700-serial (0129) | 84.0 (81.4–85.1; n=3) | 120.6 (119.5–121.3; n=3) | 58715 (55791–62084; n=3) / 77952 (73131–80502; n=3) | 0.0 (0.0–0.0; n=3) / 0.0 (0.0–1.0; n=3) | 37 (31–81; n=3) | 104.7 |
| maxperf (0128) | 107.1 (105.2–115.4; n=3) | 157.0 (156.8–161.7; n=3) | 50105 (5033–52715; n=3) / 61418 (6433–63000; n=3) | 0.8 (0.0–1.2; n=3) / 0.0 (0.0–0.0; n=3) | 51 (18–72; n=3) | 135.1 |
| maxperf-hwq2 (0129) | 107.4 (106.1–114.7; n=3) | 159.8 (158.4–160.5; n=3) | 54346 (52409–54571; n=3) / 65943 (62784–65955; n=3) | 0.5 (0.0–0.8; n=3) / 0.0 (0.0–0.0; n=3) | 80 (77–91; n=3) | 136.6 |
| 1+2 (0128) | 96.3 (92.1–96.3; n=3) | 148.3 (145.7–151.2; n=3) | 66282 (64544–71374; n=3) / 92294 (92156–100406; n=3) | 0.0 (0.0–1.3; n=3) / 0.0 (0.0–0.5; n=3) | 76 (49–79; n=3) | 124.8 |
| 1+2-stage0 (0129) | 102.1 (96.7–104.2; n=3) | 150.4 (145.8–154.9; n=3) | 69254 (48666–69691; n=3) / 96519 (68783–97812; n=3) | 2.5 (0.0–9.3; n=3) / 0.8 (0.0–1.5; n=3) | 65 (53–80; n=3) | 129.1 |

Effective tok/s is `1 / (0.348 / median thinking + 0.652 / median tool calls)`; it is a weighted model, not an observed end-to-end rate.

| Comparison | Thinking | Tool call | Effective |
|---|---|---|---|
| 2xr9700-serial / 2xr9700 | -3.0% (ranges overlap) | -13.3% (ranges apart) | -8.8% |
| maxperf-hwq2 / maxperf | +0.3% (ranges overlap) | +1.8% (ranges overlap) | +1.1% |
| 1+2-stage0 / 1+2 | +6.0% (ranges apart) | +1.4% (ranges overlap) | +3.4% |

## Engine logs

The three report 0128 `2xr9700` runs all log `--pipeline-windows 2 is on by default` and `two verifiers per stage, 2 stages overlap across windows`; each logs the draft layer loaded at 837 MiB. The draft-load line alone does not identify a device.

- **2xr9700-serial-1:** `strata mtp: draft layer loaded, 835 MiB of VRAM (experts 675, dense 111), files read in 0.28 s (2822 MiB/s)`
- **2xr9700-serial-2:** `strata mtp: draft layer loaded, 835 MiB of VRAM (experts 675, dense 111), files read in 0.29 s (2740 MiB/s)`
- **2xr9700-serial-3:** `strata mtp: draft layer loaded, 835 MiB of VRAM (experts 675, dense 111), files read in 0.30 s (2639 MiB/s)`
- **maxperf-hwq2-1:** `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card (STRATA_MTP_STAGE0=1 asks for it): the draft chain then shares the last card with its window and the pipeline lost to the serial loop on 2x R9700 before 0.1.44 (docs/MULTI_GPU.md); kept as asked, --pipeline-windows 0 turns it off`; `strata mtp: draft layer loaded, 1093 MiB of VRAM (experts 675, dense 111), files read in 0.43 s (1819 MiB/s)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`
- **maxperf-hwq2-2:** `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card (STRATA_MTP_STAGE0=1 asks for it): the draft chain then shares the last card with its window and the pipeline lost to the serial loop on 2x R9700 before 0.1.44 (docs/MULTI_GPU.md); kept as asked, --pipeline-windows 0 turns it off`; `strata mtp: draft layer loaded, 1093 MiB of VRAM (experts 675, dense 111), files read in 0.43 s (1834 MiB/s)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`
- **maxperf-hwq2-3:** `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card (STRATA_MTP_STAGE0=1 asks for it): the draft chain then shares the last card with its window and the pipeline lost to the serial loop on 2x R9700 before 0.1.44 (docs/MULTI_GPU.md); kept as asked, --pipeline-windows 0 turns it off`; `strata mtp: draft layer loaded, 1093 MiB of VRAM (experts 675, dense 111), files read in 0.44 s (1781 MiB/s)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`
- **1+2-stage0-1:** `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card (STRATA_MTP_STAGE0=1 asks for it): the draft chain then shares the last card with its window and the pipeline lost to the serial loop on 2x R9700 before 0.1.44 (docs/MULTI_GPU.md); kept as asked, --pipeline-windows 0 turns it off`; `strata mtp: draft layer loaded, 837 MiB of VRAM (experts 675, dense 111), files read in 0.34 s (2342 MiB/s)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`
- **1+2-stage0-2:** `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card (STRATA_MTP_STAGE0=1 asks for it): the draft chain then shares the last card with its window and the pipeline lost to the serial loop on 2x R9700 before 0.1.44 (docs/MULTI_GPU.md); kept as asked, --pipeline-windows 0 turns it off`; `strata mtp: draft layer loaded, 837 MiB of VRAM (experts 675, dense 111), files read in 0.33 s (2414 MiB/s)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`
- **1+2-stage0-3:** `strata generate: note: --pipeline-windows 2 on a layer split of two stages without the draft layer on the first card (STRATA_MTP_STAGE0=1 asks for it): the draft chain then shares the last card with its window and the pipeline lost to the serial loop on 2x R9700 before 0.1.44 (docs/MULTI_GPU.md); kept as asked, --pipeline-windows 0 turns it off`; `strata mtp: draft layer loaded, 837 MiB of VRAM (experts 675, dense 111), files read in 0.34 s (2326 MiB/s)`; `strata serve: --pipeline-windows 2: two verifiers per stage, 2 stages overlap across windows (decode too; the GDN snapshots beside the window)`

A draft-load line does not state the physical GPU. Where the engine emits the pipeline warning, its text describes the draft chain as sharing the last card; otherwise physical placement is not established by that line alone. `STRATA_MTP_STAGE0=0` is the requested setting, not independent proof of device placement.

## Configuration, safety and evidence

The 0128 configs were copied with only the requested change: `2xr9700-serial` adds `--pipeline-windows 0`; `maxperf-hwq2` adds `GPU_MAX_HW_QUEUES=2`; and `1+2-stage0` adds `STRATA_MTP_STAGE0=0`. Engines, pi workload and arguments match 0128. `HSA_ENABLE_SDMA=0` was set in configs and environment; transparent huge pages were disabled and the memory-pressure watchdog was used. The runner requests cooperative GPU-process shutdown; an OS OOM kill can still force termination. Runs were ordered by variant in three rounds. The watchdog and separate service do not guarantee immunity from sudden OS OOM kills.

The config copies, dry run, service log, per-run checks and phase reports are in `out/handoff-0129/`; `phases-only.md` covers the new sessions and `phases.md` includes their 0128 counterparts. The first-round phase gate is `first-round-check.json`. In the shortened run the engine logged multiple graphics-driver pauses, longest 17,639 ms; this does not establish the cause of the verify failure. The post-run hardware check was normal. A separate 15-minute retry is running under `strata-bench-0129-retry.service`, with the same config and safeguards; its output is in `out/handoff-0129/retry/`. The retry is outside the original alternating order. The current tables do not include it.
