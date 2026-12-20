# Handoff 0144

## Tier
1

## Objective
Milestone M1 of `.ai/ROADMAP_1PLUS1.md`, first step: the MTP draft layer runs on the RTX 4070 Ti SUPER, in the front
process, as a remote drafter, in serial and in c3's pipelined mode (the Human User, 2026-12-20). In c3 the chain now
runs on the R9700 beside its verify windows and lengthens them by 1.2-1.4 ms (report 0143); on the 4070 it runs beside
them on the other card. Keeping the drafter's state through park, restore and checkpoints is the next step, not this
one.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run** (`bench_set.py` writes it into each config copy and the environment).

## Context
- Branch `feat/pipelined-1plus1` (c3: reports 0142, 0143). The design: `.ai/design/drafter-placement.md` section 5
  ("A, kept as the fallback"), summarised in `.ai/PLAN_1PLUS1.md` section 2:
  - front process: vanilla's `MtpDrafter` (`include/strata/core/mtp.hpp`) on the 4070 with the draft layer and the
    subset head, as `mtp_first` loads it on stage 0's card in one process;
  - host process: a remote mode of `MtpDrafter` (`mtp.cpp`, guarded) that forwards what the loop calls
    (`chain_launch`, `chain_poll`, `chain_outputs_ready`, `set_source_R`, `draft`, `draft_first`, `prefill`, `clear`,
    the KV operations), so the loop's call sites stay as they are;
  - per verdict the last stage's final rows of the accepted tokens (at most 8 rows x 10,240 fp32) go into a new slot
    of the shared region, a message carries what the chain needs, the outputs come back through the shared region
    with a sequence word per output;
  - prompt reading: each chunk's final rows go to the front for the drafter's prompt pass.
- Report 0095 measured one draft step at about 0.69 ms on the 4070, no faster than on the R9700: the gain is the chain
  leaving the R9700, not its speed.
- VRAM on the 4070 at 16 GB with 15 front layers and vision on the CPU: about 1,700 MiB free (report 0133); draft layer
  and subset head about 1,013-1,278 MiB, pipeline buffers 256 MiB.
- The token gate for the pipeline is the same-layout comparison (the Human User, 2026-12-20; roadmap M2).
- Changes to vanilla's code are allowed for performance (the Human User, 2026-12-20); inside
  `#if defined(STRATA_MIXED_SPLIT)`, recorded in `.ai/DIVERGENCE.md`; `check_off_is_vanilla.py` 11 of 11.

## Tasks
1. On `feat/pipelined-1plus1`: the remote drafter as above. Placement through vanilla's switch
   `STRATA_MTP_STAGE0=1`, read in a mixed split as "the drafter on the front stage"; unset or 0 keeps today's placement.
   A front that cannot load it (VRAM) says so in one line and the host keeps the drafter. The link protocol version
   goes up; host and front refuse a mismatch.
2. The drafter's state in this step: a conversation restore, park or checkpoint clears the remote drafter (the chain
   starts fresh), with one line the first time; no stale drafter state may be used.
3. CPU tests for the new link messages (mock worker); both engines built; `check_off_is_vanilla.py` 11 of 11.
4. Tokens, greedy, quick suite's chat and agent prompts with `--think`: drafter on the 4070 against drafter on the
   R9700, each in serial and in c3, within the near-tie tolerance of `.ai/RC.md`. (The drafts change which windows are
   verified, not which tokens the model picks; the slot counts differ by the drafter's freed VRAM, so say which.)
5. Measure 1+1 at 16 GB as in report 0143: three untraced fresh starts each, alternating, of c3 with the drafter on the
   R9700 and c3 with it on the 4070; one traced start each, plus one traced serial start with the drafter on the 4070.

## Hardware Test Budget
60 minutes of GPU runs (builds not counted).

## Completion Criteria
- The remote drafter built and checked as in tasks 3 and 4, and the measurements of task 5, or the point where it
  stopped and why.

## Reporting
- The design as built: messages, shared slots, call sites forwarded, what the front loads; the fallback.
- Tests; tokens (both modes); the 4070's VRAM with the drafter and the R9700's freed VRAM and expert slots.
- Quick bench per mode: median and range of the three untraced starts (4K / 16K / 32K prompt, chat and agent decode),
  4070-drafter against R9700-drafter in percent, with whether the ranges are apart; also against report 0143's serial.
- Traced split timing per window: CUDA graph kept / undone, the chain's time on the 4070, HIP graph, HIP wait, link
  calls (the rows and the chain), decode wall time, tokens per window, ms per token.
- Non-finite events, window failures and pauses.
