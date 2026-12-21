# Report 0147 — 1+1 with 16 front layers at 32 and 16 GB, serial and c3

**Done: five quick starts and five 10-minute pi sessions; all ten after-run checks normal.** One start and one session per config, so no spread (report 0123: 0.8% thinking, 2.6% tool calls between 15-minute sessions of one config). **One session is not usable as a reference:** the `32-fl15-ser` pi agent spent its 10 minutes probing the machine (nvidia-smi / amd-smi, `find /`, reading `architecture.md`; 16 tool calls) and wrote 14.8 s of thinking and 13.0 s of tool calls (11 requests); its pi rates, power and J/token are not comparable. Its 32 GB reference is the quick bench only. Not repeated (the handoff asks for one session each).

- **Pipeline (c3 against serial, drafter on the R9700):** at 32 GB effective 35/65 **+1.8%**; at 16 GB **+2.7%**. Both are inside what one session cannot separate; c3 costs **+19.6% (32 GB) and +14.3% (16 GB) GPU energy per token**.
- **16th front layer:** at 16 GB, against report 0146's 15 layers, effective 35/65 is -1.3% (serial) and +1.0% (c3): nothing measurable. At 32 GB the pi reference is unusable; the quick bench shows 32K prompt +2.8% and chat decode +9.4% (single starts).
- **32 GB against 16 GB at 16 layers:** prompts are faster at 32 GB (4K -31%, 16K -10%, 32K -12% for 16 GB serial; the quick bench) and pi effective is 9.4% (serial) / 8.6% (c3) lower at 16 GB. 32 GB serial 118.7, c3 120.8 against 16 GB 107.5 / 110.4.

Engines: report 0145's build of `feat/pipelined-1plus1` (`out/handoff-0145/final/{hip,cuda}/strata`, `8a1ee942a`), server from this checkout (`release/mixed-split-preview`, `6c7df07af`); no engine change. Normalized session time is not computed (live pi trajectories; report 0133).

## Per config, from the start logs

Common: front reserve 300 MiB, vision on the CPU, shared arena, MTP 4 (`engine.json`: drafting `mtp`, `mtp_max 4`), `auto:16384`, context 262,144, INT8 K/V. The drafter is on the R9700 in all five (no "the MTP drafter is here" line; `STRATA_MTP_STAGE0=0` in the c3 configs). Configs: `out/handoff-0147/configs/`.

| Config | Front layers | Host reserve MiB | Pipeline mode | Resident K/V | Expert slots R9700 / 4070 | Peak VRAM R9700 / 4070 MiB (pi run) |
|---|---:|---:|---|---:|---:|---:|
| `32-fl15-ser` | 15 | 300 | serial | 32,768 | 14,948 / 7,680 | 32,380 / 14,451 |
| `32-ser` | 16 | 300 | serial | 32,768 | 14,905 / 8,192 | 32,379 / 15,323 |
| `32-c3` | 16 | 300 | `--pipeline-windows 2` ("front process 0-15, local stage 16-47") | 32,768 | 14,815 / 8,192 | 32,303 / 15,505 |
| `16-ser` | 16 | 16,550 | serial | 4,096 | 5,941 / 8,192 | 16,129 / 15,207 |
| `16-c3` | 16 | 16,550 | `--pipeline-windows 2` | 4,096 | 5,853 / 8,192 | 16,057 / 15,389 |

The 16th layer takes all 8,192 front slots (report 0134) and moves 43 host slots at 32 GB (14,948 to 14,905); c3 holds back 160 MiB of the 4070 for the second verifier (90 fewer host slots, 8,192 front slots kept). At 16 GB the host holds 5,941 / 5,853 slots against report 0146's 5,947 / 5,856. Start logs of the pi and quick starts agree.

## pi, 10 minutes each (one session per config)

Report 0128's pi arguments, thinking on. All five ran the full 10 minutes (time limit reached). Rates from `phase_probe.py report` (`out/handoff-0147/phases.md`); medians with p25-p75 of the phase's segments; effective = `0.35 × thinking + 0.65 × tool` from the stall-inclusive means (time mix). Report 0146's `ser` / `c3r` are the 16 GB, 15-layer references.

