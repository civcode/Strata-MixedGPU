# Handoff 0101

## Tier

1. The prompt-reading loss of the one-AMD pipelined layout comes from how the two stages on one card share its VRAM
and lend cache slots to the prompt path; the right fix (cache shares, lending, buffers, or the stage layout) can only be
judged by building and measuring on the cards.

## Objective

With one NVIDIA + one AMD card and `--pipeline-windows 2` (0100's layout), **prompt reading is as fast as the serial
path again**, while decode keeps 0100's overlap gain. Human User, 2026-12-10: fix this before comparing serial and
pipelined on a real agent session.

GPU runs are allowed. First rule (`.ai/PROJECT.md`): `HSA_ENABLE_SDMA=0` in every GPU process.

## Context

- Report 0100, one R9700, three runs each, tok/s:

  | | Prose prompt | Prose decode | Python decode | Counting decode | Suite decode |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | HIP-only | 896.7 | 84.6 | 117.9 | 135.7 | 114.8 |
  | MixedGPU serial (`--pipeline-windows 0`) | 1320.0 | 102.6 | 143.6 | 161.3 | 138.4 |
  | MixedGPU pipelined (0100's layout) | 897.4 | 91.9 | 160.6 | 193.5 | 146.3 |

- 0100's layout: stage 0 `[front_lb, front_lb + 2)` with **1,024 cache slots (1.34 GiB)**, stage 1 the rest with 13,584
  slots, both on device 0; stage 1 sizes its cache from free VRAM after stage 0's.
- **Likely cause (Chat AI, from the code):** `--prefill auto` takes "the largest chunk (up to 8192) whose buffers the
  expert cache can lend" (`Options::prefill_auto`; `g_lend_keep` slots stay behind), and with a split every stage
  lends. Stage 0's small cache limits the chunk to 1,024 tokens (report 0100: "the split's auto prompt chunk was 1,024
  tokens on one AMD card, limited by the small stage's cache loan"). The serial path's chunk is larger (record it). On
  one card the two stages' VRAM is one pool, so stage 0's small share is an artefact of the layout.
- Prose decode also lost 10% against serial. Find out whether that has the same root (stage 0's small cache, or the
  extra stage boundary on one card) or another; fix it if it falls inside the boundaries, report it otherwise.

## Tasks

1. Measure the chunk size and the per-stage lending of both paths (serial and pipelined) on the same prompt.
2. Fix the prompt path of the pipelined one-AMD layout. Candidates, in your judgement: stage 0's cache share sized for
   the loan the chunk needs (stage 1 correspondingly smaller); stage 0's prompt buffers on their own (vanilla's "own
   buffers" mode) instead of a loan; a different stage-0 size; the zero-layer stage 0 (c2a) if it removes the problem.
3. Measure, alternating, three runs each, the 0100 suite **plus a long prompt** (at least 16K tokens, as an agent sends
   them): HIP-only, MixedGPU serial, MixedGPU pipelined (fixed). Also record the expert-cache slots of every stage.
4. Correctness (greedy near-tie against HIP, one run with `STRATA_PIPELINE_FORCE_MISS`), a conversation restore, and a
   two-AMD start and chat, as in 0100.
5. Docs: `docs/MIXED_SPLIT.md` (Tuning, Limits), `.ai/DIVERGENCE.md`, `.ai/design/overlap-1plus1.md`.

## Constraints

- As in 0100: engine changes inside `#if defined(STRATA_MIXED_SPLIT)`, `check_off_is_vanilla.py` clean, setup only in
  its marked block. Your design decisions: the one-AMD layout's stage sizes, cache shares, lending and buffers. Report
  instead: changes to vanilla's pipelined loop or speculation logic, to the prompt path's general chunk planning for
  vanilla builds, new link messages, anything that ties the front stage to one NVIDIA card.
- Work on copies of the Human User's run files. Commit with the machine's git identity.

## Hardware Test Budget

Up to **120 minutes** of GPU time. Runs sequential.

## Completion Criteria

- Pipelined one-AMD prompt reading within 3% of the serial path on the 1,421-token prose prompt and on the long prompt
  (or a measured, explained reason why not, with the best value reached).
- Pipelined decode on the suite still faster than serial; prose decode no worse than serial, or the reason measured.
- Correctness, restore and two-AMD checks pass; CPU checks as in 0100; docs updated.

## Reporting

- The root cause, the fix, every engine change with its place, each design decision.
- The table above with a long-prompt column, ranges, and every stage's cache slots and chunk size.
