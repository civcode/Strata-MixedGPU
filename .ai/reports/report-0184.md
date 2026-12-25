# Report 0184

## Verdict

- **Setup 1+2: no difference shown.** Mean plain decode was 148.99 tok/s versus 149.63 for bench, **−0.4%**. The two ranges were apart, but the difference was well under the required 3%.
- **The user's configuration: no difference shown.** Mean plain decode was 150.03 tok/s versus 150.34 for bench, **−0.2%**; the ranges overlapped.

This test does not show that the benchmark environment slows decode by the specified criterion. It changes THP and the system probe together, so it cannot isolate either. It does not test the recording proxy or pi. Decode is total engine-predicted tokens divided by total engine-predicted time. Two runs per variant, one slice; small differences are not conclusive.

**Status: completed, with measurement limitations.** All eight runs completed once, in the specified order; all after-run checks were normal. No build, engine change or server change. `HSA_ENABLE_SDMA=0` throughout; the memory-pressure watchdog was active in all runs. CPU tests: 164 passed. The configuration was copied to `out/handoff-0184/configs/`; the original was read only. The meter supplied no sound samples in `set-bench-1`, and only partial coverage in `usr-bench-1`; those runs were not repeated.

The explicit instruction was: “The four \"plain\" runs go without --no-thp and without the system probe, on my word. The memory watchdog stays on in all runs.” This overrides the standing `--no-thp` requirement for these four runs; THP can change memory behavior.

## Setup against the user's configuration

The same `session-0156b` late slice (73 requests, greedy, `--as-live`) was used in all runs. Mean of two runs in each environment:

| Environment | Setup decode | User decode | Setup thinking | User thinking | Setup tool calls | User tool calls | Setup reading s | User reading s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bench | 149.63 | 150.34 | 111.51 | 109.46 | 155.93 | 156.93 | 26.94 | 31.35 |
| Plain | 148.99 | 150.03 | 109.45 | 110.13 | 155.43 | 156.64 | 26.07 | 30.83 |

Rates are tok/s. User-config decode was +0.5% bench and +0.7% plain; reading took +16.4% and +18.2%, respectively. The ranges overlap for decode and phase speeds; reading times are apart in both environments. These are one slice and two starts, not a general ranking. Different output lengths and thinking shares remain even on the same recorded inputs.

## Checks and run quality

`set-plain-1` showed `THP_enabled: 1` in an engine's `/proc` status; inspection found no system-probe process beside it. The intended live `/proc` check of `set-bench-1` was missed because the engine process name was incorrectly selected. The runner invoked the no-THP bench path, but its actual process state was not directly verified; `set-bench-2` later showed `THP_enabled: 0`. No run was repeated to fill this gap.

`usr-bench-1` and `set-bench-1` each read **26,758 new tokens** over 73 requests, with 69 answers cached first. Both logs had zero `pin=... ignored` and zero pin-not-kept messages. The older engine therefore passed the handoff's check and the remaining user runs proceeded. All eight replays had zero prompt mismatches; MTP draft layers were loaded.

Driver pauses (count / total seconds), in run order: `set-bench-1` 6/1.49, `set-plain-1` 1/0.46, `usr-bench-1` 4/1.12, `usr-plain-1` 0/0, `set-plain-2` 0/0, `set-bench-2` 2/0.80, `usr-plain-2` 1/0.39, `usr-bench-2` 1/0.11. Engine-log searches found no non-finite events, window failures or link errors. Lowest sampled MemAvailable in bench runs was 46,097 / 46,265 / 46,041 / 46,223 MiB for set-1 / usr-1 / set-2 / usr-2; peak swap use was zero. Plain runs had no system probe, so their MemAvailable minima are not available.

## Sound, power, fans and temperature: bench runs

The interval is from the first timed request to the last request's end, excluding explicitly timestamped untimed cache-preparation requests; pauses remain included. Sound is dB(A), one meter reading per timestamp; L90 is the 10th percentile. The meter distance from the case was given as “... cm” and is **unspecified**, not measured. Sound may contain other room sources.

| Run | Sound readings / timed system samples with A-weighted sound | Median dB(A) | L90 dB(A) | Loudest dB(A) |
|---|---:|---:|---:|---:|
| set-bench-1 | 0 / 1,353 | — | — | — |
| set-bench-2 | 373 / 1,322 | 44.1 | 37.3 | 56.1 |
| usr-bench-1 | 313 / 1,335 (1,094 samples had sound) | 53.2 | 40.2 | 59.7 |
| usr-bench-2 | 377 / 1,335 | 53.1 | 40.0 | 62.0 |

System sampling is approximately four times per second while meter readings are approximately once per second, so the two counts have different denominators. In set-bench-2 and usr-bench-2 every timed system sample had sound. The usr-bench-1 values cover only the available portion and may be biased; set-bench-1 has no sound data. Consequently the apparent roughly 9 dB difference in median between the available setup run and the user runs is not a two-run-per-setup sound comparison.

Mean power, mean / peak fan percentage, and hottest measured temperature. Temperature is AMD junction and NVIDIA core, °C; the sensors are not identical.

