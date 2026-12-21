# Report 0148 — 1+1 at 16 GB, 16 front layers: serial and c3, with and without `STRATA_SPEC_COST=1`

**Done: four quick starts and four 10-minute pi sessions; all eight after-run checks normal.** One start and one session per config, so no spread (report 0123: 0.8% thinking, 2.6% tool calls between 15-minute sessions of one config). Every session wrote code for the full 10 minutes (none ended early, none went off task), but the sessions followed different live trajectories: `ser-cost` spent only 73 s thinking (466 s writing tool calls), `c3-cost` 326 s thinking and 196 s tool calls, so its thinking and tool rates come from very different amounts of work.

- **The cost-aware window is not a measurable gain.** `ser-cost` against `ser`: effective 35/65 **+2.7%**; `c3-cost` against `c3`: **-2.9%**. Opposite signs, both within a one-session scale of 1-3% (thinking differs +2.9% / -4.9% by stall-inclusive mean). The window does change what is verified: drafts accepted / offered 0.763 → 0.868 for serial, but 0.715 → 0.670 for c3 (lower, not higher).
- **c3 against serial (no cost rule):** effective **+4.1%** (thinking +6.2%, tool calls +3.3%); in report 0147 it was +2.7%. Over both reports c3 is 3-4% ahead of serial at 16 GB, but each is one session. With the cost rule c3-cost is -1.7% against ser-cost.
- **Against the 4070 alone (report 0133, another night and build; thinking 90.5, tool calls 124.1, effective 112.4):** `c3` -1.0%, `c3-cost` -3.9%, `ser-cost` -2.3%, `ser` -4.9% effective. `c3` is the closest, within one session's scale.
- **Energy per token:** `ser-cost` 2.99 J (-8.3% against `ser` 3.26), `c3-cost` 4.33 J (+10.9% against `c3` 3.90). Side note only (different token counts and phase mixes).

Engines: report 0145's build of `feat/pipelined-1plus1` (`out/handoff-0145/final/{hip,cuda}/strata`, `8a1ee942a`), server from this checkout (`release/mixed-split-preview`, `da6b0d119`); no engine change.

## Per config, from the start logs

