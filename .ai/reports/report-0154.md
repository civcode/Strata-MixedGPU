# Report 0154 — 1+2 with the drafter on the 4070: all experts there, 14 front layers, no pool spin

**Completed.** Seven replays of `session-0151` ran: the five planned ones plus one repeat pair (`c3d14`, `c3`). No config
with the drafter on the 4070 reached `c3`'s decode rate:

| Config | Decode vs `c3` | Prompt vs `c3` |
|---|---:|---:|
| `c3df` | −3.7% | −3.2% |
| `c3d14` | −7.9% | +2.6% (no measurable difference) |
| `c3dn` | −7.3% | −9.3% |

1. **The CPU experts were about half of `c3d`'s cost.** With all 7,680 experts on the 4070 (`c3df`), the front pool is
   idle and decode comes back about 4% (`c3dn`, which has `c3d`'s layout, is the in-session comparison). It still stays
   3.7% below `c3`.
2. **The spin costs nothing and gains nothing.** `STRATA_POOL_SPIN_US=0` (`c3dn`) changes these figures, while decode
   stays at 0153's `c3d` level (133.9 against 133.3, another session):

   | | Spin on (0153 `c3d`) | Spin off (`c3dn`) |
   |---|---:|---:|
   | Whole machine | 48% | 8.7% |
   | Front pool | 88% | 3.7% |
   | CPU package | 102 W | 64 W |
3. **`c3d14` does not make the drafter on the 4070 pay.** Its decode is as low as `c3d`'s and its prompt reading is level
   with `c3`. The auto cache left the 4070 263 experts short, so the front pool still spins.

Engines: report 0152's builds (`2b29d2187`, `out/handoff-0152/{hip,cuda}/strata`), used in place.
- `HSA_ENABLE_SDMA=0` was set in every config and environment.
- Every start used the MTP drafter (`drafting: mtp`), with `kv_resident=0` and pipeline windows 2. Each logged the C3
  line, and the `c3d*` starts also logged the priority-−2 line.
- GPU time: 21:21:59–22:13:20, 51 of the 70 minutes.
- Every after-run check was normal and every kernel excerpt empty. No GPU process or unit is left running.
- Inputs: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj` and `session-0151` (`.ai/DATA.md`), with 0127's expert
  profile.

## Starts (task 1, from the engine logs)

| Config | 4070 layers | R9700 #1 / #2 layers | Drafter | 4070 slots / experts of its layers | R9700 #1 / #2 slots (all of their layers) | VRAM free after load MiB (4070 / #1 / #2) | Front prompt chunk (`prefill_cap`) | LOW warning |
|---|---|---|---|---|---|---|---:|---|
| `c3` (3 starts) | 0–14 | 15–30 / 31–47 + head | R9700 #2 | 7,680 / 7,680 | 8,192 / 8,704 | 1,005 / 11,682 / 7,848 | 2,048 | no |
| `c3df` | 0–14 | 15–30 / 31–47 + head | 4070 | 7,680 / 7,680 | 8,192 / 8,704 | **159** / 11,682 / 9,136 | **1,024** | **yes** |
| `c3d14` (2 starts) | **0–13** | **14–30** / 31–47 + head | 4070 | **6,905 / 7,168** | 8,704 / 8,704 | 847 / 10,898 / 9,136 | 2,048 | no |
| `c3dn` | 0–14 | 15–30 / 31–47 + head | 4070 | 6,881 / 7,680 | 8,192 / 8,704 | 843 / 11,682 / 9,136 | 2,048 | no |

**`c3d14` cannot hold all 7,168 experts as it comes.** It holds 6,905, 263 short. Dropping one layer from the 4070 left
only about 60 MiB more free before the cache ("11.95 GiB free" against `c3d`'s 11.89). The auto cache then kept the
usual reserve and ended at 847 MiB free.

It was run as it came, as the handoff asks. Holding all of them needs about 370 MiB more, so
`--front-arg --expert-cache --front-arg 7168` should leave about 480 MiB free. That is an estimate; it was not run. The
host's auto split moved layer 14 to R9700 #1 (`K=31`, all 17,408 host pairs cached).

## Replays (tasks 2–3)

Order: `c31`, `c3df`, `c3d14`, `c3dn`, `c32`, then the repeat pair `c3d142`, `c33`.

- Every replay ran all 49 requests: 0 request errors, 0 prompt mismatches, 69,040 new prompt tokens read.
- Wall times include the recording's pauses. There was no answering phase.
- Phase values are tok/s with seconds in brackets, from `/metrics`.

| Run | Wall s | Decode tok/s | Thinking | Tool calls | Overall | Prompt tok/s | Accepted | Generated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| c31 | 385.7 | 146.30 | 127.29 (62.0) | 158.95 (78.8) | 145.01 | 1,746.4 | 81.61% | 24,113 |
| c3df | 408.3 | 139.09 | 115.69 (62.0) | 152.33 (99.4) | 138.26 | 1,665.2 | 77.54% | 25,851 |
| c3d14 | 428.5 | 133.55 | 112.18 (72.8) | 145.73 (110.1) | 132.37 | 1,742.1 | 78.05% | 27,716 |
| c3dn | 425.3 | 133.88 | 111.72 (72.6) | 147.66 (103.1) | 132.81 | 1,559.6 | 77.88% | 26,808 |
| c32 | 405.2 | 142.61 | 124.25 (75.8) | 154.10 (86.1) | 140.12 | 1,693.0 | 81.34% | 26,249 |
| c3d142 | 419.4 | 132.56 | 115.46 (83.9) | 145.17 (92.0) | 131.00 | 1,785.4 | 77.73% | 26,482 |
| c33 | 415.1 | 145.31 | 122.88 (65.8) | 159.05 (105.7) | 145.17 | 1,764.7 | 82.23% | 28,388 |

**Drift.** `c32` against `c31`: decode 142.61 against 146.30 (−2.5%), prompt 1,693.0 against 1,746.4 (−3.1%). The
reference mean of `c31` and `c32` is 144.46 decode and 1,719.7 prompt. `c33` (145.31 / 1,764.7) lies inside or just
above that range.

| Config | Decode values | Decode vs `c3` mean | Prompt values | Prompt vs `c3` mean |
|---|---|---:|---|---:|
| `c3df` | 139.09 | **−3.71%** | 1,665.2 | **−3.17%** |
| `c3d14` | 133.55, 132.56 | **−7.55%, −8.23%** (mean −7.89%) | 1,742.1, 1,785.4 | +1.30%, +3.82% (mean +2.56%) |
| `c3dn` | 133.88 | **−7.32%** | 1,559.6 | **−9.31%** |

**Task 3.** Only `c3d14`'s prompt rate (+1.30%) fell within 3%, so it was the one pair repeated. `c3df` (−3.71% /
−3.17%) was just outside.
- `c3d14`'s two prompt values (1,742–1,785) and `c3`'s three (1,693–1,765) overlap: no measurable difference.
- Its decode values lie apart from `c3`'s in every run.

Pipeline and gate counts (warm-ups included). The gate columns count the chains that drafted on and those that stopped.

| Run | Windows | Speculative | On path | Rolled back | Below theta | Gate drafted on / stopped |
|---|---:|---:|---:|---:|---:|---:|
| c31 | 12,933 | 11,679 | 7,999 | 3,680 | 1,198 | — |
| c3df | 13,793 | 12,268 | 7,845 | 4,423 | 1,471 | 5,177 / 717 |
| c3d14 | 15,365 | 13,721 | 8,816 | 4,905 | 1,588 | 6,016 / 477 |
| c3dn | 14,474 | 12,877 | 8,230 | 4,647 | 1,540 | 5,539 / 649 |
| c32 | 14,445 | 13,051 | 8,708 | 4,343 | 1,332 | — |
| c3d142 | 14,432 | 12,816 | 8,027 | 4,789 | 1,557 | 5,752 / 594 |
| c33 | 15,390 | 13,885 | 9,817 | 4,068 | 1,449 | — |

None of the replays had non-finite logits, window or chain failures, penalty fallbacks or `hogged CPU` lines. Driver
pauses (`paused the GPU`, count / longest ms):

| Run | c31 | c3df | c3d14 | c3dn | c32 | c3d142 | c33 |
|---|---|---|---|---|---|---|---|
| Pauses | 6 / 3,185 | 8 / 2,455 | 7 / 1,773 | 9 / 2,424 | 7 / 7,419 | 8 / 3,619 | 10 / 3,050 |

Memory was not a constraint: MemAvailable stayed at 46.7 GB or more, and swap peaked at 637–662 MiB.

## Power, utilisation and CPU (task 4)

Method: the system probe, aligned to the `/metrics` phases (`.ai/runs/0154-cpu.py`, which is `0153-cpu.py` plus
per-card columns). The per-CPU groups are 0153's:
- CPU 0: host thread;
- CPUs 1–15: host pool;
- CPU 16: front thread;
- CPUs 17–31: front pool.

Cards are given as W / busy %.

**Decoding:**

| Run | 4070 | R9700 #1 | R9700 #2 | Whole CPU % | Package W | Host 0 | Host pool | Front 16 | Front pool |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| c31 | 125 / 37 | 169 / 79 | 250 / 83 | 6.5 | 48.9 | 99.6 | 3.4 | 38.3 | 1.3 |
| c3df | 150 / 50 | 173 / 78 | 135 / 55 | 6.3 | 47.8 | 99.3 | 3.2 | 39.9 | **1.0** |
| c3d14 | 144 / 51 | 181 / 80 | 134 / 55 | 42.5 | 94.1 | 99.3 | 5.8 | 41.6 | **75.4** |
| c3dn | 145 / 54 | 173 / 79 | 135 / 56 | 8.7 | 64.2 | 99.2 | 5.2 | 44.3 | **3.7** |
| c32 | 125 / 38 | 176 / 80 | 251 / 82 | 6.5 | 49.1 | 99.4 | 3.3 | 38.4 | 1.3 |
| c3d142 | 142 / 51 | 180 / 80 | 131 / 55 | 41.2 | 92.7 | 99.3 | 5.9 | 41.4 | **72.6** |
| c33 | 125 / 38 | 176 / 80 | 254 / 83 | 6.5 | 49.2 | 99.7 | 3.2 | 38.0 | 1.5 |

**Prompt reading.** The cards are 4070 / R9700 #1 / R9700 #2, as W / busy %.

| Run | 4070 | R9700 #1 | R9700 #2 | Whole CPU % | Package W | Front pool % |
|---|---|---|---|---:|---:|---:|
| `c3` (three runs) | 118–119 / 32–39 | 121–126 / 47–48 | 150–155 / 52–55 | 5.5–5.6 | 42 | 1.2–1.5 |
| `c3df` | 138 / 44 | 119 / 45 | 110 / 43 | 5.3 | 41 | 0.9 |
| `c3d14` (both runs) | 130–131 / 39–46 | 124–127 / 47–48 | 97–105 / 37–39 | 20.3–20.8 | 62 | 31.5–32.3 |
| `c3dn` | 132 / 54 | 113 / 43 | 96 / 36 | 6.3 | 49 | 1.7 |

**Idle.** In every run the cards drew 10–18 W at 0–3% busy. The whole CPU was at 1.6–1.9% and the package at 22–23 W.

Full table: `out/handoff-0154/cpu.md`.

## What answers the objective

**`c3df`: partly back.**
- With all experts on the 4070, the front pool is idle (1.0%). The machine is at `c3`'s 6.3% and 48 W.
- Decode rises to 139.1, against `c3dn`'s 133.9 in the same session (`c3dn` has `c3d`'s layout; its spin setting
  changes no rate) and 0153's `c3d` 133.3. That is about +4%, so the 799 CPU experts were about half of `c3d`'s 7%.
- It still stays 3.7% below `c3`, and prompt reading 3.2% below. In this start the 4070 has only 159 MiB free, the LOW
  warning, and a 1,024-token front prompt chunk.
- The rest of the loss goes with the drafter on the 4070 in every `c3d*` config:
  - the 4070 is 50–54% busy against 37–38%;
  - the second R9700 is relieved (55% against 83%);
  - drafts accepted fall to 77.5–78.1%, against 81.3–82.2% with the drafter on R9700 #2.

  The acceptance drop (same drafter, other card and the chain gate) means more rolled-back windows: 4,423–4,905
  against 3,680–4,343. I have not separated this from the 4070's own load.

**`c3dn`: the spin costs nothing and gains nothing.**
- With the spin off, the machine falls from 48% to 8.7% and the package from 102 W to 64 W (0153's `c3d` figures). The
  front pool falls from 88% to 3.7%.
- Decode stays at `c3d`'s level (133.88 against 133.34; cross-session, inside the spread).
- Its prompt figure (−9.3% against `c3`, 0153's `c3d` −6.5%) is one run. It is not separable from session spread.

**`c3d14`: lands at `c3d`'s decode, with prompt reading level with `c3`.**
- Decode is −7.9% in both runs. Prompt reading is +2.6%, which is no measurable difference.
- As auto-sized it still lacks 263 experts, and its front pool spins at 73–75%. So it does not test "all experts on the
  4070 with a full prompt chunk".
- It does show that one layer less on the 4070 does not rescue the decode.
- An explicit 7,168-slot front cache (about 480 MiB free, estimated) is the untested variant.

## Files

- Configs: `out/handoff-0154/configs/` (`.ai/runs/0154-configs.py`, from `out/handoff-0153/configs/{c3,c3d}.json`).
- Per-run outputs: `out/handoff-0154/replay-<name>/`. The driver is `out/handoff-0154/drive.sh`, its log `drive.log`.
- Summaries in `out/handoff-0154/`:
  - `starts.md` (`.ai/runs/0154-starts.py`);
  - `summary.txt` (`.ai/runs/0154-summary.py`);
  - `replay-summary.md` (`replay_session.py summary`);
  - `sys.md` (`system_probe.py report`);
  - `cpu.md` (`.ai/runs/0154-cpu.py`).
- The runner is `.ai/runs/0154-runner.py`, which is 0153's runner with 0154's paths.