| Run | Card | Mean W | Fan mean / peak % | Hottest °C |
|---|---|---:|---:|---:|
| set-bench-1 | R9700 `03:00` | 160.3 | 38.5 / 43.9 | 87 |
| | R9700 `07:00` | 135.5 | 37.1 / 44.7 | 89 |
| | 4070 | 135.4 | 32.0 / 97.0 | 64 |
| set-bench-2 | R9700 `03:00` | 166.4 | 38.3 / 56.9 | 91 |
| | R9700 `07:00` | 144.9 | 37.4 / 58.8 | 97 |
| | 4070 | 135.0 | 31.5 / 35.0 | 71 |
| usr-bench-1 | R9700 `03:00` | 168.5 | 38.8 / 49.8 | 90 |
| | R9700 `07:00` | 214.8 | 56.9 / 75.7 | 105 |
| | 4070 | 108.1 | 30.6 / 34.0 | 63 |
| usr-bench-2 | R9700 `03:00` | 167.0 | 38.4 / 51.0 | 92 |
| | R9700 `07:00` | 215.2 | 54.8 / 71.0 | 105 |
| | 4070 | 108.3 | 30.6 / 34.0 | 65 |

The user's configuration moved load from the 4070 to R9700 `07:00`: its mean was about 215 W and fan 55–57%, against 136–145 W and 37% for setup. This accompanies similar decode in this slice. Peak sound and fan values are sampled maxima, not necessarily simultaneous.

## Session time

For the same 49,934 recorded written tokens, including reading and rest, the following are from `replay_session.py`'s session-time calculation. Speedup is against `set-bench-1` on this one slice, not a nine-slice claim. Greedy replays can write faster than live sampled work.

| Run | Session time s | Speedup |
|---|---:|---:|
| set-bench-1 | 397.20 | 1.000 |
| set-plain-1 | 397.80 | 0.999 |
| usr-bench-1 | 401.07 | 0.990 |
| usr-plain-1 | 404.47 | 0.982 |
| set-plain-2 | 395.96 | 1.003 |
| set-bench-2 | 396.02 | 1.003 |
| usr-plain-2 | 394.95 | 1.006 |
| usr-bench-2 | 397.62 | 0.999 |

## Comparison tables

The following are from `0184-compare.py`. Tokens per step are computed from accepted drafts; the environment comparisons are too small to attribute to either step duration or tokens per step.


### setup's 1+2

| | set-bench-1 | set-bench-2 | set-plain-1 | set-plain-2 | plain against bench |
|---|---:|---:|---:|---:|---:|
| decode tok/s | 149.32 | 149.94 | 148.68 | 149.30 | -0.4% |
| overall by the phase script | 147.34 | 148.09 | 147.10 | 147.56 | -0.3% |
| thinking tok/s | 107.64 | 115.38 | 111.52 | 107.37 | -1.9% |
| tool calls tok/s | 156.27 | 155.58 | 155.25 | 155.60 | -0.3% |
| thinking, % of tokens | 13.42 | 14.51 | 14.13 | 12.13 | -6.0% |
| drafts accepted % | 86.24 | 86.64 | 86.72 | 86.65 | +0.3% |
| tokens per step | 1.97 | 1.95 | 1.95 | 1.96 | -0.4% |
| ms per step | 13.21 | 13.03 | 13.11 | 13.12 | -0.0% |
| reading s | 26.89 | 26.99 | 26.30 | 25.85 | -3.2% |
| Prompts, average of all, tok/s | 995.00 | 991.50 | 1,017 | 1,035 | +3.3% |
| tokens written | 41,125 | 40,215 | 39,482 | 40,191 | -2.0% |

setup's 1+2: decode plain against bench -0.4%, runs apart: no difference shown (under 3% or overlapping)

### the Human User's configuration

| | usr-bench-1 | usr-bench-2 | usr-plain-1 | usr-plain-2 | plain against bench |
|---|---:|---:|---:|---:|---:|
| decode tok/s | 149.61 | 151.07 | 148.03 | 152.03 | -0.2% |
| overall by the phase script | 148.24 | 149.73 | 146.27 | 150.67 | -0.3% |
| thinking tok/s | 108.54 | 110.38 | 110.24 | 110.01 | +0.6% |
| tool calls tok/s | 157.80 | 156.05 | 154.67 | 158.61 | -0.2% |
| thinking, % of tokens | 14.21 | 10.20 | 14.25 | 11.92 | +7.2% |
| drafts accepted % | 88.02 | 87.40 | 85.64 | 87.67 | -1.2% |
| tokens per step | 1.90 | 1.94 | 1.93 | 1.95 | +1.2% |
| ms per step | 12.68 | 12.84 | 13.06 | 12.82 | +1.4% |
| reading s | 31.57 | 31.13 | 31.01 | 30.64 | -1.7% |
| Prompts, average of all, tok/s | 847.50 | 859.60 | 862.90 | 873.20 | +1.7% |
| tokens written | 39,990 | 40,459 | 39,858 | 40,668 | +0.1% |

the Human User's configuration: decode plain against bench -0.2%, runs overlapping: no difference shown (under 3% or overlapping)

## Evidence

Run outputs, logs, copied configs, comparison and system-probe data: `out/handoff-0184/`. Input: `session-0156b` in `.ai/DATA.md`.
