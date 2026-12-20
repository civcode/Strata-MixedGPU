# Report 0141

**Completed within the handoff's stop condition.** Giving the AMD host another 1,000 MiB raised its expert cache by 559 slots, but did not show a decode gain in these two-run samples. The all-cards split built, but its own eligibility rule refused this IQ3_XXS model on two R9700s; per the handoff, neither part 2 configuration was run. No claim about split-engine speed is possible.

## More host room

Four fresh starts alternated r16550 / r15550 / r16550 / r15550. Engines were report 0139's build at `339cc63bc`, without timing instrumentation. RTX 4070 Ti SUPER + one R9700; 15 front layers, front reserve 300 MiB, CPU vision, shared arena, 262144 context, int8 KV, serial windows and 15 pool workers. The server actually selected **4096 resident KV**, `spec=6`, MTP `mtp_max=4`, and 16384-token prefill chunks. Front cache was 7680 slots. Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite` in `.ai/DATA.md`.

| Host reserve MiB | Host slots, both starts | Resident KV | Active R9700 peak VRAM MiB, a / b | Request-history hit rate %, a / b |
|---|---:|---:|---:|---:|
| 16550 | 5947 | 4096 | 16147 / 16147 | 93.69 / 95.43 |
| 15550 | 6506 | 4096 | 17144 / 17145 | 95.29 / 95.01 |

Hit rate is the unweighted mean of the 12 reported request-history `hit_rate` values per start, not a weighted count of expert uses. These rates overlap; generated responses differ.

Quick bench `--runs 1 --long --think`: each cell is the two fresh-start results, followed by their median. Chat is the median of three replies per start; agent is the median of five follow-up turns. Prompt is one request per length and start. Percentages compare the two-start medians.

| tok/s | r16550 a / b (median) | r15550 a / b (median) | Change |
|---|---:|---:|---:|
| 4K prompt | 1607.0 / 1581.5 (1594.3) | 1696.2 / 1697.2 (1696.7) | +6.4% |
| 16K prompt | 2680.9 / 2659.6 (2670.3) | 2505.0 / 2700.5 (2602.8) | -2.5% |
| 32K prompt | 2943.1 / 2968.3 (2955.7) | 3044.8 / 3207.6 (3126.2) | +5.8% |
| Chat decode | 92.8 / 95.2 (94.0) | 86.5 / 98.3 (92.4) | -1.7% |
| Agent decode | 87.4 / 99.3 (93.4) | 95.6 / 91.0 (93.3) | -0.1% |

The 16K and both decode ranges overlap: **no measurable difference** in this small check. Prompt 4K and 32K ranges are apart here, but two starts are fewer than the standing three-run benchmark standard, so these are leads, not established gains. Building the split engine ran concurrently with the first three GPU jobs, a potential CPU and memory contention confound; the fourth did not overlap the build. Moving the drafter is not justified by a clear decode gain in this check; freeing memory is only a proxy, not a test of moving it.

## Two-R9700 split

`packaging/build_split_hip.sh` succeeded with vendored ggml, `CARDS=2`, `ARCHS=gfx1201`, ROCm 10.1 and 28 jobs; its binary checks passed. The build log and binary are in `out/handoff-0141/`.

After the four runs, `split_engine.scan_model` scanned the actual `model-iq3_xxs` shards, `probe_amd_cards([0,1])` supplied the two real cards, and `decide` ran at 131072 context with `allow_untested=True` and actual available RAM. Its line was:

> Using the normal layer split: the model's routed experts use IQ2_XS/IQ2_XXS, which it does not read; the token embeddings are IQ3_S, which it cannot convert to Q8_0; the shared expert is IQ3_S/Q2_0, which it cannot read; all the experts do not fit in the cards' memory (each card needs about 32 GiB, has 31 GiB free).

The rule estimates 32.28 GiB per card versus 31.12 GiB after its 700 MiB free reserve; it estimated 34.08 GiB RAM plus its 8 GiB spare, against 56.71 GiB available. The model's mixed tensor types make its name misleading. The fit rule does not depend on context below the limit, so lowering context cannot clear these refusals. The requested layer/split comparison, startup exchange path, power and memory measurements were therefore not run; bypassing the rule was not authorized.

## Safety and observations

All four GPU jobs ran sequentially detached through `bench_set.py` in a separate transient user service, `--no-thp`, with `HSA_ENABLE_SDMA=0` in the service and every config, and the 40% PSI-full avg10 / 10-second cooperative watchdog. All exits were 0; after-run checks were normal, no watchdog stop, and no GPU process remained. Shutdown was cooperative. No non-finite events or window failures were found in any engine log. Driver pause lines (count / longest ms): r16550-a 3 / 1822, r15550-a 6 / 3070, r16550-b 3 / 1700, r15550-b 3 / 1619; lines are counters, not necessarily individual continuous stalls. KV overflow notices appeared in every run.

System probe covers startup and shutdown. In run order, minimum MemAvailable MiB was 3992 / 3510 / 3849 / 4291, peak swap MiB 2098 / 837 / 1257 / 1135. Average CPU package W was 118.7 / 76.0 / 73.6 / 63.2; active R9700 108.5 / 124.0 / 124.9 / 122.3 W; idle R9700 12.8 / 13.0 / 13.0 / 13.0 W; NVIDIA 69.7 / 70.0 / 70.3 / 68.7 W. CPU power in the first three runs includes the concurrent build. Sampled power peaks can exceed the nominal cap due to sampling windows.

Evidence: `out/handoff-0141/quick/` (configs, logs, request histories, system probes, after-run checks), `systems.md`, `split-decision.txt`, `build-split.log`, `runner.log`. Runner: `.ai/runs/0141-runner.py`. No pi sessions or pi-agent folders.
