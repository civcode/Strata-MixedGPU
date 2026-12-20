# Concept: a faster 1+1 (one NVIDIA card, one AMD card)

Status: concept (Chat AI with the Human User, 2026-12-20; rewritten after reports 0133 to 0140, replacing
`PIPELINE_1PLUS1.md`; option A chosen by the Human User, 2026-12-20). Measured numbers name their report; "estimate" marks the rest.

## Goal

**Higher tok/s** (decode and prompt reading) from an RTX 4070 Ti SUPER and an R9700 together than from either card
alone, through **real parallelism**: both cards working at the same time on the same request's tokens.

**Principle: parallel work is never slower than serial.** Where it is, the implementation adds a cost; the cost is
removed, not worked around.

**The limit of a layer split.** Today the 4070 holds layers 0-14 and the R9700 layers 15-47. Token n+1 needs token
n, and token n exists only when the last layer has run, so for one conversation the cards can only take turns. The
4070 can work ahead only by guessing the next window (vanilla's `--pipeline-windows`). Prompt reading is different:
the tokens are known, and the 4070 already reads chunk k+1 while the R9700 reads chunk k (report 0078).

## What we know (measured)

**The fair comparison** (identical speculation settings, `.ai/runs/fair-4070-vs-1plus1-16gb.md`; 1+1 at a simulated
16 GB, 15 front layers, front threads on the SMT siblings):

| | 4070 alone | 1+1 at 16 GB |
| --- | --- | --- |
| Prompt 4K / 16K / 32K, tok/s | 664 / 2,199 / 2,215 (0133) | 1,660 / 2,669 / 3,093 (0135) |
| pi effective 35/65, tok/s | 112.4 (0133) | 105.8 (0135, one session): about -6% |
| Expert uses from VRAM (pi) | 82% (0133) | 93% (0133) |
| Resident KV | 32,768 | 4,096 (the 16 GB host has no room for more, 0134) |
| GPU + CPU energy per token | about 3.2 J (estimate) | 4.6 J (0135) |

**A serial 1+1 window** (one traced quick run each, `--think`, reports 0139 and 0140), ms:

| 4070, layers 0-14 | R9700, layers 15-47 + head | Drafter (on the R9700) | Commit | Rest | Total | Tokens / window |
| --- | --- | --- | --- | --- | --- | --- |
| 3.6-4.7 | 12.4-16.7 | 2.5-2.8 (MTP 4), 1.1 (MTP 2) | about 0.1 | 1.4-2.3 | 19-26 | 1.7-2.7 |

- **The R9700's CPU misses are the largest single cost.** With all its experts in VRAM its 33 layers would take about
  10 ms (report 0075: 0.30 ms per layer); at 16 GB they take 12.4-16.7 ms, so the misses cost about 3-5 ms a window.
- **The 4070 idles about three quarters of each window** (utilisation about 27%).
- **The CPU favours the 4070 alone.** It sends 18% of its expert uses to the CPU, 1+1 7%. With the CPU pool cut to
  4 workers (about a 6-core CPU), chat decode fell 22% on the 4070 alone and 1% on 1+1 (report 0137, one run each).
  On a mid-range CPU, 1+1 would be about even in agent work and clearly ahead in chat.
- **Fixed on the way:** both processes used to pin their main thread and CPU pool to the same logical CPUs; with 17
  front layers that cost 20% (reports 0134-0136). The front stage now uses the SMT siblings by default, in both modes.
- **Quick-bench decode numbers of pipelined configs before report 0139 were serial decode:** without `--think` the
  model card's `presence_penalty 1.5` makes vanilla decode serially (report 0138). Development runs use `--think`.

## The way: the 4070 as pipeline stage 0 (option A, chosen)

Vanilla's own multi-card decode, carried across the process boundary: while the R9700 (stage 1) verifies window K, the
4070 (stage 0) computes window K+1, with the draft layer on the 4070 (vanilla puts it on the first card for exactly
this: its chain then no longer shares the last card with the window). Prompt reading keeps the read-ahead that already
overlaps the cards.

| | RTX 4070 Ti SUPER (front process, CUDA) | R9700 (host process, HIP) |
| --- | --- | --- |
| Pipeline stage | stage 0 | stage 1 |
| Layers | 0-14, all their experts (7,680) | 15-47 and the head, one undivided stage and expert cache |
| Drafter | the MTP draft layer with the CJK subset head | none |
| Guessed work | the next window and its drafts | none: only confirmed windows |
| Prompt reading | chunk k+1 while the R9700 reads chunk k, full chunks | full chunks (`auto:16384`) |

**Why it does not exist yet:** vanilla's pipeline loop pipelines the stages of its own process. The 4070 runs in the
front process, attached to the host's first stage, so with one R9700 the host has one stage of its own and the loop
finds nothing to pipeline. Report 0100 worked around that with a two-layer stage carved off the R9700; that is not
parallelism, and it costs by itself (768-token prompt chunks: 16K / 32K prompts -40 / -52%; a split cache; decode -11
to -13% without guessing; reports 0138-0139).

**What to expect (estimate):** window K+1 is a guess in vanilla too (the whole window accepted). Vanilla's pipeline on
the two R9700s is worth 8.8% overall and 13.3% in tool calls against serial (report 0129). In 1+1 the 4070 holds 15
of 48 layers, so less can overlap; with the drafter moved to the 4070 too, about +5 to +10% decode. With the drafter
off the R9700 its about 1 GB goes to expert slots (report 0141, part 1, measures what that is worth). Guess rates
measured in 0100's layout: 27-32% right with MTP 4, 50-61% with MTP 2 (reports 0139, 0140).

## Steps

Every engine change inside `#if defined(STRATA_MIXED_SPLIT)`; vanilla's pipeline loop, verifier and drafter reused
wherever possible; no new config structures. Drafter placement uses vanilla's existing switch, `STRATA_MTP_STAGE0`:
in a mixed split, "the first card" is the front stage.

| Step | What | Tier | Proves |
| --- | --- | --- | --- |
| 1 | **The drafter on the front stage, serial mode first.** The front process loads the draft layer and the subset head; the link carries the final hidden rows and the draft chain; the drafter's state is part of every session operation (reset, snapshot / restore of a checkpoint, park / unpark: today the front parks "without the draft layer"); the host no longer loads it. | 1 | the same tokens as today's serial 1+1 (greedy); not slower; the R9700's freed VRAM shows as more expert slots |
| 2 | **The 4070 as pipeline stage 0.** Vanilla's two-stage pipeline with stage 0 remote and stage 1 the host's one local stage: the guessed window runs only on the front; the host runs only confirmed windows; the undo restores the front's snapshot. 0100's two-layer stage is not used. | 1 | the serial loop's tokens (up to CPU rounding, as vanilla); with `STRATA_PIPELINE_FORCE_MISS=1` (every guess wrong) not slower than serial |
| 3 | **Prompt path in the pipelined mode** = the serial mode's read-ahead with full chunks. | 1 | prompt tok/s at 4K-128K not below serial |
| 4 | **Benchmark:** quick bench with `--think`, serial against pipelined, 1+1 at 16 and 32 GB, MTP 2 / 3 / 4, with `--sysprobe` and the split timing. | 2 | pipelined >= serial at every prompt length and in chat and agent decode; the gain |
| 5 | Setup: `--pipeline-windows 2` and the drafter on the front for one AMD card, if step 4 shows it. | 1 | setup tests |

Steps 1 to 3 each end in a build with the token checks and `check_off_is_vanilla.py`. Every development iteration
uses the quick bench with `--think`, the split timing and the system probe (`.ai/PROJECT.md`); agent runs only on the
Human User's request.

## Open points (read in the source before step 1)

- Vanilla's pipeline loop treats the first stage as the loop's own local objects (`.ai/SEAM.md`). Step 2 needs its
  pipelined path with the front as stage 0 and the local stage as stage 1: how many places assume two local stages
  (`ver_b`, the parity hand-off slots of report 0077, `pl_launch` / `pl_commit_async`, the undo)?
- How vanilla's mtp_first copies the last stage's rows to the first card's drafter: the same rows have to cross the
  link. Whether the subset head file (`draft_vocab.bin`) is all the front needs besides the draft layer.
- The drafter's KV and the conversation cache: where the draft layer's state is parked and checkpointed today.
- VRAM on the 4070 at 16 GB with 15 front layers: about 1,700 MiB free; drafter about 850-1,100 MiB plus the pipeline
  buffers (`kPipeWindowMib` 160 + `kPipeSnapMib` 96). A 16th front layer and the drafter do not fit together.
- Requests that decode serially in vanilla (repetition penalties, coupled draft sampling) stay serial here too; with
  thinking off the model card's `presence_penalty 1.5` is such a case (report 0138).
- 1+2: the same layout (front = stage 0 with the drafter, the two R9700s after it) may apply later.

## Not pursued

- **The all-cards split** (vanilla's `strata-split`, every card a slice of every layer): a separate engine for a narrow
  set of machines, not vanilla's default path; on AMD with IQ3 sets vanilla itself keeps the layer split. Dropped
  (the Human User, 2026-12-20).
- **Several requests at once** raise combined tok/s, not a single request's.
