# Report 0149 — the guess gate at 16 GB: tokens and five replays

**Tier 1 — Done.** The engines are built from `feat/pipelined-1plus1` at `13ec5348b`, with no code change. Both token
probes are within tolerance. Five replays ran on the same 36-request slice, and all after-run checks were normal.
There is one replay per config, so these numbers have no spread. Report 0094 found repeat replays within about ±2%
in decode rate.

- **Tokens:** gate on against gate off: 7 probes exact, 2 within the near-tie tolerance (0.175 and 0.188 nat), 0 over.
- **Decode, engine tok/s:** `c3r` 108.1, `c3n` 105.2, `g2` 107.4, `g4` 109.3, `g6` 107.7.
  - The gate configs are 2.1-3.9% above `c3n`; `g4` is highest.
  - Against `c3r` they are -0.6% to +1.1%: the gate recovers `c3n`'s deficit (-2.7%), with no gain beyond `c3r`.
  - Only `g4` against `c3n` (+3.9%, overall phases +4.6%) is above the ±2% repeat scale. It is borderline on one run.
- **Prompts:** all four configs with the 4070 drafter read 4.0-5.3% faster than `c3r`. The gate does not change this
  (`g2`-`g6` against `c3n`: -0.4% to +0.9%).
- **The gate rarely stops at theta 0.2.** It stopped at A's drafts in 249 of 4,287 decisions (5.8%). At 0.4 it
  stopped in 535 of 4,391; at 0.6 in 1,295 of 4,833. `g2` also has `STRATA_MIXED_FRONT_PRIO=1`, so these runs cannot
  separate its +2.1% over `c3n` between the gate and the window priority.
- **Power while decoding:** the 4070 averages 140 W in `c3n` and `g2`, 134 W in `g4` and 125 W in `g6`; its
  utilisation falls from 54% to 45%. The R9700 stays at 216-220 W and about 90% in all four 4070-drafter configs
  (`c3r`: 286 W, 98%).

## Build and tests

- Engines: `out/handoff-0149/{hip,cuda}/strata`, from fresh build directories `out/handoff-0149/build-{hip,cuda}`.
  - Release, Ninja, `STRATA_MIXED_SPLIT=ON`.
  - HIP: ROCm `core-10.1`, gfx1201, `STRATA_PREFILL_MMQ=ON`, `STRATA_MMQ=OFF`.
  - CUDA: 13.0, sm_89.
- Both builds pass with warnings only (`out/handoff-0149/build-*.log`).
- Mixed CPU CTest (`mixed_split_tests`, `mixed_split_cache_drop_test`): 2/2 in the HIP build (run with
  `HSA_ENABLE_SDMA=0`) and 2/2 in the CUDA build.
- `check_off_is_vanilla.py`: 13 of 13.
- The server and tools are from `release/mixed-split-preview` (`71e95db8d`), the commit with `--tool replay`.

## Tokens (task 2)

The probes use report 0145's `pipe-fd-fixed-trace` config:
- c3 with the 4070 drafter;
- `--expert-cache 5700` with `STRATA_MIXED_PIN_HOST_SLOTS=1`, and `--front-arg --expert-cache 7680`;
- `--adapt-swaps 0` and `STRATA_ROUTE_TAIL_SKIP=0`;
- traced, both alike.

`tok-gate-trace` adds `STRATA_MIXED_CHAIN_GATE=1` and `STRATA_MIXED_FRONT_PRIO=1`, with theta at its default of 0.2.
Each start runs the quick suite (`--runs 1 --long --think`), then replays 0145's serial-trace inputs (greedy, top-5
logprobs). Those inputs were copied to `out/handoff-0149/serial-trace/replay.json`. Both starts logged 7,680 front
and 5,700 host slots.

| Comparison | Exact | Within tolerance (≤ 1.0 nat, in top 5) | Over |
|---|---:|---:|---:|
| gate on vs gate off (this build) | 7 | 2: chat 1 at token 97 (0.175 nat), agent turn 2 at token 42 (0.188 nat) | 0 |
| gate off (this build) vs 0145 `pipe-fd-fixed-trace` (`8a1ee942a`) | 2 | 7 (largest 0.738 nat) | 0 |

Trace counts, gate off / gate on:
- guessed launches: 475 / 465;
- guesses accepted: 134 / 137;
- premature HIP launches: 0 / 0;
- every guess was submitted during the previous HIP verify.

The script is `.ai/runs/0149-tokens.py` (copied from `0144-tokens.py`); its output is in `out/handoff-0149/`.

## The slice (task 3)

The slice is **`--limit 36`**: requests 1-36 of `session-20261123`. Recorded totals for these requests:
- 1,601,960 prompt tokens, of which 1,304,793 were cached when recorded (297,167 new);
- 28,781 generated tokens;
- largest prompt 67,898 tokens.

