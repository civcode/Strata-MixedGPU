# Implementation roadmap: a pipelined 1+1

The way to the architecture in `.ai/FASTER_1PLUS1.md`: the RTX 4070 Ti SUPER as pipeline stage 0 with the MTP draft
layer, the R9700 as stage 1 (Chat AI with the Human User, 2026-12-20). Each milestone ends at a gate: the Human User
decides whether the next one starts. Handoffs are written per milestone, after the gate, not ahead.

## Rules for every milestone

- **First rule:** `HSA_ENABLE_SDMA=0` in every GPU run; GPU jobs detached through `bench_set.py`; cooperative stops only.
- Every engine change inside `#if defined(STRATA_MIXED_SPLIT)`; vanilla's pipeline loop, verifier and drafter reused
  wherever possible; no new config structures; `check_off_is_vanilla.py` 11 of 11 after each build.
- The link protocol version (`kLinkProtocol`, `front_link.hpp`, now 4) rises with every message change; host and front
  refuse a mismatch, as today.
- Each code step: CPU tests (`mixed_split_tests`, the stub backend and mock worker) before the GPU, then a build of
  both engines, then the token check, then the quick bench.
- **Measuring:** quick bench with `--think` and `--sysprobe` (`.ai/PROJECT.md`); the split timing and the pipeline
  trace where the question is where time goes; never a traced run against an untraced one. Agent runs only on the
  Human User's request.
- **Reference configs:** 1+1 at 16 GB (`.ai/runs/fair-4070-vs-1plus1-16gb.md`, host reserve 16550, 15 front layers,
  vision on the CPU) and 1+1 at 32 GB; MTP 4 unless a milestone says otherwise.

## M0: Plan (done)

`.ai/PLAN_1PLUS1.md` (Chat AI, 2026-12-20, from the source and the design notes of 0095 and 0099-0101): the pipeline as
a **zero-layer stage 0** on the host (c2a), vanilla's loop unchanged; the drafter in the front process as a **remote
drafter** (option A of `.ai/design/drafter-placement.md`); the open reads listed there. No separate baseline run (the
Human User, 2026-12-20): reports 0135 and 0139-0141 are the reference, and each milestone's check runs serial beside
the new mode in the same session.

## M1: The drafter in the front process (serial mode)

| | |
| --- | --- |
| Tier | 1 |
| GPU | build, token check, quick bench |

1. **Link:** messages for the final hidden rows of the accepted tokens (host to front) and the draft chain with its
   probabilities (front to host); the version bump; CPU tests with the mock worker.
2. **Front:** the front process loads the draft layer and subset head on the 4070 (with `STRATA_MTP_STAGE0` meaning
   the front stage in a mixed split); a start that finds no room keeps the drafter on the host and says so in one line.
3. **Chain:** in serial mode the host sends the rows after each commit, the front runs the chain, the host merges the
   chain with its lookup drafts as today and verifies.
4. **Session state:** the drafter's KV window in reset, checkpoint save / restore, park / unpark (the front's park now
   with the draft layer); the conversation cache tests (`conversation_cache_test`, `conversation_copy_streams_test`).

**Done when:** greedy tokens identical to today's serial 1+1 over the quick suite and a 32K prompt (the drafts change
speed, not tokens); park / restore through a three-agent turn sequence without a non-finite event the old build does not
have; the 4070's VRAM within the budget (`FASTER_1PLUS1.md` section 3); quick bench not slower than serial 1+1 in the
same session beyond its spread.

**Gate G1:** the Human User looks at the numbers; M2 starts or M1 is fixed.

## M2: The 4070 as pipeline stage 0

| | |
| --- | --- |
| Tier | 1 |
| GPU | build, token check, traced and untraced quick bench |

1. The design chosen at G0: the guessed window K+1 runs only on the front stage (with its draft chain), the host's
   local stage runs only confirmed windows; the undo restores the front's snapshot (exists, report 0077).
2. The 0100 carved stage is not used in this mode.
3. The pipeline trace marks which card ran a guessed window (the R9700 must never).

**Done when:**
- the pipelined loop's tokens equal the serial loop's **on the same layout** (the same expert slots: the pipelined
  config with `STRATA_PIPELINE_SWITCH` `pw=0`), up to the near-tie tolerance of `.ai/RC.md`. Against a
  `--pipeline-windows 0` start the slot counts differ and larger gaps are an expert-layout effect, not a pipeline
  fault (the Human User, 2026-12-20; reports 0142, 0143);
