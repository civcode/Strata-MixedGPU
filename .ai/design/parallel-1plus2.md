# Notes: parallelism in 1+2 (one NVIDIA card, two R9700s), for later

Chat AI with the Human User, 2026-12-21. Parked while the work focuses on 1+1 (`.ai/FASTER_1PLUS1.md`,
`.ai/ROADMAP_1PLUS1.md`). Measured numbers name their source; everything else is read from the code or reasoned, and
says so. Nothing here is built.

## Today's 1+2 layout

```
front process (CUDA)          host process (HIP)
4070: layers 0-14     ──>     R9700a: layers 15-30 (vanilla's stage 0, the 4070 attached to it)
                              R9700b: layers 31-47, head, drafter by default with STAGE0=0 (vanilla's stage 1)
```

The 4070 is not a pipeline stage of its own: it rides on the host's stage 0 (report 0077). c3 (reports 0142-0144, the
4070 as stage 0 of the pipelined loop) covers one AMD card only.

## 1. Prompt reading: 1+2 slower than 2x R9700

**Measured:** 32K prompt 4,333 tok/s (1+2) against 5,497 (2x R9700), about -21% (the Human User's benchmarks,
2026-12-17, thinking off). Report 0119: 1+2 against 2x R9700, prompt -5 to -16%. Both use 8K chunks (vanilla's default
for gfx12 splits; report 0102: larger chunks were slower for 1+2).

**What should happen (read from the code and vanilla's docs):** two mechanisms stack into a three-deep chunk flow:
- vanilla's flow between its stages: while R9700b reads chunk k, R9700a reads chunk k+1 (`docs/MULTI_GPU.md`);
- our read-ahead (report 0078): while R9700a reads chunk k+1, the 4070 reads chunk k+2 into the second of its two
  hand-off buffers.

```
4070:    k+2
R9700a:  k+1
R9700b:  k
```

**A pipeline model says 1+2 should be faster, not slower.** s stages reading n chunks take about (n + s - 1) steps of
the slowest stage's time for one chunk. 32K = 4 chunks of 8K:
- 2x R9700: 2 stages of 24 layers, 5 steps of a 24-layer step;
- 1+2: 3 stages of 15 / 16 / 17 + head layers, 6 steps; if a step lasts 17/24 of a 24-layer step, 6 x 0.71 = 4.3.
About 15% faster by layer count, against 21% slower measured.

**The Human User's clue:** in 1+1 the 4070 makes prompts faster than the R9700 alone (32K 3,527 against 3,085-3,490,
report 0103; +13 to +19% in 0119). So the 4070's 15 layers keep pace with an R9700 stage, and the loss in 1+2 comes from
**how the three stages are coupled**, not from the 4070.

**Suspects (from reading, not confirmed):**
1. **A blocking wait on the host's loop thread.** Report 0078's read-ahead: the host's chunk callback
   (`HeteroHost::prefill`) waits, blocking, for the 4070's rows of chunk c (`PfWait`), then starts the 4070 on c+1
   (`PfStart`) and hands chunk c to R9700a. 0078 chose a blocking wait over ready words ("a blocking PfWait does the
   same job"), which costs nothing with one AMD stage. With two, the same thread drives vanilla's flow between R9700a
   and R9700b: while it blocks on the 4070, R9700b may not get its next chunk, so a late 4070 holds up both R9700s.
2. **Checkpoints as barriers.** The read-ahead never reads past a position where a mid-prompt checkpoint is due
   (`hetero.pf_snapshot_due`, report 0078), so a long prompt drains the pipeline at each checkpoint.
3. **The hand-off per chunk** (the 4070's rows through host memory to R9700a), if not overlapped with computing.
4. **R9700b's slot at PCIe gen4 x8** (the Human User, 2026-12-17): hits 2x R9700 too, but 1+2 moves more data.

**Next step when the topic returns:** a timeline, not a total. Per chunk and per card the start, the end and every
wait, for a 32K prompt in 1+2 and in 2x R9700 (guarded log lines if the engine has none). It shows whether three chunks
are really in flight, which stage is slowest, and where the gaps are. If suspect 1 holds, the fix is what vanilla does
between its own stages: R9700a waits for the 4070's rows on the GPU through a ready word, and the host thread keeps
feeding R9700b. Also worth measuring then: `--prefill-pipe` (more, smaller chunks shorten the fill and drain; report
0078 saw +28% on 5K prompts) and `STRATA_SPLIT_CHUNK16K=1`.

## 2. Decode: the drafter on the 4070, and a third window

- **Two windows already reach all three cards.** Vanilla caps `--pipeline-windows` at 2 (the option is clamped to 0-2;
  buffers, verifiers, snapshots and ready words alternate by parity). A guessed window may advance through every stage
  but the last before the current window's verdict (`B.fr < pl_nf`, `generate.cpp`): in 1+2 the guessed window B can
  run on the 4070 and R9700a while A is verified on R9700b.
- **The drafter on the 4070 in 1+2** (as `STRATA_MTP_STAGE0=1` does for 1+1 since report 0144) needs the c3 treatment
  for two AMD cards first: the 4070 as a pipeline stage of its own, R9700a and R9700b after it. Today 1+2 decodes best
  with the drafter on the last card (`STRATA_MTP_STAGE0=0`, reports 0095, 0129).
- **A third window** would be a guess on a guess: right only when both guesses are. With MTP 4 about 30% of guesses are
  right (reports 0139, 0142), so about 9% for a third window; with MTP 2 about 50-60%, so about 25-35%. In 1+2 a guessed
  window also runs on a real R9700 (stage 1), so wrong deeper guesses cost R9700 time. It would also need a third set
  of everything that alternates by parity, in vanilla's loop and in the link. **Worth a look only if the guess rate
  turns out high (around 60% or more).**

## 3. Order when the topic returns

1. The prompt timeline (section 1), and the fix if the blocking wait is the cause.
2. c3 for two AMD cards with the drafter on the 4070, once 1+1's pipeline is settled.
3. A third window only with a high guess rate.
