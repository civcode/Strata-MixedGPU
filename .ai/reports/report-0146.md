# Report 0146 — 1+1 at 16 GB: quick bench and 10-minute pi, serial against c3

**Done: three quick starts and three 10-minute pi sessions, all after-run checks normal.** One session per config gives no spread (report 0123: 0.8% thinking, 2.6% tool calls between 15-minute sessions of one config), so read the pi numbers as a first look.

- **c3 with the R9700 drafter (`c3r`) equals serial** in both pi phases (thinking 0.0%, tool calls +0.5%, effective +0.4%) and in the quick bench.
- **c3 with the 4070 drafter (`c3n`) is slower than serial in agent work:** thinking -9.9%, tool calls -1.2%, effective 35/65 -3.7%; quick-bench chat decode -10.8%. It reads 4K/16K prompts faster (+6.7% / +3.7%).
- **`c3n` draws much more power:** the 4070 averaged 140 W against 69 W (serial); GPU energy per token +22% over serial. `c3r` also costs +20% energy per token for no speed gain.

Engines: report 0145's build of `feat/pipelined-1plus1` (`out/handoff-0145/final/{hip,cuda}/strata`, `8a1ee942a`), the server from this checkout, serving from `release/mixed-split-preview` at `a5d94ef5f`. No engine change. Normalized session time is not computed: `agent_table.py normalized` needs identical request sequences and synthetic-session `requests.jsonl`; live pi trajectories have neither (report 0133).

## Per config, from the start logs