Estimate: 297,167 / 2,000 + 28,781 / 105 = **7.0 min**.

What the replays actually did:
- Each replay took 7.7-7.8 min, plus about 20 s of startup (8.1-8.2 min per start).
- The server reused fewer tokens than the recording (812,672 cached, 789,288 read). The 2,900 tok/s prompt rate
  offset that.
- Prompt tokens matched the recording in all 36 requests of every replay. No request had an error.

Replay wall times: `c3r` 465.8 s, `c3n` 461.5 s, `g2` 460.9 s, `g4` 464.3 s, `g6` 465.8 s.

## Replays (task 4)

All configs are copies of 0146's `c3r` / `c3n` with this build's engines:
- 16 GB: host reserve 16,550 MiB, front reserve 300 MiB;
- 15 front layers (logged as "front process 0-14");
- `--pipeline-windows 2`, MTP 4 (`engine.json`: drafting `mtp`, `mtp_max 4`), resident K/V 4,096;
- `STRATA_DECODE_TIMING=1` in every `env`.

The replay is greedy with the recorded pauses. Configs are in `out/handoff-0149/configs/`.

| Config | Drafter's card (log) | Expert slots 4070 / R9700 | Front window stream | Theta (pipeline line) |
|---|---|---:|---|---:|
| `c3r` | R9700 (no "drafter is here" line) | 7,680 / 5,856 | default | 0.20 |
| `c3n` | RTX 4070 ("the MTP drafter is here (1016 MiB)") | 7,658 / 6,427 | default | 0.20 |
| `g2` | RTX 4070 | 7,658 / 6,427 | "window stream priority -2 (range 0..-5)" | 0.20 |
| `g4` | RTX 4070 | 7,658 / 6,427 | same | 0.40 |
| `g6` | RTX 4070 | 7,658 / 6,427 | same | 0.60 |

Phase rates come from `/metrics` (`phase_tps`). The slice has no answering phase, because every request ends in a
tool call. "Prompt" is the sum of prompt tokens read divided by the sum of prompt time.

| Config | Engine decode tok/s | Thinking tok/s (s) | Tool calls tok/s (s) | Overall tok/s | Prompt tok/s | Drafts accepted | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| `c3r` | 108.1 | 100.0 (81) | 116.5 (70) | 107.7 | 2,757 | 69.6% | 18,360 |
| `c3n` | 105.2 | 93.7 (73) | 111.7 (86) | 103.5 | 2,878 | 69.2% | 18,675 |
| `g2` | 107.4 | 100.5 (81) | 110.8 (77) | 105.5 | 2,868 | 69.0% | 18,898 |
| `g4` | 109.3 | 99.2 (67) | 114.7 (95) | 108.3 | 2,882 | 70.2% | 19,758 |
| `g6` | 107.7 | 97.4 (64) | 113.1 (101) | 107.0 | 2,903 | 69.9% | 19,811 |

The replay is greedy, but the outputs still diverged. Generated tokens range from 18,360 to 19,811, and the thinking
and tool-call seconds differ (64-81 s of thinking). The phase rates therefore come from different text. Engine decode
tok/s over all tokens is the steadier figure.

Pipeline lines and gate lines, summed over each run's requests (the warm-up requests are included):

| Config | Windows | Speculative | On the path | Rolled back | Below theta | Gate: drafted on for B | Gate: stopped at A's drafts |
|---|---:|---:|---:|---:|---:|---:|---:|
| `c3r` | 6,693 | 5,424 | 2,649 | 2,775 | 1,231 | - | - |
| `c3n` | 6,847 | 5,564 | 2,655 | 2,909 | 1,246 | - | - |
| `g2` | 6,952 | 5,671 | 2,625 | 3,046 | 1,237 | 4,038 | 249 |
| `g4` | 7,070 | 4,546 | 2,640 | 1,906 | 2,279 | 3,856 | 535 |
| `g6` | 7,148 | 3,379 | 2,278 | 1,101 | 2,858 | 3,538 | 1,295 |

- The gate decides more often than guesses are rolled back. For `g2`: 4,287 decisions against 3,046 rolled back.
  - It decides at every fresh chain, which includes the chain after a window that launched no guess.
  - The engine's line says "after a wrong guess", which understates where it applies. This is a reading of the code
    (`chain_gate` is set at each fresh chain launch in `generate.cpp`); no separate trace was made.
- The higher thetas behave as expected: guesses rolled back fall from 3,046 to 1,101, and the gate stops more often.
  - Speculative windows on the path also fall, from 2,625 to 2,278 at 0.6.
  - Total windows rise from 6,952 to 7,148, and tokens per window fall.

### Percent