- with `STRATA_PIPELINE_FORCE_MISS=1` (every guess wrong) decode is not slower than serial: the principle's hard test;
- the trace shows no guessed window on the R9700;
- with normal guesses, decode at least equal to serial in chat and agent turns.

**Gate G2.**

## M3: Prompt reading in pipelined mode

| | |
| --- | --- |
| Tier | 1 |
| GPU | build, quick bench with `--long 64k,128k` |

The pipelined mode reads prompts the serial way: the front stage reads chunk k+1 while the R9700 reads chunk k, full
chunks (`auto:16384`), no loan from a small stage.

**Done when:** prompt tok/s at 4K, 16K, 32K, 64K and 128K not below serial in the same session, and the same first tokens.

**Gate G3.**

## M4: Measure and tune

| | |
| --- | --- |
| Tier | 2 |
| GPU | quick bench, three fresh starts per variant, alternating |

1. Serial against pipelined, 1+1 at 16 GB and 32 GB, MTP 2, 3 and 4, with the system probe (energy per token) and,
   in one extra traced start per variant, the guess rates.
2. If a guess rate is low: vanilla's launch threshold (`STRATA_PIPELINE_THETA`, with `STRATA_PIPELINE_DEBUG=1`).
3. Both CPU cases: the full pool and 4 workers.

**Done when:** a table the Human User can decide from: the gain per variant, against the spread.

**Gate G4:** the Human User decides the defaults for one AMD card (pipelined or not, which MTP depth), or stops here and
keeps serial.

## M5: Defaults, documentation, agent runs

| | |
| --- | --- |
| Tier | 1, then 2 on request |

1. `setup.py`: the chosen defaults for one AMD card (today it writes `--pipeline-windows 0` there); setup tests.
2. `.ai/DIVERGENCE.md`, the MixedGPU documentation, `.ai/STATUS.md`.
3. Agent runs (pi), only when the Human User asks for them.

## Later

- **1+2:** the front stage with the drafter as stage 0, the two R9700s after it (`FASTER_1PLUS1.md` section 8).
  Implemented on `feat/pipelined-1plus1` (`STRATA_MIXED_C3`, `STRATA_MIXED_FRONT_DRAFTER`; `.ai/design/c3-several-host-cards.md`),
  tested in handoff 0152.
- **1+1 16 GB: more layers on the 4070** (the Human User, 2026-12-21: marked for later). Report 0151: while decoding the
  R9700 is 91-98% busy, the 4070 27-45%, and the 4070 alone runs all 48 layers with 5,499 expert slots at 112 tok/s, so
  the 4070 needs no full expert coverage of its layers. A sweep of 15, 18, 21 and 24 front layers (drafter on the
  R9700 for room), replays of `session-0151`, one each, the best two repeated (about 55 minutes); config only. The
  aim: balance the two cards and close report 0151's decode gap (`g4` -4.5% against the 4070 alone).

- **Three benchmark recordings** (the Human User, 2026-12-21: marked for later; 2026-12-22: now, handoff 0156). Three pi sessions of 30
  minutes each, the identical benchmark prompt (`.ai/runs/pi-sysgpu/prompt.md`), recorded on the 4070 alone with the
  Human User's full pi setup (`bench_set.py --pi-agent-copy full`, extensions, skills, global `AGENTS.md`; without
  `--no-extensions`), project folders outside the repository (`--pi-work-base`). One defined task, three trajectories:
  three reproducible sets for `--tool replay`, each replayed whole or as a slice (`--limit N`) to fit the time. The
  results per config: one value per recording and their mean, and whether all three point the same way. Recording
  needs internet (web tools, FetchContent); the replays do not. Then: the 4070 alone, `c3r`, `g4` and the layer sweep
  (above) on those sets.
  **Fixed 10-minute slices** (the Human User, 2026-12-21): per recording an early, a middle and a late slice of about
  10 minutes on the 4070 alone (`replay_session.py slice REC --minutes 10 [--start M]`), listed in `.ai/DATA.md` with
  their exact `--start` and `--limit`. Development runs one fixed slice, always the same; a decision uses every slice
  or the whole sets overnight.

