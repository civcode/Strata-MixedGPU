# c3 with several host cards (1+2 as a real three-stage pipeline)

Status: implemented on `chat/1plus2-front-drafter` (opt-in `STRATA_MIXED_C3=1`), not yet built or run on the cards
(2026-12-21).

## The problem

In 1+2 the RTX 4070 Ti SUPER is not a pipeline stage of its own. Since report 0077 it is attached to the host's stage 0
(the first R9700): stage 0's verifier launches the front stage's window first (`FrontCalls::pl_launch`, PlRun), then
its own graph, which waits on the front's ready word on its GPU. So every window runs on the 4070 and then on the first
R9700, one after the other, and vanilla's pipeline overlaps only two stages: {4070 + R9700 #1} against R9700 #2. The
4070 and the first R9700 never work on different windows at the same time.

1+1 had the same structure until c3 (report 0142): there the loop sends stage 0 straight to the front worker
(`queue_remote`), and the one HIP stage is the last stage. c3 was written for exactly one host card
(`mixed_decode_pipe` needs `single_mixed_host`).

## The goal

A three-stage pipeline 4070 | R9700 #1 | R9700 #2 (generally: front process | host stages 0 .. n-2 | host's last stage),
with vanilla's scheduling: window K+1 follows window K through the front stages one stage behind; speculative windows
(guesses) on every front stage; only the last stage waits for K's verdict.

## The design

Front stages of the decode loop, `pl_nf = 1 + (n_stages - 1)`:

| Loop stage `st` | What runs it | Launch | Commit | Undo of a wrong guess |
| --- | --- | --- | --- | --- |
| 0 (`st < pl_rem`, `pl_rem = 1`) | the front process | `queue_remote` (PlRun; submission only) | `mixed_host.pl_commit` | PlUndo (the front restores its own GDN snapshot), then the commit replayed |
| 1 .. n-1 | host stage `st - 1` (`stage_ver_p(st - pl_rem, parity)`) | vanilla `pl_launch` (the first host stage's graph waits on the front's ready word) | vanilla `pl_commit_async` | vanilla: the host's GDN snapshot, the commit replayed |
| last | `stages.back()` | vanilla | vanilla | never speculative |

- **The front calls inside the first host stage are turned off for the decode loop** (`Verifier::set_front_pl(false)`
  on both parity verifiers; on again when the loop ends). The prompt's pipelined windows (`read_windows_pl`) and the
  serial decode keep 0077's attachment.
- **Snapshots:** `pl_snaps[st]` for the host's front stages only (`st >= pl_rem`); the front process snapshots its own
  (PlRun / PlUndo). `pl_stream` stays indexed by host stage (`st - pl_rem`). The PLE history (`ss.ple_prev`) belongs to
  the host's first stage (`st == pl_rem`).
- **A guess's PlRun:** only once A runs on the host's first stage and the front has A's rows (the parity's ready word
  is 1), as in 1+1's c3 (a PlRun waits for the single front pool runner; the host keeps serving its stages meanwhile).
  Then B follows A through the host's front stages as vanilla's guesses do.
- **Gating:** the guess's launch on the front process uses vanilla's theta; the guess gate (`STRATA_MIXED_CHAIN_GATE=1`)
  works here too. Forced misses (`STRATA_PIPELINE_FORCE_MISS`) through vanilla's `make_b`.
- **Unchanged:** vanilla's scheduling, verdict, commits and undo for the host stages; the last stage; the prompt path;
  the serial loop (requests with penalties stay serial: vanilla's check, `--think` for development).
- **The drafter** can stay on the last R9700, sit on the first (vanilla's `mtp_first`) or go to the 4070
  (`STRATA_MIXED_FRONT_DRAFTER=1`, same branch).

## What is not done

- Built and run: nothing yet. Syntax-checked against the CUDA headers; `check_off_is_vanilla.py` passes.
- No prestaging of a guess on the first host stage (vanilla prestages on stage 0, which is now the front process).
- Split timing (`STRATA_SPLIT_TIMING`) has no per-stage lines for this mode yet.

## Test plan (one handoff, about an hour)

1. Build both engines; CPU tests; `check_off_is_vanilla.py`.
2. **Tokens:** same-layout probes (report 0145's method) of 1+2 with `STRATA_MIXED_C3=1` against 1+2 without it, also
   with `STRATA_PIPELINE_DEBUG=1 STRATA_PIPELINE_FORCE_MISS=3` (every third guess wrong: the undo paths on both kinds of
   front stage). Expect exact or within the near-tie tolerance.
3. **Is it parallel:** one traced start (`STRATA_PIPELINE_TRACE`) with utilisation per card: windows in flight on the
   4070 and the first R9700 at the same time; the first R9700's wait on the ready word.
4. **Speed:** replays (two each, alternating) of 2x R9700 (the reference for 1+2), 1+2 today, 1+2 with
   `STRATA_MIXED_C3=1`, and with the gate (theta 0.4); prompt and decode, power and utilisation per card.
