# Handoff 0154

## Tier
1

## Objective
1+2 with the drafter on the 4070 (the Human User, 2026-12-21): find what cost `c3d` its 7% in report 0153, the 799
experts the 4070 lost to the drafter (served by the front's CPU pool) or the CPU pool's spinning, and whether one
layer fewer on the 4070 makes the drafter there pay. One replay of `session-0151` per config, `c3` first and last.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Report 0153 (`session-0151`, two replays each): `c3` 143.9 tok/s decode, 1,685 prompt; `c3d` (drafter on the 4070,
  gate, front priority) 133.3 / 1,575 (-7.4% / -6.5%). The drafter's 1,272 MiB leave the 4070 6,881 of its 7,680
  experts; the 799 missing ones go to the front process's CPU pool, whose 15 workers then spin through the whole decode
  (whole machine 48% against 5-6.5%, CPU package 102 W against 49 W). The 4070 became the limit: 54% busy against
  38%. With all 7,680 experts on the 4070 (0153's token starts) the pool was idle (1.4%), at 159 MiB free and the
  LOW warning, and the front's prompt chunk fell from 2,048 to 1,024 tokens.
- One expert is about 1.4 MiB here. With 14 front layers the 4070 needs 7,168 experts: an estimated 0.5-0.8 GB
  should stay free, enough for the full prompt chunk. Confirm from the start log.
- `STRATA_POOL_SPIN_US` is the CPU pool's test knob for its spin before sleep (`src/kernels/cpu/pool.cpp`,
  `kSpinBeforeSleep`); the front process inherits the environment. 0 = no spin.
- Prompts of 32K tokens or more fail with the drafter on the 4070 in 1+2 (report 0153, a bug in the front link;
  not fixed). The replays read at most about 5K new tokens at once and are not affected. No quick bench here.
- The tokens of `c3d` were checked in report 0153. These configs change where the experts sit, the layer count on the
  4070 and the pool's spin, no arithmetic: no token check.
- New rule (`.ai/PROJECT.md`, "Replays of a recording"): one run per config, the reference first and last.
- Engines: report 0152's builds (`2b29d2187`, `out/handoff-0152/{hip,cuda}/strata`), used in place; no rebuild.

## Tasks
1. Configs in `out/handoff-0154/configs/`, from report 0153's `c3` and `c3d`:

   | Name | From | Change |
   | --- | --- | --- |
   | `c3` | 0153 `c3` | - |
   | `c3df` | 0153 `c3d` | all 7,680 experts on the 4070: `--front-arg --expert-cache --front-arg 7680` (one `--front-arg` per word) |
   | `c3d14` | 0153 `c3d` | `--front-layers 14` (the host's split stays `auto`) |
   | `c3dn` | 0153 `c3d` | `STRATA_POOL_SPIN_US=0` in the environment |

   From each start: the layer plan per card, the drafter's card, expert slots per card against all experts of its
   layers, VRAM free per card after load, the front's prompt chunk, the LOW warning if any.
   If `c3d14` cannot hold all 7,168 experts on the 4070, run it as it comes and say how many it holds.
2. **Replays** of `session-0151` (whole), `bench_set.py --tool replay --sysprobe --no-thp`, one each, in this order:
   `c3`, `c3df`, `c3d14`, `c3dn`, `c3`.
3. **Repeat only where needed:** if a config's decode or prompt rate lands within 3% of the mean of the two `c3` runs,
   replay that config and `c3` once more each (that config first). At most two such pairs; the closest first.
4. `replay_session.py summary`; `system_probe.py report`; CPU while decoding, prompt reading and idle as in report 0153
   (`.ai/runs/0153-cpu.py`), with the same per-CPU groups (host thread, host pool, front thread, front pool).

## Hardware Test Budget
70 minutes of GPU runs: about 45 for the five replays, the rest for the repeats of task 3.

## Completion Criteria
- Five replays, plus the repeats task 3 calls for; or where the set stopped and why.

## Reporting
- Per start: the items of task 1.
- Per replay: wall time, engine decode tok/s, prompt tok/s, phase table, drafts accepted, generated tokens, pipeline
  and gate counts.
- The two `c3` runs: both values and their difference (drift over the session). Each config in percent against the
  mean of the two `c3` runs, decode and prompt; repeated configs with both values.
- Per replay while decoding: power and utilisation per card; whole-machine CPU, CPU package W and the front pool's
  CPU %. Prompt reading and idle the same, shorter.
- What answers the objective: whether `c3df` comes back to `c3` (then the CPU experts were the cost), whether `c3dn`
  drops the CPU load and keeps `c3d`'s rate (then the spin costs nothing) or gains, and where `c3d14` lands.
- Non-finite events, window failures, pauses, penalty fallbacks.
