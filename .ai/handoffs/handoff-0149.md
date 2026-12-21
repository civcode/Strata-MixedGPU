# Handoff 0149

## Tier
1

## Objective
The guess gate on `feat/pipelined-1plus1` (`13ec5348b`, the Human User, 2026-12-21): build it, check that it leaves
the tokens alone, and measure c3 with the drafter on the 4070 at three thresholds against c3 without the gate, with
replays of a recorded pi session instead of live pi sessions. 1+1 at 16 GB.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Reports 0144-0146: with the drafter on the 4070 (`STRATA_MTP_STAGE0=1`), prompts are faster (+6.7% at 4K) and the
  R9700 gets about 480 more expert slots, but agent decode is worse (0146 `c3n`: effective -3.7% against serial,
  thinking -9.9%). After a wrong guess (about 7 in 10, report 0139) the chain drafts 7 outputs on the 4070: A's drafts,
  then the next guess B's, beside A's own front layers, which the R9700 waits for (front window 4.3 -> 6.4 ms, 0144).
- Vanilla already launches B only when its estimated chance is at least theta (`STRATA_PIPELINE_THETA`, 0.2), but the
  chain drafts B's tokens in every case. **The gate** (`STRATA_MIXED_CHAIN_GATE=1`, `.ai/DIVERGENCE.md`): after a
  wrong guess the chain drafts A's drafts only; once A's size is known it drafts on for B only when B could launch
  (A accepted whole with a chance of at least theta). The windows launched are the same as without it. A higher theta
  launches fewer guesses, with less drafting.
- `STRATA_MIXED_FRONT_PRIO=1`: on the 4070 the front's window stream above the drafter's chain (it runs at the
  default priority there; 0144: the chain at the highest priority was slower).
- Link protocol 6 (`MtpChainExtend`): both engines must be this build.
- Report 0148: live pi sessions follow different trajectories (thinking moved ±5-6% between nights for the same
  config). **Replays** give every config the same requests: `bench_set.py --tool replay` (new on
  `release/mixed-split-preview`) runs `mixed_split/tools/replay_session.py run` (greedy, recorded pauses) against each
  config's fresh server. The recording is `session-20261123` in `.ai/DATA.md` (107 requests; report 0094: three full
  replays at maxperf within about ±2% in decode rate).

## Tasks
1. Build both engines from `feat/pipelined-1plus1` at `13ec5348b` (or the branch head if you fix something; say what).
   CPU tests (`mixed_split` ctest), `check_off_is_vanilla.py`.
2. **Tokens:** report 0145's same-layout probes (`.ai/runs/0144-tokens.py`; pinned host slots
   `STRATA_MIXED_PIN_HOST_SLOTS=1`, `--adapt-swaps 0`, `STRATA_ROUTE_TAIL_SKIP=0`), c3 with the 4070 drafter, the gate
   on (theta 0.2) against off. The windows are the same, so expect exact or within the near-tie tolerance of
   `.ai/RC.md`. A probe over the tolerance: find where it first differs before going on.
3. **The slice:** pick `--limit N` from the recording so that one replay takes about 7 minutes at 16 GB (estimate from
   its recorded prompt and generated tokens at about 2,000 prompt and 105 decode tok/s); the same N for every config.
4. **Replays,** one each, in this order, from report 0146's `c3r` / `c3n` configs (16 GB, host reserve 16550, 15 front
   layers, MTP 4), with `STRATA_DECODE_TIMING=1` in every config's `env`:

   | Name | From | Added to `env` |
   | --- | --- | --- |
   | `c3r` | 0146 `c3r` | - |
   | `c3n` | 0146 `c3n` | - |
   | `g2` | 0146 `c3n` | `STRATA_MIXED_CHAIN_GATE=1`, `STRATA_MIXED_FRONT_PRIO=1` |
   | `g4` | 0146 `c3n` | as `g2`, plus `STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_THETA=0.4` |
   | `g6` | 0146 `c3n` | as `g2`, plus `STRATA_PIPELINE_DEBUG=1`, `STRATA_PIPELINE_THETA=0.6` |

   `bench_set.py --tool replay --bench "<recording> --limit N" --sysprobe --no-thp ...`. Confirm from each start the
   drafter's card, the expert slots per card, and in `g2`-`g6` the front's "window stream priority" line.
5. `replay_session.py summary` over the five runs; `system_probe.py report`.

## Hardware Test Budget
60 minutes of GPU runs (builds not counted).

## Completion Criteria
- The token comparison, and five replays of the same slice; or the point where a task stopped and why.

## Reporting
- Build, tests, `check_off_is_vanilla.py`.
- Tokens: exact / within tolerance / over; for any probe over, where it first differs.
- The slice (N, recorded tokens) and each replay's wall time.
- Per replay: engine decode tok/s, the phase table (thinking, answering, tool calls), prompt tok/s, draft acceptance,
  and the summed per-request pipeline lines: speculative windows, rolled back, and the gate's counts (drafted on / stopped).
- In percent: `c3n`, `g2`, `g4`, `g6` against `c3r`; `g2`, `g4`, `g6` against `c3n`.
- Average power and utilisation per card while decoding; VRAM per card; non-finite events, window failures, pauses.