| Config | Thinking tok/s median (p25-p75) | Tool-call tok/s median (p25-p75) | Stall-incl. means (think / tool) | Effective 35/65 | Stalled s | Requests | Drafts accepted / offered |
|---|---|---|---|---:|---:|---:|---:|
| `32-fl15-ser`* | 108.8 (n=8) | 132.6 (n=10) | 106.1 / 127.3 | 119.9* | 0 | 11 | 0.698 |
| `32-ser` | 88.2 (84.4-98.5) | 132.0 (126.6-137.6) | 95.6 / 131.1 | 118.7 | 2.0 / 0.8 | 41 | 0.756 |
| `32-c3` | 97.5 (92.2-105.4) | 132.0 (124.2-141.3) | 97.6 / 133.3 | 120.8 | 0.5 / 1.0 | 69 | 0.695 |
| `16-ser` | 88.8 (85.7-94.9) | 115.6 (110.9-125.6) | 88.1 / 118.0 | 107.5 | 0 | 40 | 0.731 |
| `16-c3` | 83.9 (79.2-92.4) | 124.0 (119.6-131.2) | 84.2 / 124.5 | 110.4 | 0 | 77 | 0.698 |
| 0146 `ser` | 83.7 (79.6-89.8) | 121.9 (115.1-126.4) | 87.0 / 120.7 | 108.9 | 0 | 50 | 0.763 |
| 0146 `c3r` | 87.0 (84.0-94.7) | 123.0 (116.9-130.5) | 87.0 / 121.3 | 109.3 | 0 | 57 | 0.703 |

\* Unusable as a rate reference: 14.8 s of thinking and 13.0 s of tool calls from a session of probing commands (largest prompt 37K tokens).

Prompt tok/s by new tokens read (engine prompt time, median [range], n; `phases.md`):

| New tokens | `32-fl15-ser` | `32-ser` | `32-c3` | `16-ser` | `16-c3` |
|---|---|---|---|---|---|
| <1K | 1,162 (n=2) | 185 [126-989] (31) | 179 [99-1,562] (59) | 175 [137-1,135] (29) | 156 [101-1,250] (72) |
| 1-4K | 1,770 [1,686-2,273] (6) | 1,750 [1,595-1,957] (6) | 1,736 [1,524-1,965] (6) | 1,263 [1,034-1,382] (5) | 1,451 [1,338-1,565] (2) |
| 4-16K | 2,425 [2,128-2,738] (3) | 2,552 [2,052-2,640] (4) | 2,432 [2,064-2,697] (4) | 1,975 [1,418-2,323] (6) | 1,957 [1,501-2,390] (3) |
| 16K+ | none | none | none | none | none |

Median prompt rate over all requests: 1,831 / 1,815 / 1,640 / 1,382 / 1,419 tok/s (largest prompts 37K / 99K / 100K / 90K / 86K).

## Comparisons (pi, one session each)

Percent change of stall-inclusive mean (segment median in brackets); effective 35/65.

| Comparison | Thinking | Tool calls | Effective |
|---|---:|---:|---:|
| 32 GB: `32-c3` / `32-ser` (pipeline) | +2.1% [+10.5%] | +1.7% [0.0%] | +1.8% |
| 32 GB: `32-ser` / `32-fl15-ser` (16th layer)* | -9.9% [-18.9%] | +3.0% [-0.5%] | -1.0%* |
| 16 GB: `16-c3` / `16-ser` (pipeline) | -4.4% [-5.5%] | +5.5% [+7.3%] | +2.7% |
| 16 GB: `16-ser` / 0146 `ser` (16th layer) | +1.3% [+6.1%] | -2.2% [-5.2%] | -1.3% |
| 16 GB: `16-c3` / 0146 `c3r` (16th layer) | -3.2% [-3.6%] | +2.6% [+0.8%] | +1.0% |
| 16 vs 32 GB, serial: `16-ser` / `32-ser` | -7.8% [+0.7%] | -10.0% [-12.4%] | -9.4% |
| 16 vs 32 GB, c3: `16-c3` / `32-c3` | -13.7% [-13.9%] | -6.6% [-6.1%] | -8.6% |

\* the 32-layer reference session is not a valid sample; ignore the 16th-layer comparison at 32 GB in pi. The only differences that are larger than report 0123's session spread (about 1-3%) and agree between the two modes are 32 GB against 16 GB (tool calls -6 to -10%, effective -8.6 to -9.4%); the c3-against-serial differences (+1.8%, +2.7%) and the 16th-layer ones (-1.3%, +1.0%) are not. Thinking rates swing more than tool-call rates (segment medians and means disagree by up to 10 points), because each session's thinking share is small (180-260 s).

