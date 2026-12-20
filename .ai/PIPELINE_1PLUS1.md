# Concept: a pipelined 1+1 (one NVIDIA card, one AMD card)

Status: concept (Chat AI with the Human User, 2026-12-20). Nothing here is built or measured. Numbers marked
"estimate" are derived from earlier reports, not measured for this layout.

## Why

1+1 at a simulated 16 GB reads prompts 44% faster than the RTX 4070 Ti SUPER alone, but loses about 12% on agent work
(report 0133). The two cards take turns: in every verify window the 4070 runs layers 0-14 and then idles while the
R9700 runs layers 15-47, the head and the drafter (4070 utilisation about 27%). A serial layer split cannot be faster
than the sum of its parts, and the R9700 is slower per layer than the 4070 (report 0075: 0.30 against 0.22 ms).
More experts in VRAM (hit rate 0.93 against 0.82) do not make up for it.

The first pipelined 1+1 (report 0100) gained on code (+12 to +20%) and lost on prose (-10%) and prompts (-32%).
**Principle of this concept: parallel work must never be slower than serial.** Where it is, the implementation adds
a cost, and the cost is removed, not worked around.

## What report 0100 built, and why it loses

- **Layout:** the front stage cannot be a pipeline stage of its own; it is attached to the host's first stage. To get
  two stages, 0100 split a two-layer stage 0 (layers 15-16) off the R9700, and stage 1 (17-47) runs on the same card.
- **The drafter shares the bottleneck card.** With the pipeline on, vanilla puts the draft layer on the first stage's
  card, "its chain no longer shares the last card with the window" (`generate.cpp`, mtp_first, 0.1.44). In 0100 the
  first stage is on the R9700, so the chain does share it: the case vanilla's own comment calls a loss.
- **Guessed work lands on the R9700.** The small stage 0 runs the guessed next window on the card that is the
  bottleneck. A wrong guess costs real GPU time there, and prose has more wrong guesses.
- **Smaller caches:** two stages on one card hold 1,024 + 13,584 expert slots against 14,903 serial.
- **Prompts in 1,024-token chunks:** the small stage could lend memory only for 1,024-token chunks. The serial
  mode's read-ahead (report 0078: the 4070 reads chunk k+1 while the R9700 reads chunk k) with 16K chunks was lost.

## Target layout