Base: 15 front layers, host reserve 16550 MiB, front reserve 300 MiB, vision on the CPU, shared arena, MTP 4 (`engine.json`: `mtp_max 4`, drafting `mtp`), `auto:16384`, resident K/V 4,096 (the server's cut at this reserve). Configs differ only in `--pipeline-windows` and `STRATA_MTP_STAGE0` (`out/handoff-0146/configs/`).

| Config | Drafter's card | Pipeline mode | Expert slots R9700 / 4070 | Peak VRAM R9700 / 4070 MiB (pi run) |
|---|---|---|---:|---:|
| `ser` | R9700 | serial windows (`--pipeline-windows 0`) | 5,947 / 7,680 | 16,125 / 14,365 |
| `c3r` | R9700 | `--pipeline-windows 2`, "front process 0-14, local stage 15-47" | 5,856 / 7,680 | 16,054 / 14,549 |
| `c3n` | RTX 4070 Ti SUPER ("the MTP drafter is here (1016 MiB)") | `--pipeline-windows 2`, same | 6,427 / 7,658 | 16,043 / 15,581 |

`c3r` has 91 fewer host slots than `ser` (the second verifier's 160 MiB on the front and the auto-sizing; slot counts are the engines' own).

## pi, 10 minutes each (one session per config)

Report 0128's arguments (`--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session`, thinking on). All three ran the full 10 minutes (time limit reached, pi not ended early). Rates from `phase_probe.py report` (`out/handoff-0146/phases.md`); zero stalled seconds in every phase. Segment medians, p25-p75; "effective" is `0.35 × thinking + 0.65 × tool` with the stall-inclusive phase rates (time mix).

| Config | Thinking tok/s | Tool-call tok/s | Effective 35/65 | Requests | Drafts accepted / offered | Median prompt tok/s | Largest prompt |
|---|---|---|---:|---:|---:|---:|---:|
| `ser` | 83.7 (79.6-89.8) | 121.9 (115.1-126.4) | 108.9 | 50 | 0.763 | 1,069 | 93,793 |
| `c3r` | 87.0 (84.0-94.7) | 123.0 (116.9-130.5) | 109.3 | 57 | 0.703 | 1,525 | 86,375 |
| `c3n` | 78.4 (71.9-83.1) | 117.8 (112.9-123.4) | 104.9 | 33 | 0.689 | 1,383 | 87,628 |

Stall-inclusive phase means (thinking / tool): `ser` 87.0 / 120.7, `c3r` 87.0 / 121.3, `c3n` 78.4 / 119.2.

| vs `ser` | Thinking (segment median / mean) | Tool calls (segment median / mean) | Effective 35/65 |
|---|---:|---:|---:|
| `c3r` | +3.9% / 0.0% | +0.9% / +0.5% | +0.4% |
| `c3n` | -6.3% / -9.9% | -3.4% / -1.2% | -3.7% |

`c3r` is inside the 0123 spread. `c3n`'s thinking deficit (-6 to -10%) is above that spread, its tool-call deficit (-1 to -3%) is within it; one session each, so this is not a benchmark finding. The sessions followed different live trajectories (33 to 57 requests).

## Quick bench (`--runs 1 --long --think`, one start each)

Tok/s; one run per start, so no ranges (the 0145 quick bench, three starts each, had ranges for comparison).

| Config | 4K prompt | 16K prompt | 32K prompt | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| `ser` | 1,662.2 | 2,660.7 | 3,163.3 | 98.5 | 100.1 |
| `c3r` | 1,666.3 | 2,623.1 | 3,173.0 | 97.1 | 100.0 |
| `c3n` | 1,772.9 | 2,758.0 | 3,208.5 | 87.9 | 99.7 |
| `c3r` vs `ser` | +0.2% | -1.4% | +0.3% | -1.4% | -0.1% |
| `c3n` vs `ser` | +6.7% | +3.7% | +1.4% | -10.8% | -0.4% |

Agent decode is equal across the three here (report 0145's -9.9% for `c3n` did not appear in this single start; its range was 88.8-94.0 against serial's 91.3-111.9, whose spread also covered this value).

## GPU power in the pi runs

From `system_probe.py` (four samples a second, about 624 s per run; `out/handoff-0146/sys-pi.md`, `pi-*/system-*.jsonl`). AMD from the driver's power reading, NVIDIA from `nvidia-smi`. Caps: R9700 300 W, 4070 285 W. The second R9700 (`card3`) holds no model and idles at 13 W.

| | `ser` | `c3r` | `c3n` |
|---|---:|---:|---:|
| R9700 (host) average W / peak W | 228.8 / 376 | 263.4 / 382 | 198.8 / 443 |
| RTX 4070 Ti SUPER average W / peak W | 69.0 / 215 | 87.2 / 226 | 139.6 / 246 |
| Idle R9700 average W | 13.0 | 13.1 | 13.1 |
| All GPUs average W | 311.5 | 365.0 | 352.9 |
| GPU energy kJ | 194.3 | 227.7 | 220.2 |
| R9700 utilisation average % | 90.3 | 90.7 | 83.9 |
| 4070 utilisation average % | 19.5 | 29.1 | 50.0 |
| R9700 junction C average / peak | 83.8 / 92 | 88.9 / 99 | 82.2 / 95 |
| R9700 clock MHz average while busy | 3,193 | 3,129 | 3,110 |
| 4070 clock MHz average while busy | 2,764 | 2,768 | 2,798 |
| R9700 fan % average | 46.8 | 54.8 | 44.0 |
| Generated tokens (all requests, incl. drafts rejected not counted) | 59,567 | 58,350 | 55,394 |
| **J per token, GPUs** | **3.26** | **3.90** (+19.7%) | **3.98** (+21.9%) |
| J per token, GPUs + CPU package | 4.29 | 4.99 (+16.2%) | 5.15 (+19.9%) |
| CPU package W average | 98.1 | 101.2 | 103.6 |

Power by phase, averaged over the probe samples that fall in each phase of the phase telemetry (W; the seconds are the sampled time in that phase; "prompt" = a request reading its prompt, "idle" = no request, e.g. pi running tools):

| Config, phase | Seconds | R9700 | 4070 | Idle R9700 | All GPUs |
|---|---:|---:|---:|---:|---:|
| `ser` thinking | 182 | 245.9 | 68.8 | 13.0 | 327.7 |
| `ser` tool call | 330 | 248.2 | 70.4 | 13.0 | 331.6 |
| `ser` prompt | 37 | 186.8 | 83.9 | 12.9 | 283.6 |
| `ser` idle | 39 | 25.1 | 43.4 | 12.9 | 81.3 |
| `c3r` thinking | 221 | 288.8 | 92.4 | 13.1 | 394.3 |
| `c3r` tool call | 288 | 284.4 | 88.5 | 13.1 | 385.9 |
| `c3r` prompt | 39 | 194.4 | 91.6 | 13.1 | 299.0 |
| `c3r` idle | 38 | 26.3 | 42.5 | 12.9 | 81.7 |
| `c3n` thinking | 235 | 202.4 | 145.3 | 13.1 | 360.8 |
| `c3n` tool call | 268 | 223.3 | 150.9 | 13.1 | 387.4 |
| `c3n` prompt | 34 | 188.2 | 120.5 | 13.0 | 321.7 |
| `c3n` idle | 40 | 24.0 | 48.2 | 13.2 | 85.3 |

(The few seconds of "answer" phase are not listed.) Reading:
- **Serial** loads the R9700 alone (about 247 W while writing); the 4070 runs the front layers at 69 W and 19.5% utilisation.
- **`c3r`** overlaps the two cards' work: both draw more (R9700 +40 W, 4070 +20 W while writing), with no gain in tokens per second, so energy per token rises about 20%.
- **`c3n`** moves the drafter and the chain to the 4070 (145-151 W while writing, 50% utilisation): the R9700 drops to 202-223 W and 83.9% utilisation (it waits more), the 4070 doubles. Total power is about the `c3r` level with lower token rates.
- The R9700 ran hotter in `c3r` (junction peak 99 C, fan 55%); no throttling symptom was logged (4070: clock held down in 0.2% of samples in all three).
- Power is not the target: waiting work also draws power (PROJECT.md). J per token uses all generated tokens of each session, whose work differed.

## Safety and conditions

- **9 GPU starts** (3 quick of about 1.1 min, 3 pi of 10.4 min each), about 36 minutes of the 60-minute budget; sequential; each in its own transient user service (`strata-0146-*`, `SendSIGKILL=no`) through `bench_set.py --no-thp --sysprobe`, with `HSA_ENABLE_SDMA=0` in the effective configs and environment, and the PSI watchdog (`full avg10` ≥ 40% for 10 s, cooperative SIGINT; `.ai/runs/0146-runner.py`; the server's last-resort kill replaced by terminate). No watchdog trip; all nine after-run checks **normal**; kernel logs empty (0 bytes); no non-finite events, window or chain failures; no engine left running.
- **Driver pauses** (count / longest ms): quick `ser` 0, `c3r` 0, `c3n` 1 / 242; pi `ser` 8 / 799, `c3r` 0, `c3n` 3 / 346. `ser`'s pi session had the most; its rates show no stall (0 stalled seconds).
- **Memory:** lowest MemAvailable 4,373 MiB (quick `c3n`) to 4,955 MiB (pi `ser`); swap peak 244 MiB in all pi runs; no pressure stop.
- The `pi-agent` folders under `out/handoff-0146/` are deleted; results stay.
- Not done: no second session per config, no spread, no normalized session time (see above).

Outputs: `out/handoff-0146/` (`configs/`, `quick-*/`, `pi-*/` with `summary.md`, `system-*.jsonl`, `results/*/phases.jsonl`, engine logs in `run-state/`; `phases.md`, `sys-pi.md`, `sys-quick.md`). Scripts: `.ai/runs/0146-runner.py`, `.ai/runs/0146-summary.py`. Assets as in 0145: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite`.