## Quick bench (`--runs 1 --long --think`, one start each)

Tok/s; no ranges. 0146 rows are the same quick bench at 16 GB with 15 layers.

| Config | 4K prompt | 16K prompt | 32K prompt | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| `32-fl15-ser` | 2,387.6 | 2,982.3 | 3,581.9 | 95.9 | 102.1 |
| `32-ser` | 2,453.6 | 2,983.3 | 3,681.9 | 104.9 | 100.0 |
| `32-c3` | 2,470.5 | 2,977.7 | 3,671.3 | 116.1 | 117.9 |
| `16-ser` | 1,687.0 | 2,679.8 | 3,238.2 | 100.1 | 108.3 |
| `16-c3` | 1,672.4 | 2,668.9 | 3,225.0 | 101.5 | 106.1 |
| 0146 `ser` | 1,662.2 | 2,660.7 | 3,163.3 | 98.5 | 100.1 |
| 0146 `c3r` | 1,666.3 | 2,623.1 | 3,173.0 | 97.1 | 100.0 |

| Comparison | 4K | 16K | 32K | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| `32-ser` / `32-fl15-ser` (16th layer) | +2.8% | 0.0% | +2.8% | +9.4% | -2.1% |
| `32-c3` / `32-ser` (pipeline) | +0.7% | -0.2% | -0.3% | +10.7% | +17.9% |
| `16-ser` / 0146 `ser` | +1.5% | +0.7% | +2.4% | +1.6% | +8.2% |
| `16-c3` / 0146 `c3r` | +0.4% | +1.7% | +1.6% | +4.5% | +6.1% |
| `16-c3` / `16-ser` (pipeline) | -0.9% | -0.4% | -0.4% | +1.4% | -2.0% |
| `16-ser` / `32-ser` | -31.2% | -10.2% | -12.1% | -4.6% | +8.3% |
| `16-c3` / `32-c3` | -32.3% | -10.4% | -12.2% | -12.6% | -10.0% |

Single starts: the quick bench's decode spread alone is about 10% (report 0145: serial agent decode 91.3-111.9 over three starts), so the decode rows are not findings; the prompt rows are the stable ones. `32-c3`'s +10.7% / +17.9% decode did not reappear in its pi session (+1.8% effective). The 32 GB prompts are faster than 16 GB mostly at 4K (2,454 against 1,687): the K/V is resident and the host holds 14,905 experts instead of 5,941.

## Energy and power in the pi runs

`system_probe.py` (four samples a second, about 624 s each; `out/handoff-0147/sys-pi.md`). The second R9700 (`card3`) holds no model and idles at 13 W. `32-fl15-ser` is mostly idle (16 W 4070, 32 W R9700) and its J/token is meaningless.

| | `32-fl15-ser`* | `32-ser` | `32-c3` | `16-ser` | `16-c3` |
|---|---:|---:|---:|---:|---:|
| R9700 average / peak W | 31.6 / 397 | 240.2 / 367 | 242.2 / 376 | 221.1 / 357 | 263.6 / 380 |
| RTX 4070 average / peak W | 16.5 / 216 | 75.3 / 188 | 96.5 / 227 | 71.2 / 225 | 99.9 / 231 |
| Idle R9700 average W | 12.9 | 13.0 | 13.1 | 13.1 | 13.1 |
| All GPUs average W | 61.0 | 328.6 | 351.8 | 305.5 | 376.6 |
| GPU energy kJ | 38.2 | 205.2 | 220.2 | 191.8 | 236.4 |
| R9700 / 4070 utilisation % average | 10.1 / 2.4 | 90.2 / 21.3 | 81.3 / 28.0 | 88.2 / 21.6 | 90.8 / 31.8 |
| R9700 junction C peak | 88 | 93 | 97 | 100 | 97 |
| Generated tokens | 3,908 | 65,230 | 58,495 | 54,445 | 58,709 |
| **J per token, GPUs** | 9.78* | **3.15** | **3.76** (+19.6%) | **3.52** | **4.03** (+14.3%) |
| J per token, GPUs + CPU package | 15.26* | 3.75 | 4.48 (+19.4%) | 4.62 | 5.11 (+10.7%) |
| CPU package W average | 34.3 | 63.1 | 66.6 | 95.0 | 101.6 |