| | RTX 4070 Ti SUPER (front process, CUDA) | R9700 (host process, HIP) |
| --- | --- | --- |
| Pipeline stage | **stage 0** | **stage 1** |
| Layers | 0-14, all their experts (7,680) | 15-47, one undivided stage, one expert cache |
| Drafter | **the MTP draft layer with the CJK subset head** | none |
| Head, sampling, lookup drafts, server loop | - | yes (unchanged) |
| Guessed work | yes: the next window, and its drafts | **never**: only confirmed windows |
| Prompt reading | chunk k+1 while the host reads chunk k (0078's read-ahead), full chunks | full chunks (`auto:16384`) |

What changes for each part:

1. **The 4070 is a pipeline stage of its own.** While the R9700 verifies window K, the 4070 computes the guessed
   window K+1 (vanilla's guess: K accepted whole, its bonus token the one the draft layer predicts). The R9700 starts
   K+1 only after K's verdict. Guess right: its input from the 4070 is already in the hand-off buffer. Guess wrong:
   the 4070 restores its recurrent-state snapshot and computes the real K+1, which is what serial costs anyway.
   Timing (estimate, from report 0075's per-layer times): the 4070's part (about 3.3 ms, plus the drafter) ends well
   before the R9700's verdict (about 10 ms), so nobody waits for a wrong guess.
2. **The drafter on the 4070.** This follows vanilla's own rule for a pipelined split (draft layer on the first card).
   It moves about 1.6-2 ms per window (report 0075) off the R9700, and the R9700 gains the drafter's VRAM (835-1,100
   MiB in the logs) for expert slots or resident KV. What crosses the link per window: the R9700's final hidden rows
   for the accepted tokens (about 10 KB per row) to the 4070, the draft chain back (token IDs). Lookup drafts stay on
   the host; the host merges them with the MTP chain as today, and the window's tokens go to the 4070.
3. **No stage split on the R9700.** One stage, one cache, one prompt path with full chunk loans. The c2b layout of
   report 0100 (`split_at.push_back(front_lb + 2)`) is not used for this mode.
4. **Prompts as in serial mode.** The pipelined mode keeps the serial mode's read-ahead and chunk sizes. Prompt
   reading can then not be slower than serial.

VRAM on the 4070 at 16 GB (report 0133: 14,365 MiB in use, 300 MiB reserve, vision on the CPU): about 1,700 MiB free;
drafter about 850-1,100 MiB, pipeline buffers 256 MiB (`kPipeWindowMib` 160 + `kPipeSnapMib` 96); about 350-600 MiB
left. A 16th front layer and the drafter do not fit together; this concept takes the drafter.

## Expected effect (estimate, to be replaced by measurements)

- Serial 1+1 per window today: 4070 about 3.3 ms, R9700 about 10 ms + head + drafter 1.6-2 ms + commit 0.7 ms + gaps.
- Pipelined with this layout: the slow stage is the R9700 without the drafter; the 4070's part runs in its shadow.
  With every guess right, a window takes about the R9700's part alone. With wrong guesses, that window costs about
  as much as serial.
- So the gain scales with the share of right guesses and lies between about 0 (no right guess) and the 4070's part
  plus the drafter (about 5 ms of 17, if every guess is right). Plus whatever the freed VRAM on the R9700 brings.

## Measured (reports 0138, 0139: one traced quick run each, `--think`)

- Serial 1+1 window: front 4.1-4.4 ms, R9700 14.2-14.9 ms, drafter 2.5-2.7 ms (on the R9700), commit 0.1 ms, rest
  1.4-2.3 ms; 22.8-23.4 ms in all; 2.2-2.3 tokens per window.
- Report 0100's pipelined layout: 68-73% of the speculative windows were wrong (vanilla guesses the whole window
  accepted; with `mtp_max 4` that holds in about 3 of 10 windows). Decode -11 to -13% against serial (15 workers),
  prompts at 16K / 32K -40 / -52% (768-token chunks).
- So the estimate above (every guess right) is far off: with about 30% right guesses a cheap-miss pipeline saves
  roughly 0.3 x the 4070's part per window, a few percent. The guess rate is the first lever (shorter drafts in
  pipelined mode, vanilla's launch threshold `STRATA_PIPELINE_THETA`); the drafter on the 4070 and the prompt chunks
  keep their value on their own.
- Report 0140, `--mtp-max-t 2`: wrong guesses 39-50%, but fewer tokens per window (1.6-1.8); 0100's pipeline still
  -10% against serial with 15 workers, about even with 4. In serial, MTP 2 costs about 4-10% per token against MTP 4.
  A cheap-miss pipeline at about 50% right guesses saves about half of the 4070's ~4 ms per window, while the shorter
  draft gives up about as much: the decode case for steps 2-3 is weak. In serial mode the drafter stays on the
  critical path wherever it runs; on the 4070 it would gain its speed difference and give the R9700 about 1 GB for
  experts (the R9700's layers take 12.4-14.9 ms against about 10 ms fully resident: misses are its largest cost).

## What we have to do

Every engine change inside `#if defined(STRATA_MIXED_SPLIT)`; vanilla's pipeline loop, verifier and drafter reused
wherever possible; no new config structures. Drafter placement uses vanilla's existing switch, `STRATA_MTP_STAGE0`:
in a mixed split, "the first card" is the front stage.

| Step | What | Tier | Proves |
| --- | --- | --- | --- |
| 0 | **Measure the present.** Serial and 0100-pipelined 1+1 at 16 GB with `STRATA_SPLIT_TIMING`, `STRATA_DECODE_TIMING` and the pipeline trace: per window the 4070's GPU time, hand-off, R9700 time (both of its stages), drafter, commit, gaps; guesses right and wrong per phase (thinking / tool calls); snapshot time; expert slots and resident KV per stage; drafter VRAM. No code change. | 2 | where the time goes; the estimates above |
| 1 | **Drafter on the front stage, serial mode first.** The front process loads the draft layer and the subset head; the link carries the final hidden rows and the draft chain; the drafter's state is part of every session operation (reset, snapshot / restore of a checkpoint, park / unpark: today the front parks "without the draft layer"); the host no longer loads it. | 1 | the same tokens as today's serial 1+1 (greedy); not slower; the host's freed VRAM shows as more slots or KV |
| 2 | **The 4070 as pipeline stage 0.** Vanilla's two-stage pipeline with stage 0 remote and stage 1 the host's one local stage: the guessed window runs only on the front; the host runs only confirmed windows; the undo restores the front's snapshot. The c2b two-layer stage is not used. | 1 | the serial loop's tokens (up to CPU rounding, as vanilla); with `STRATA_PIPELINE_FORCE_MISS=1` (every guess wrong) not slower than serial |
| 3 | **Prompt path in the pipelined mode** = the serial mode's read-ahead with full chunks. | 1 | prompt tok/s at 4K-128K not below serial |
| 4 | **Benchmark.** Quick bench, serial against pipelined, 1+1 at 16 and 32 GB, with `--sysprobe` and the split timing. Agent runs (pi) only when the Human User asks for them, once steps 1-3 have converged. | 2 | parallel >= serial at every prompt length and in chat and agent decode; the gain |
| 5 | Setup: `--pipeline-windows 2` and the drafter on the front for one AMD card, if step 4 shows it. | 1 | setup tests |

Steps 1 to 3 each end in a build with the token checks and `check_off_is_vanilla.py`; step 0 can run before the code
work starts and sets the targets.

Every development iteration is measured with the quick bench (fixed prompts, minutes), the split timing and the
system probe (`.ai/PROJECT.md`); agent runs come at the end, on the Human User's request.

## Open points for step 0 and step 1 (read in the source, confirm on the card)

- Vanilla's pipeline loop treats the first stage as the loop's own local objects (`.ai/SEAM.md`). In 1+1 the host has
  one local stage. Step 2 needs the loop's pipelined path with the front as stage 0 and the local stage as stage 1:
  how many places assume two local stages (`ver_b`, the parity hand-off slots of report 0077, `pl_launch` /
  `pl_commit_async`, the undo)?
- How vanilla's mtp_first copies the last stage's rows to the first card's drafter: the same rows have to cross the
  link. Whether the subset head file (`draft_vocab.bin`) is all the front needs besides the draft layer.
- The drafter's KV and the conversation cache: where the draft layer's state is parked and checkpointed today
  (`SNAPSHOT_VERIFY` reads `draft_kv` on the stage that holds it).
- Requests that decode serially in vanilla (repetition penalties, coupled draft sampling) stay serial here too.
- 1+2 is out of scope; the same layout (front = stage 0 with the drafter) may apply there later.