- **1+2 layers moved from the second R9700 to the first, with heat and fan** (the Human User, 2026-12-22; cut from
  handoff 0155; now handoff 0158, on `session-0156c` middle). `c3` with `"layer_split"` auto, `"33"`,
  `"34"` (his live records: `34` about 5% below `auto`, the second R9700 quieter) and `c3df` (the drafter and all its
  experts on the 4070) auto and `"32"`; one replay each, `c3` first and last, no cool-downs, the start
  temperatures recorded. Per physical card: busy %, power, junction and memory temperature, fan duty and RPM, clock; the most even and
  quietest config and its cost in tok/s (`.ai/PROJECT.md`, "Balance and fan noise count too").
- **MTP draft settings for `c3df`** (the Human User, 2026-12-22: `c3df` is his favourite setup). The layout, from report 0159: **`c3df14-32`**
  (4070 0-13 with all 7,168 experts and the drafter, R9700 #1 14-31, #2 32-47 + head; 477 MiB free on the 4070, no
  LOW warning). The configs carry `--mtp-window 16384` (inherited since report 0145's base; the engine's default is
  32,768); 8K freed only 3 MiB in report 0159, so 32K costs a few MiB and fits. Each stage its own handoff, a fixed plan on
  `session-0156c` middle, the reference first and last, one replay each; thinking and tool-call tok/s reported
  apart (a different best length per phase points to a length per phase); the first start reports the config's
  current `--spec` and `--mtp-max-t`. Draft settings cannot change the tokens (every draft is verified): no token
  checks.
  - **Stage 1, the draft length** (`--spec` with `--mtp-max-t`): his records used 3 and 5; longer drafts pay in tool
    calls (most accepted) and cost in thinking, and every draft step is 4070 work, the busiest card in `c3df`.
    `--spec` 3, 4, 5, 6, the engine's adaptive length (`--spec-min-p 0.5`: a draft stops below that drafter
    probability; `--adapt-every` is the adaptive expert swap, not the draft length), and the reference with the drafter window
    at 32K (the Human User, 2026-12-22: the 4070 has room; at 150-240K contexts the drafter sees only its last 16K
    cells): 8 replays, about 60 minutes.
  - **Stage 2, the guess gate** (`STRATA_PIPELINE_THETA`, with `STRATA_PIPELINE_DEBUG=1`) on stage 1's best length:
    with the drafter on the 4070 the gate decides when it drafts on for the next window. Theta 0.1, 0.2 (default),
    0.4 (0149's 0.4 helped in 1+1; 0152's `c3g` had the drafter on the R9700): 5 replays, about 40 minutes.
  - Stage 1 is handoff 0163 (2026-12-22): the reference (`--spec 5 --mtp-max-t 2 --spec-min-p 0.5`, 16K window) is
    the best overall; tool calls lean to 4 MTP drafts, thinking to 2. Open leads: an MTP draft count per phase
    (thinking 2, tool calls about 4; the engine would have to tell the phases apart), and `--mtp-max-t 1`.
