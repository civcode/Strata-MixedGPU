# Architecture: a pipelined 1+1 (one NVIDIA card, one AMD card)

Status: concept, nothing built (Chat AI with the Human User, 2026-12-20; replaces `PIPELINE_1PLUS1.md`). Measured
numbers name their report; "estimate" marks the rest; "unverified" marks what is read from the source but not run.

## 1. Goal and principle

**Higher tok/s** from an RTX 4070 Ti SUPER and an R9700 together than from either card alone, through both cards
working at the same time.

**Principle: parallel work is never slower than serial.** Where it is, the implementation adds a cost; the cost is
removed, not worked around.

**Approach:** vanilla's own multi-card decode, the pipelined layer split (`--pipeline-windows`), carried across the
process boundary: the 4070 is pipeline stage 0, the R9700 stage 1. While the R9700 verifies window K, the 4070
computes window K+1. Prompt reading already overlaps the two cards and stays as it is.

## 2. Today's 1+1 (serial mode, `--pipeline-windows 0`)

```
host process (HIP, R9700)                          front process (CUDA, 4070)
server loop, sampling, lookup drafts
window K: tokens ─────── link: Run ──────────────> layers 0-14 (all 7,680 experts in VRAM)
          wait on ready word <── hand-off rows ─── (shared page-locked memory)
          layers 15-47, head (5,947 expert slots at 16 GB; misses on the CPU pool)
          verdict, commit ────── link: Commit ───> commit
          MTP drafter chain (on the R9700) -> drafts for window K+1
window K+1 ...
```

The cards take turns. One window at 16 GB, serial, traced quick bench with `--think` (reports 0139, 0140), ms:

| 4070, layers 0-14 | R9700, layers 15-47 + head | Drafter (R9700) | Commit | Rest | Total | Tokens / window |
| --- | --- | --- | --- | --- | --- | --- |
| 3.6-4.7 | 12.4-16.7 | 2.5-2.8 (MTP 4), 1.1 (MTP 2) | about 0.1 | 1.4-2.3 | 19-26 | 1.7-2.7 |

- The 4070 idles about three quarters of each window (utilisation about 27%).
- More expert room on the R9700 does not help in the range we can reach: 1,000 MiB more (+559 slots, 6,506 against
  5,947) left decode unchanged (report 0141, two starts each).
- **Prompts already overlap:** the 4070 reads chunk k+1 while the R9700 reads chunk k, 16K chunks (report 0078):
  16K / 32K prompts 2,669 / 3,093 tok/s against 2,199 / 2,215 for the 4070 alone (reports 0133, 0135).
- **Threads:** the front stage runs on the SMT siblings of the host's CPUs (main thread CPU 16, pool 17-31; reports
  0135, 0136). Both processes spin while they wait; on shared CPUs that cost up to 20%.

## 3. Target architecture (pipelined mode, `--pipeline-windows 2`)

| | 4070 (front process, CUDA) | R9700 (host process, HIP) |
| --- | --- | --- |
| Pipeline stage | **stage 0** | **stage 1** |
| Layers | 0-14, all their experts | 15-47 and the head, one undivided stage and expert cache |
| Drafter | **the MTP draft layer with the CJK subset head** | none |
| Work | confirmed windows, the guessed next window, the draft chain | confirmed windows only |
| Prompt reading | chunk k+1 while the R9700 reads chunk k, full chunks | full chunks (`auto:16384`) |
| Server loop, sampling, lookup drafts, verdict | - | yes |

**Windows, pipelined:**

```
time ─────────────────────────────────────────────────────────────────────────────>
4070:   [K: 0-14] [chain] [K+1 guessed: 0-14] [chain] [K+2 guessed: 0-14] ...
R9700:            [K: 15-47 + head, verdict] [K+1: 15-47 + head, verdict] ...
          guess right: K+1's rows are already in the hand-off buffer when the R9700 is free
          guess wrong: the 4070 restores its snapshot and runs the real K+1, as serial would
```

