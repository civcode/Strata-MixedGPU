# Concept: a faster 1+1 (one NVIDIA card, one AMD card)

Status: concept (Chat AI with the Human User, 2026-12-20; rewritten after reports 0133 to 0140, replacing
`PIPELINE_1PLUS1.md`). Measured numbers name their report; "estimate" marks the rest.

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

## Options

### A. Layer pipeline with guessing (`--pipeline-windows`): measured, shelved

- With one AMD card the engine uses report 0100's layout: a two-layer stage (15-16) carved off the R9700 so that
  vanilla's loop sees two local stages. That layout costs by itself: 768-token prompt chunks (16K / 32K prompts -40 /
  -52%), a split expert cache, decode -11 to -13% even without guessing (reports 0138, 0139).
- The guesses: vanilla guesses the whole window accepted. Wrong in 68-73% of guessed windows with MTP 4, 39-50% with
  MTP 2, which carries fewer tokens per window (reports 0139, 0140).
- A clean version (the 4070 as a pipeline stage of its own, no split on the R9700, guessed work only on the 4070)
  would remove the layout's costs, but at about half the guesses right it saves about half of the 4070's ~4 ms a
  window, and shorter drafts give up about as much. **Not pursued for decode.**

### B. The drafter on the 4070: small

- In serial mode the drafter stays on the critical path wherever it runs; on the 4070 it gains only its speed
  difference. Its real value: about 1 GB (835-1,100 MiB draft layer + 178 MiB subset head) freed on the R9700, about
  500 more expert slots (+9%), fewer misses. Room on the 4070: about 1,700 MiB free at 15 front layers.
- Cheap check before any code: the same quick run with the R9700 given about 1 GB more (host reserve 16550 -> about
  15550). If decode does not rise clearly, B is not worth its code (front process loads and runs the drafter; the link
  carries hidden rows and drafts; the drafter's state in every park, restore and checkpoint).

### C. Expert split: both cards on every layer (candidate for real parallelism)

- Each layer is mostly experts (512). The 4070 holds a share of every layer's experts, the R9700 the rest; per layer
  both compute their share **at the same time**, and the two partial sums are added. No guessing, both cards busy on
  every token, and together they hold more of each layer's experts.
- **Vanilla has this for cards of one make:** `strata-split` (`docs/SPLIT_ENGINE.md`, from sFNX). The cards exchange
  the layer sums through page-locked host memory with ordinary loads and stores, no peer access, the same mechanism
  our hand-off uses. Measured by vanilla on 2x RTX A6000 against the layer split: code edit 195 -> 377-394 tok/s,
  prose 93 -> 139-146, agent loop 112-119 -> 165. Same sources build for CUDA and HIP.
- **What stands between it and 1+1:**
  - **Fit:** it needs all routed experts in the cards' VRAM. IQ3_XXS's experts are about 40.9 GB (the arena, report
    0118). 1+1 at 16 GB (about 32 GB together) cannot hold them; 1+1 at 32 GB (about 48 GB) is tight; 1+2 (about 80
    GB) fits. A mixed version for 1+1 at 16 GB would need CPU misses inside the split, which `strata-split` does not
    have.
  - **Two makes, two processes:** one CUDA process and one HIP process, a sum exchange in every layer (48 a window),
    across the process boundary. Its cost decides everything; on one make, vanilla's measurements show it is
    affordable.
  - **Uneven shares:** the cards differ in speed and memory; `strata-split` assumes identical cards.
  - **Context:** `strata-split` runs up to 131,072; on AMD with i-quant files (IQ3) its tiles are a first, untuned
    version.
- **Estimate:** if the exchange costs about 10-20 us, 48 exchanges cost about 1-2 ms a window, against the 3-5 ms of
  misses and the 4070's idle three quarters.

### D. Several conversations at once

The 4070 runs one request's window while the R9700 runs another's: real parallelism without guessing, but it raises
only the combined tok/s of several requests, not a single request's. Not the goal here.

## Next steps

| Step | What | Tier |
| --- | --- | --- |
| 1 | **B's cheap check:** 1+1 at 16 GB with about 1 GB more host room, quick bench `--think`, against the same config at 16550. | 2 |
| 2 | **Read `strata-split`** (`src/split`, `docs/SPLIT_ENGINE.md`): how a layer is shared, how and how often sums are exchanged, what a card's share needs (weights, KV, drafter), whether shares can be uneven and whether misses could be computed on the CPU. A written summary, no code. | 1 |
| 3 | **Sync probe:** a small CUDA program and a small HIP program that pass a flag and a 2,560-float row back and forth through one shared page-locked mapping (as `shared_region.hpp`), many times; the round-trip time on this machine. | 1 build, 2 run |
| 4 | **Baseline on one make:** `--split-engine on` on the two R9700s with a file that fits, against their layer split, quick bench `--think`: what the expert split gives on this host. | 2 |
| 5 | Decide on C (1+1 at 32 GB or 1+2 first, where the experts fit) with steps 2-4 in hand. | - |

Every development iteration uses the quick bench with `--think`, the split timing and the system probe
(`.ai/PROJECT.md`); agent runs only on the Human User's request.

## Open questions

- Is 1+1 at 16 GB the target of C at all, or 1+1 at 32 GB and 1+2, where the experts fit?
- Does the sum exchange of `strata-split` per layer need the whole hidden state or only the experts' partial sums, and
  how often per window (once per layer, or per expert phase)?
- Can the MTP drafter and the head stay on one card in an expert split (as `strata-split` does), and what crosses for
  them?
- Prompt reading in C: `strata-split` reads prompts on all cards at once (vanilla: 8K / 32K / 114K first token 4.6 /
  14.8 / 37.2 s -> 2.50 / 9.4 / 34.0 s on 2x A6000); our read-ahead already overlaps the cards.