- **The settled configurations, then a review, then CPU counts** (the Human User, 2026-12-22). In this order:
  1. **Snapshot** (handoff 0162): `nv`, `r1` (one R9700 alone, never measured before), `2x`, `g4` (1+1 16 GB),
     `g4-32` (1+1 32 GB), `c3-34`, `c3df14-32`, one replay each of `session-0156c` middle, with prefill and decode and
     beside them RAM, CPU, power, VRAM and fans.
  2. **Review** of where each mixed config stands against every single-card setup, and the options for improvement
     that follow (Chat AI with the Human User).
  3. **CPU counts:** the same configs with the engine processes limited to 4, 8 and 16 logical CPUs (affinity on the
     server's process tree, the CPU pool sized to match; the form decided in the handoff), the full machine from the
     snapshot as the fourth point. Expected: the single-card setups lean on the CPU most (the 4070 alone serves many
     experts from it), so the CPU count should move them most; the mixed configs keep most experts on the cards.
     Not a clean cut everywhere: a config can give up a few percent of decode for flexibility, less RAM, less CPU,
     less power or less fan noise. So every row lists prefill, decode, RAM (MemAvailable minimum, the engine's PSS
     peak, swap), CPU (whole-machine %, package W), power per card and in all, energy per token, and fans (duty average, peak and histogram per card). About
     24 replays: a night.
- **The two R9700s swapped, with heat and fan** (the Human User, 2026-12-21; planned 2026-12-22: report 0160's set
  with the host cards in reversed order). One R9700 (`07:00.0`) runs its fan about 8 points above the other
  (`03:00.0`) at equal power (reports 0158, 0160), so the most even power was not the quietest. The same benchmark as
  report 0160 with `"gpu": [1, 0]` and `"gpu_order": "as_given"`, so `07:00.0` is R9700 #1 (layers from 14) and
  `03:00.0` is #2 (the last stage, the head): `c3df14-32`, `c3df14-31`, `c3df14-30`, `c3df14-32`, one replay each of
  `session-0156c` middle, back to back, the start values recorded; report 0155's builds. Per physical card (PCI
  address, and its position): busy %, power, junction, fan duty average and peak and its histogram (5-point bands,
  share of the timed part), clock while busy; #2 minus #1 power; tok/s and energy per token; each against report
  0160's same split. Read: a card that stays loud in both positions is louder by itself (its place in the case, its
  cooler, its fan curve); loudness that moves with the position comes from the stage's work. **The last stage's low
  clock** (the Human User, 2026-12-22: part of this evaluation): with the drafter on the 4070, R9700 #2 runs at about
  2,300-2,400 MHz while busy against #1's 3,000-3,130 (reports 0158-0160, every run). The reading so far: #2 has so
  little work (about 54% busy) that its power management keeps it at a lower clock level; but #2 computes the head
  and checks the guesses, so a lower clock there may lengthen every step. Report for both orders: each card's clock
  while busy (median and its distribution), its busy %, and the last stage's time per window
  (a short traced start per order with `STRATA_PIPELINE_DEBUG=1`, as in report 0152, apart from the replays: a traced
  run is never compared with an untraced one). The low clock with `07:00.0` as #2 and with `03:00.0` as #2
  tells whether it follows the position (the stage's load) or the card. Forcing a higher clock is a change to the
  card's power settings, which the project does not make; the finding goes to the Human User. About 35 minutes.

- **Several clients at once: three recordings replayed at the same time** (the Human User, 2026-12-23: "replaying three recording[s] at
  the same time to simulate multi client workload"; todo list, a candidate for a night run). `"parallel": 1`, so the clients share one queue and take turns, each with its
  own long conversation: it measures what fast prompts and parked conversations are worth together, and exercises park and restore.
  - **Needs:** the parking fix on 1+2 (`fd2a6fbd7`, tested in handoff 0171), and a replay tool for several clients: written
    (`mixed_split/tools/replay_clients.py`). Prepared as handoff 0172 (2026-12-23), the day is open.
  - **Load:** `session-0156a`, `-0156b`, `-0156c`, late slices (three trajectories of one task), recorded pauses kept, greedy.
  - **Fixed time, not fixed work:** each client reads its conversation once untimed, then all three run for 10 minutes. A setup that cannot keep
    three conversations reads 150K tokens or more at every switch and would need hours for a whole replay.
  - **Setups:** `c3df14-32`, `2x`, 1+1 at 16 GB, `nv`; about 15 minutes each, an hour in all.
  - **Report:** steps completed and tokens written (total, per client), time in the queue, time to first token, conversations parked / skipped /
    restored / evicted, tokens read again, time per restore, RAM, non-finite events, stalls. The clients' order differs between setups: totals
    compare, single steps do not.
  - **Longer variant:** a few hundred switches on 1+2 only, for the old non-finite event after a restore (reports 0131 and 0132: 3 of 271
    and 0 of 270 restores); 10 minutes give about 100 and prove nothing about it.

## Risks and what stops a milestone

| Risk | Where it shows | What then |
| --- | --- | --- |
| Vanilla's loop needs two local stages in more places than expected | M0's reading | the plan says so; design b, or the Human User decides |
| The 4070 has no room for the drafter beside 15 layers | M1's start | the fallback keeps the drafter on the host; M2 without the chain overlap, or 14 front layers |
| The rows' round trip per window costs more than the chain saves | M1's quick bench, split timing | measure the link; send rows with the commit instead of a message of their own |
| Drafter state lost or stale after park / restore | M1's cache tests, non-finite events | fix before M2; no pipelined runs on a cache that is not proven |
| A wrong guess still costs R9700 time | M2's FORCE_MISS run, the trace | M2 is not done; find the cost |
| The gain stays inside the spread | M4 | serial stays the default; the code stays behind `--pipeline-windows` |