- **The guess** is vanilla's: window K accepted whole, its bonus token the one the draft layer predicts. A guessed
  window is launched only when its estimated chance reaches vanilla's threshold (0.2).
- **A wrong guess costs no R9700 time:** the R9700 only runs a window after its verdict. The 4070's guessed window
  (about 4 ms) ends well before the R9700's verdict (about 12-17 ms), so nobody waits for it; on a wrong guess the 4070
  restores its recurrent-state snapshot and runs the real window, which is what serial costs anyway.
- **The drafter on the 4070** is what makes the overlap pay: its chain (1.1-2.8 ms a window) then runs on the 4070
  while the R9700 still verifies, instead of on the R9700, the slower stage. Vanilla places it the same way for a
  pipelined split (mtp_first: "its chain no longer shares the last card with the window"). The VRAM it frees on the
  R9700 is not the reason (report 0141).

**What crosses the link per window** (beyond today's Run / Commit and the hand-off rows):

| Direction | What | Size |
| --- | --- | --- |
| R9700 -> 4070 | the final hidden rows of the accepted tokens (the drafter's input; vanilla's mtp_first copies the last stage's rows to the first card the same way) | hc x n_embd = 10,240 values a row |
| R9700 -> 4070 | the window's tokens after the host merged lookup drafts | a few token ids |
| 4070 -> R9700 | the draft chain: token ids and their probabilities (for the guess threshold) | a few values a draft |
| both | guessed-window launch, commit, undo (`PlRun`, `PlCommit`, `PlUndo`: link protocol 3, report 0077) | messages |

**VRAM on the 4070 at 16 GB, 15 front layers, vision on the CPU** (report 0133): 14,365 MiB in use, 16,076 MiB usable
(300 MiB reserve); + draft layer and subset head about 1,013-1,278 MiB, + pipeline buffers 256 MiB (`kPipeWindowMib`
160, `kPipeSnapMib` 96): about 15,634-15,899 MiB, 177-442 MiB left. Tight but fits; a 16th front layer does not fit
beside the drafter.

## 4. What exists, what is new

**Exists (report 0077, `.ai/DIVERGENCE.md`):** the front stage serves pipelined calls: `PlRun`, `PlCommit`, `PlUndo`;
one verifier per window parity; a GDN snapshot of its recurrent state at every `PlRun`, restored by the undo; a hand-off
buffer and ready word per parity in the shared region; the asynchronous front window (answers once launched). Thread
placement for both modes. Exactness: the pipelined loop's tokens equal the serial loop's (report 0077).

**New:**

1. **The front stage as stage 0 on its own.** Today the front is attached to the host's first local stage, and
   vanilla's pipeline loop pipelines local stages; with one R9700 the host has one, so report 0100 carved a two-layer
   stage (15-16) off the R9700. That costs by itself: 768-token prompt chunks (16K / 32K prompts -40 / -52%), a split
   expert cache, decode -11 to -13% without any guessing (reports 0138, 0139). Two ways to remove it, chosen after
   reading the loop (unverified):
   - **a. A zero-layer stage 0:** the carved stage keeps no layers of its own and is only the front stage's proxy on
     the host (its verifiers, its hand-off). Least change to vanilla's loop, if a stage may be empty (vanilla's split
     today requires each later stage to start at layer 2 or later and after the previous one).
   - **b. The loop's stage 0 is the front stage:** the pipelined loop takes the front calls as stage 0 directly and
     the host's one local stage as stage 1. More change inside the loop, no proxy.
2. **The drafter in the front process:** load the draft layer and subset head on the 4070, run the chain there, receive
   the final rows, send the chain back; the drafter's state (its KV window, `--mtp-window`) in every session
   operation: reset, checkpoint save / restore, park / unpark (today the front parks "without the draft layer"). The
   host stops loading it. Placement through vanilla's switch `STRATA_MTP_STAGE0` (in a mixed split the first card is the
   front stage).
