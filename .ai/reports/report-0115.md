# Report 0115

**Completed:** six alternating fresh-start benchmarks on 2× Radeon AI PRO R9700, using the 0109 HIP engine, IQ3_XXS pack and MTP drafter, 262K context and 32K resident K/V. Each used `--runs 3 --long 64k,128k`. All six exited 0 with normal after-run checks. The measured median prompt throughput with SDMA off was 0.5–1.4% below SDMA on; at 16K the ranges overlap, so there is no measurable difference by the handoff's criterion. The other prompt ranges do not overlap. This small measured cost does not establish that SDMA on is safe; the first rule remains.

Each cell is the median of three fresh-start benchmark medians, with the range of those three medians. Difference is `(off/on − 1) × 100`.

| Metric (tok/s) | SDMA off, median (range) | SDMA on, median (range) | Off vs on | Range comparison |
|---|---:|---:|---:|---|
| 4K prompt | 2907.9 (2906.6–2938.3) | 2946.0 (2941.7–2946.3) | −1.29% | separate |
| 16K prompt | 4053.0 (4051.4–4084.4) | 4072.8 (4050.9–4073.8) | −0.49% | overlap; no measurable difference |
| 32K prompt | 4557.5 (4556.6–4590.7) | 4608.5 (4606.1–4609.1) | −1.11% | separate |
| 64K prompt | 5492.9 (5488.7–5527.6) | 5550.6 (5549.1–5552.1) | −1.04% | separate |
| 128K prompt | 5906.0 (5875.3–5911.1) | 5992.3 (5991.4–5998.4) | −1.44% | separate |
| Chat decode | 92.6 (91.4–93.5) | 91.7 (85.7–92.1) | +0.98% | overlap; no measurable difference |
| Agent decode | 97.7 (96.5–99.2) | 92.8 (91.9–96.8) | +5.28% | overlap; no measurable difference |

## Checks and limits

- Dry-run config copies have `HSA_ENABLE_SDMA=0` for all three off runs and `1` for all three on runs, and `drafting: mtp` for all six. `bench_set.py` also sets the corresponding value in the benchmark subprocess environment. The six result READMEs report `Drafter: MTP draft layer`. Neither the retained engine log nor the six engine log excerpts print the SDMA value, so the effective HIP setting was not independently confirmed from engine output or process environment.
- Per run, in order `off-1`, `on-1`, `off-2`, `on-2`, `off-3`, `on-3`: no failed requests reported, no scoped kernel lines in the saved after-run logs, and normal after-run checks. No `workqueue ... hogged CPU` warning was found over the set. No engine/server process remained after the set. Each benchmark took about 3.5 minutes.
- The requested fast-forward of `out/handoff-0109/hip` would write to another handoff's archive, contrary to `.ai/PROJECT.md`. Instead the benchmark used the main checkout at the requested `d3c7ec7d5` for the server and benchmark tool, and the same absolute-path 0109 HIP engine and model inputs. The server and engine source trees do not differ between the old checkout and the requested commit; the benchmark tool differs in machine-report rendering. The source config was copied to `out/handoff-0115/source-config.json`, with working directory and engine log redirected there, leaving the 0109 archive untouched.
- Raw configs, result folders, logs, and `summary.md` are in `out/handoff-0115/`. No source code was changed.