Common (report 0147's `16-ser` / `16-c3`): 16 front layers, host reserve 16,550 MiB, front reserve 300 MiB, vision on the CPU, shared arena, MTP 4 (`engine.json`: drafting `mtp`, `mtp_max 4`), `auto:16384`, 262,144 context, INT8 K/V. The drafter is on the R9700 in all four (`STRATA_MTP_STAGE0=0` in the c3 configs; no "drafter is here" line in any log). Only `STRATA_SPEC_COST` differs (`out/handoff-0148/configs/`).

| Config | Pipeline mode | `STRATA_SPEC_COST` in the HIP host process (`/proc/PID/environ`, quick start) | Resident K/V | Expert slots R9700 / 4070 | Peak VRAM R9700 / 4070 MiB (pi) |
|---|---|---|---:|---:|---:|
| `ser` | serial | unset | 4,096 | 5,941 / 8,192 | 16,134 / 15,207 |
| `ser-cost` | serial | `1` | 4,096 | 5,941 / 8,192 | 16,132 / 15,207 |
| `c3` | `--pipeline-windows 2` ("front process 0-15, local stage 16-47") | unset | 4,096 | 5,853 / 8,192 | 16,061 / 15,389 |
| `c3-cost` | `--pipeline-windows 2` | `1` | 4,096 | 5,853 / 8,192 | 16,061 / 15,389 |

`HSA_ENABLE_SDMA=0` was in the host process of all four (also `STRATA_MTP_STAGE0=0` in both c3 configs). The slots and K/V equal report 0147's `16-ser` / `16-c3` (5,941 / 5,853; 4,096).

## pi, 10 minutes each (one session per config)

Report 0128's pi arguments, thinking on. All four ran the full 10 minutes. Rates from `phase_probe.py report` (`out/handoff-0148/phases.md`); effective = `0.35 × thinking + 0.65 × tool` from the stall-inclusive means (time mix).

| Config | Thinking tok/s median (p25-p75) | Tool-call tok/s median (p25-p75) | Stall-incl. means (think / tool) | Effective 35/65 | Stalled s (think / tool) | Seconds writing (think / tool) | Requests | Drafts accepted / offered (all phases) | Largest prompt |
|---|---|---|---|---:|---|---|---:|---:|---:|
| `ser` | 81.3 (78.1-86.5) | 119.3 (113.5-126.7) | 83.2 / 119.6 | 106.9 | 0 / 0 | 152 / 359 | 75 | 0.763 | 86,086 |
| `ser-cost` | 89.8 (86.0-96.2) | 110.9 (106.8-118.3) | 85.6 / 122.8 | 109.8 | 0.5 / 0.5 | 73 / 466 | 29 | 0.868 | 50,684 |
| `c3` | 85.9 (82.6-90.6) | 123.7 (117.4-129.3) | 88.4 / 123.5 | 111.2 | 0.2 / 0 | 214 / 312 | 47 | 0.715 | 91,667 |
| `c3-cost` | 86.3 (81.6-96.3) | 121.1 (115.2-126.3) | 84.1 / 120.8 | 108.0 | 6.0 / 0 | 326 / 196 | 31 | 0.670 | 85,108 |

Drafts accepted / offered and tokens per window **by phase** are not in the telemetry (the phase report has the whole-session ratio only; the per-request history carries no phase); tokens per window are not recorded. The overall ratios are in the table. Report 0147's `16-ser` / `16-c3` (same configs, other night): effective 107.5 / 110.4, accepted/offered 0.731 / 0.698.

Prompt tok/s by new tokens read (engine prompt time, median [range], n):

| New tokens | `ser` | `ser-cost` | `c3` | `c3-cost` |
|---|---|---|---|---|
| <1K | 158 [84-1,070] (68) | 177 [148-916] (22) | 163 [83-1,182] (39) | 202 [121-1,093] (23) |
| 1-4K | 1,615 (1) | 1,373 [1,243-1,491] (4) | 1,228 [1,096-1,308] (3) | 1,376 [1,334-1,455] (3) |
| 4-16K | 1,665 [1,417-2,157] (6) | 1,959 [1,478-2,356] (3) | 1,942 [1,423-2,421] (5) | 2,189 [947-2,252] (5) |
| 16K+ | none | none | none | none |

## Comparisons (pi), percent

Stall-inclusive mean [segment median]; effective 35/65.

| Comparison | Thinking | Tool calls | Effective |
|---|---:|---:|---:|
| `ser-cost` / `ser` | +2.9% [+10.5%] | +2.7% [-7.0%] | +2.7% |
| `c3-cost` / `c3` | -4.9% [+0.5%] | -2.2% [-2.1%] | -2.9% |
| `c3` / `ser` | +6.2% [+5.7%] | +3.3% [+3.7%] | +4.1% |
| `c3-cost` / `ser-cost` | -1.8% [-3.9%] | -1.6% [+9.2%] | -1.7% |
| `ser` / 4070 alone (0133) | -8.1% | -3.6% | -4.9% |
| `ser-cost` / 4070 alone | -5.4% | -1.0% | -2.3% |
| `c3` / 4070 alone | -2.3% | -0.5% | -1.0% |
| `c3-cost` / 4070 alone | -7.1% | -2.7% | -3.9% |
| `ser` / 0147 `16-ser` (same config) | -5.6% | +1.4% | -0.6% |
| `c3` / 0147 `16-c3` (same config) | +5.0% | -0.8% | +0.7% |

Reading: the same config measured twice (`ser` against 0147's `16-ser`, `c3` against `16-c3`) moves -5.6% / +5.0% in thinking and 1-1.4% in tool calls between nights, so thinking differences below about 6% are not findings, and tool-call differences below 2-3% are not either. Nothing here reaches that scale except possibly `c3` against `ser` in thinking (+6.2%, with +5.0% in the other direction for the 0147 pair of the same configs). The 4070-alone reference is another night and build.

## Quick bench (`--runs 1 --long --think`, one start each)

Tok/s; no ranges. 0147's `16-ser` / `16-c3` are the same configs a night earlier.

| Config | 4K prompt | 16K prompt | 32K prompt | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| `ser` | 1,595.5 | 2,691.4 | 3,225.4 | 100.6 | 94.0 |
| `ser-cost` | 1,674.6 | 2,670.9 | 3,194.4 | 94.7 | 101.3 |
| `c3` | 1,587.2 | 2,678.9 | 3,228.9 | 98.6 | 106.0 |
| `c3-cost` | 1,681.6 | 2,602.1 | 3,176.7 | 102.0 | 98.7 |
| 0147 `16-ser` | 1,687.0 | 2,679.8 | 3,238.2 | 100.1 | 108.3 |
| 0147 `16-c3` | 1,672.4 | 2,668.9 | 3,225.0 | 101.5 | 106.1 |

| Comparison | 4K | 16K | 32K | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| `ser-cost` / `ser` | +5.0% | -0.8% | -1.0% | -5.9% | +7.8% |
| `c3-cost` / `c3` | +5.9% | -2.9% | -1.6% | +3.4% | -6.9% |
| `c3` / `ser` | -0.5% | -0.5% | +0.1% | -2.0% | +12.8% |
| `c3-cost` / `ser-cost` | +0.4% | -2.6% | -0.6% | +7.7% | -2.6% |
| `ser` / 0147 `16-ser` | -5.4% | +0.4% | -0.4% | +0.5% | -13.2% |
| `c3` / 0147 `16-c3` | -5.1% | +0.4% | +0.1% | -2.9% | -0.1% |

Single starts (a start's own agent decode swung -13.2% against the same config's 0147 start): the decode rows are not findings; the signs flip between the two pairs. Prompts are alike at 16K and 32K in all four (within 3%). The 4K prompt reads 5-6% faster in the two `-cost` starts and in 0147's, 5% slower in the two non-cost starts of this night; one start each, not a finding. The 4070-alone quick bench was not run.

## GPU power and utilisation in the pi runs

`system_probe.py` (four samples a second, about 624 s each; `out/handoff-0148/sys-pi.md`); phase rows from the probe samples falling in each phase of the phase telemetry (seconds in brackets). The second R9700 holds no model and idles at 13 W. Utilisation is each card's average % while in the phase.

| Config, phase | R9700 W / util % | 4070 W / util % | Seconds |
|---|---:|---:|---:|
| `ser` thinking | 243.3 / 98.1 | 71.2 / 22.5 | 153 |
| `ser` tool call | 245.6 / 97.7 | 73.1 / 22.6 | 340 |
| `ser-cost` thinking | 240.4 / 96.4 | 73.1 / 22.1 | 72 |
| `ser-cost` tool call | 246.7 / 97.3 | 71.9 / 22.6 | 423 |
| `c3` thinking | 286.6 / 98.0 | 105.5 / 34.6 | 200 |
| `c3` tool call | 285.3 / 97.3 | 100.1 / 32.7 | 287 |
| `c3-cost` thinking | 284.1 / 96.6 | 103.5 / 34.0 | 298 |
| `c3-cost` tool call | 284.0 / 97.7 | 99.8 / 32.7 | 178 |

Whole run (including idle and prompt time): R9700 average 225.9 / 227.2 / 262.6 / 254.8 W and 4070 71.3 / 70.5 / 98.3 / 97.1 W for `ser` / `ser-cost` / `c3` / `c3-cost`; R9700 junction peak 93 / 94 / 96 / 95 C; all GPUs 311 / 311 / 374 / 368 W. The cost rule changes nothing visible in power while writing (differences of 1-4 W); c3 draws about 40 W more on the R9700 and 30 W more on the 4070 than serial, as in 0146 and 0147.

Side note, energy per token (all generated tokens of each session, GPUs / GPUs + CPU package): `ser` 3.26 / 4.29, `ser-cost` 2.99 / 3.92, `c3` 3.90 / 4.96, `c3-cost` 4.33 / 5.49. Tokens generated: 59,743 / 65,539 / 60,233 / 53,120.

## Safety and conditions

- **8 GPU starts** (4 quick of 1.1 min, 4 pi of 10.4 min), about 46 minutes of the 60-minute budget. Sequential, each in its own transient user service (`strata-0148-<mode>-<name>`, `SendSIGKILL=no`, started in turn by a driver service) through `bench_set.py --no-thp --sysprobe`, `HSA_ENABLE_SDMA=0` in every effective config and process environment, and the PSI watchdog (`full avg10` ≥ 40% for 10 s, cooperative SIGINT; `.ai/runs/0148-runner.py`). No watchdog trip. All eight after-run checks **normal**, kernel logs empty, no non-finite events, no window or chain failures, no engine left running.
- **Driver pauses** (count / longest ms): quick `ser` 2 / 2,826, `ser-cost` 2 / 793, `c3` 0, `c3-cost` 0; pi `ser` 1 / 1,381, `ser-cost` 10 / 8,084, `c3` 16 / 2,320, **`c3-cost` 7 / 14,220**. `c3-cost`'s 14.2 s pause is the cause of its 6.0 stalled seconds in thinking; the pauses lower rates of the sessions that have them (`c3-cost`, `ser-cost`, `c3`), so the comparisons above carry that limit.
- **Memory:** lowest MemAvailable 3,884-4,769 MiB (quick `ser-cost` the lowest); swap peak 600 / 593 / 633 / 624 MiB; no pressure stop.
- The four `pi-agent` folders under `out/handoff-0148/` are deleted; results stay.
- Not done: no repeat or second session (no spread), no tokens per window or per-phase accept ratios (not in the telemetry), no 4070-alone run (0133's numbers are quoted), no normalized session time.

Outputs: `out/handoff-0148/` (`configs/`, `quick-*/`, `pi-*/` with `summary.md`, `system-*.jsonl`, `results/*/phases.jsonl`, engine logs in `run-state/`, `env-*.txt` with the host process environments; `phases.md`, `sys-pi.md`, `sys-quick.md`). Scripts: `.ai/runs/0148-runner.py`, `.ai/runs/0148-summary.py`. Assets as in 0146.