3. **Prompt path in pipelined mode** = the serial mode's read-ahead with full chunks: no chunk loan from a small stage.

Every engine change inside `#if defined(STRATA_MIXED_SPLIT)`; vanilla's loop, verifier and drafter reused; no new
config structures; `check_off_is_vanilla.py` 11 of 11 after each step.

## 5. Behaviour at the edges

- **Requests vanilla decodes serially** (repetition penalties, coupled draft sampling) stay serial. With thinking off,
  the model card's `presence_penalty 1.5` is such a case (report 0138); thinking on is not.
- **Cancel, park, restore, checkpoints:** a guessed window in flight is dropped before any session operation (as the
  front's `Abandon` does today); the drafter's state follows the session.
- **Non-finite logits, window limit, driver pauses:** unchanged paths (#879 retry, `STRATA_WINDOW_WAIT_MS`).
- **A front stage that cannot hold the drafter** (VRAM): the drafter stays on the R9700 and the pipeline runs without
  it on the first card (vanilla's own fallback for mtp_first), said in one line.

## 6. Expected effect (estimate)

- Vanilla's pipeline on the two R9700s is worth 8.8% overall and 13.3% in tool calls against serial (report 0129),
  with the same guess.
- In 1+1 the 4070 holds 15 of 48 layers, so less overlaps; with the drafter's chain moved into the overlap too, about
  **+5 to +10%** decode at 16 GB.
- Guess rates measured in 0100's layout: 27-32% right with MTP 4, 50-61% with MTP 2, which carries fewer tokens a
  window (reports 0139, 0140). Step 4 measures MTP 2, 3 and 4.
- Prompts: unchanged against serial (already overlapped).

## 7. Steps

The detailed roadmap with milestones, gates and risks: `.ai/ROADMAP_1PLUS1.md`.

| Step | What | Tier | Done when |
| --- | --- | --- | --- |
| 0 | Read the pipeline loop and mtp_first: 1a or 1b, what the drafter needs on the front, where its state is saved. A written plan, no code. | 1 | the plan |
| 1 | **The drafter on the front stage, serial mode.** | 1 | the same tokens as today's serial 1+1 (greedy); not slower |
| 2 | **The front stage as pipeline stage 0** (1a or 1b). | 1 | the serial loop's tokens (up to CPU rounding, as vanilla); with `STRATA_PIPELINE_FORCE_MISS=1` (every guess wrong) not slower than serial |
| 3 | **Prompt path in pipelined mode** with full chunks. | 1 | prompt tok/s at 4K-128K not below serial |
| 4 | **Benchmark:** quick bench with `--think`, serial against pipelined, 1+1 at 16 and 32 GB, MTP 2 / 3 / 4, with the split timing, the pipeline trace and `--sysprobe`. | 2 | pipelined >= serial at every prompt length and in chat and agent decode; the gain |
| 5 | Setup: `--pipeline-windows 2` and the drafter on the front for one AMD card, if step 4 shows it. | 1 | setup tests |

Development iterations use the quick bench with `--think`, the split timing and the system probe (`.ai/PROJECT.md`);
agent runs only on the Human User's request.

## 8. Later

- **1+2:** the same layout, the front with the drafter as stage 0 and the two R9700s after it. Findings and open
  questions for 1+2 (its prompt reading slower than 2x R9700, a third window): `.ai/design/parallel-1plus2.md`.

## 9. Not pursued

- **The all-cards split** (vanilla's `strata-split`, every card a slice of every layer): a separate engine for a narrow
  set of machines, not vanilla's default path; it also refuses this model on two R9700s (its experts are IQ2_XS /
  IQ2_XXS, which it does not read, and they would not fit; report 0141). Dropped (the Human User, 2026-12-20).
- **Report 0100's carved two-layer stage:** not parallelism; replaced by item 1 of section 4.
- **Several requests at once:** raises combined tok/s, not a single request's.