(Percent against the same-VRAM serial config.) Reference: report 0146 at 16 GB / 15 layers: `ser` 3.26 / 4.29, `c3r` 3.90 / 4.99 J per token (GPUs / + CPU). `16-ser` is +8% and `16-c3` +3% GPU J/token over those; 16 GB serial against 32 GB serial +12% (3.52 against 3.15; same trajectory-dependent caveats, and the CPU package draws 95 W against 63 W at 16 GB because the host reads more experts).

Average power by phase (W; the probe samples that fall in each phase of the phase telemetry; seconds in brackets):

| Config, phase | R9700 | 4070 | Idle R9700 | All GPUs |
|---|---:|---:|---:|---:|
| `32-ser` thinking (219 s) | 256.9 | 76.1 | 12.9 | 345.9 |
| `32-ser` tool call (328 s) | 258.6 | 76.7 | 13.1 | 348.4 |
| `32-ser` prompt (28 s) | 182.6 | 93.7 | 13.0 | 289.3 |
| `32-c3` thinking (196 s) | 294.3 | 110.9 | 13.0 | 418.2 |
| `32-c3` tool call (280 s) | 289.5 | 104.3 | 13.1 | 406.9 |
| `32-c3` prompt (38 s) | 188.3 | 97.3 | 13.2 | 298.8 |
| `16-ser` thinking (259 s) | 246.2 | 72.0 | 13.1 | 331.3 |
| `16-ser` tool call (218 s) | 241.2 | 73.3 | 13.1 | 327.6 |
| `16-ser` prompt (41 s) | 184.2 | 89.4 | 13.0 | 286.6 |
| `16-c3` thinking (228 s) | 287.3 | 106.0 | 13.1 | 406.4 |
| `16-c3` tool call (264 s) | 285.1 | 102.4 | 13.2 | 400.7 |
| `16-c3` prompt (35 s) | 196.0 | 101.3 | 13.0 | 310.3 |
| idle (no request), all configs | 24-31 | 42-45 | 13 | 81-87 |

c3 raises both cards' power by about 30-40 W (R9700) and 30 W (4070) while writing at either memory size; the R9700 at 32 GB draws 257 W serial against 294 W in c3. The 4070's clocks were held down by NVIDIA reasons in 0.2-1.3% of samples (0.3% / 1.3% at 32 GB serial / c3), no sustained throttling; R9700 junction peaks 93-100 C (`16-ser` 100 C, the hottest).

## Safety and conditions

- **10 GPU starts** (5 quick of 1.0-1.1 min, 5 pi of 10.4 min), about 58 minutes of the 80-minute budget. Sequential, each in its own transient user service (`strata-0147-<mode>-<name>`, `SendSIGKILL=no`, started in turn by a driver service) through `bench_set.py --no-thp --sysprobe`, `HSA_ENABLE_SDMA=0` in every effective config and environment, and the PSI watchdog (`full avg10` ≥ 40% for 10 s, cooperative SIGINT; `.ai/runs/0147-runner.py`). No watchdog trip. All ten after-run checks **normal**, kernel logs empty, no non-finite events, no window or chain failures, no engine left running.
- **Driver pauses** (count / longest ms): quick: `16-ser` 1 / 344, the others 0; pi: `32-fl15-ser` 1 / 553, **`32-ser` 18 / 8,203**, `32-c3` 8 / 3,444, `16-ser` 7 / 1,798, `16-c3` 1 / 1,156. `32-ser`'s longest pause (8.2 s, during a request) is the "stalled seconds" of that session (2.0 s of thinking, 0.8 s of tool calls were sampled as stalls); pauses push its rates down and make its comparison against `32-c3` less certain. The 32 GB configs hold the whole K/V and 14-15K experts in the R9700 and moved the most memory.
- **Memory:** lowest MemAvailable 2,904 MiB (pi `32-c3`), the others 4,100-5,300 MiB; swap peak 1,499 / 320 / 1,639 / 627 / 626 MiB (pi, in config order); no pressure stop.
- The five `pi-agent` folders under `out/handoff-0147/` are deleted; results stay.
- Not done: no second session or start (no spread), no repeat of the `32-fl15-ser` pi session, no normalized session time.

Outputs: `out/handoff-0147/` (`configs/`, `quick-*/`, `pi-*/` with `summary.md`, `system-*.jsonl`, `results/*/phases.jsonl`, engine logs in `run-state/`; `phases.md`, `sys-pi.md`, `sys-quick.md`). Scripts: `.ai/runs/0147-runner.py`, `.ai/runs/0147-summary.py`. Assets as in 0146: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite`.