| Comparison | Engine decode | Thinking | Tool calls | Overall (/metrics) | Prompt |
|---|---:|---:|---:|---:|---:|
| `c3n` / `c3r` | -2.7% | -6.3% | -4.2% | -3.9% | +4.4% |
| `g2` / `c3r` | -0.6% | +0.4% | -5.0% | -2.1% | +4.0% |
| `g4` / `c3r` | +1.1% | -0.8% | -1.6% | +0.5% | +4.5% |
| `g6` / `c3r` | -0.4% | -2.6% | -3.0% | -0.7% | +5.3% |
| `g2` / `c3n` | +2.1% | +7.2% | -0.8% | +2.0% | -0.4% |
| `g4` / `c3n` | +3.9% | +5.8% | +2.7% | +4.6% | +0.1% |
| `g6` / `c3n` | +2.4% | +3.9% | +1.2% | +3.4% | +0.9% |

`c3n` against `c3r` points the same way as reports 0145 and 0146: slower decode and faster prompts. One run each, so
only differences above about 2% are worth noting. Even then, these are not findings without repeats.

## Power, utilisation and memory (task 5; `out/handoff-0149/sys.md`)

"While decoding" means the system probe's samples that fall inside a `/metrics` generating interval. The time base is
aligned from `phase_samples.jsonl`. There were 130-147 s of samples per run.

| Config | R9700 W / util % | RTX 4070 W / util % | Idle R9700 W | Run average: R9700 / 4070 W | Peak VRAM R9700 / 4070 MiB |
|---|---:|---:|---:|---:|---:|
| `c3r` | 285.6 / 98.0 | 84.2 / 28.4 | 13.0 | 227.3 / 100.6 | 16,061 / 14,549 |
| `c3n` | 216.0 / 91.1 | 140.0 / 53.9 | 13.2 | 202.1 / 124.7 | 16,057 / 15,581 |
| `g2` | 219.1 / 90.5 | 140.8 / 51.5 | 13.1 | 203.8 / 124.5 | 16,056 / 15,581 |
| `g4` | 219.6 / 90.8 | 134.1 / 47.8 | 13.2 | 203.8 / 122.7 | 16,055 / 15,581 |
| `g6` | 217.6 / 89.7 | 125.4 / 44.5 | 13.1 | 203.5 / 120.7 | 16,054 / 15,581 |

- Thinking against tool calls on the 4070: `g4` 120.5 / 143.5 W, `g6` 112.7 / 133.5 W. Less drafting at high theta
  shows mostly in thinking.
- The second R9700 holds no model.
- No non-finite events, window or chain failures, or request errors in any run.
- Driver pauses (count / longest ms):

  | Run | Pauses | Longest ms |
  |---|---:|---:|
  | `c3r` | 16 | 3,611 |
  | `c3n` | 4 | 2,308 |
  | `g2` | 6 | 2,917 |
  | `g4` | 7 | 2,517 |
  | `g6` | 8 | 1,835 |
  | `tok-off-trace` | 1 | 382 |
  | `tok-gate-trace` | 2 | 1,374 |

  `c3r` had the most pauses.
- Memory:
  - Lowest MemAvailable was 2,717-3,068 MiB in the replays, 5,065 / 3,800 MiB in the probes.
  - Swap peaked at 800-967 MiB in the replays. In `tok-off-trace` it peaked once at 9,760 MiB, up from 467 MiB at the
    start.
  - The PSI watchdog did not trip.

## Run conditions

- **7 GPU starts, 43.7 of the 60 minutes.** Two probe starts of 1.5 min and five replays of 8.1-8.2 min, run one
  after another.
- Each start ran in its own transient user service (`strata-0149-*`, `SendSIGKILL=no`, `KillSignal=SIGINT`), started in
  turn by a driver service (`out/handoff-0149/drive.sh`). Each went through `bench_set.py --no-thp --sysprobe`.
- `HSA_ENABLE_SDMA=0` was set in every effective config and in each service's environment.
- PSI watchdog: `full avg10` ≥ 40% for 10 s sends a cooperative SIGINT. The server's last-resort kill was replaced by
  terminate. Scripts: `.ai/runs/0149-runner.py` (replays) and `.ai/runs/0149-tokens-runner.py` (probes).
- All seven after-run checks were **normal**, and the kernel logs are empty. No engine or server was left running.
- Assets: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `session-20261123`.
- Outputs are in `out/handoff-0149/`:
  - `configs/`;
  - `tok-*-trace/` (`tokens.jsonl`, engine logs), with traces in `traces/`;
  - `replay-<name>/` (`results/<name>/replay/`, `system-<name>.jsonl`, `run-state/<name>/engine.log`);
  - `summary.txt` (`.ai/runs/0149-summary.py`), `replay-summary.md` (`replay_session.py summary`) and `sys.md`
    (`system_probe.py report`).
- Not done: repeats or alternating order for spread, and a config that separates the gate from
  `STRATA_MIXED_FRONT_PRIO`.
