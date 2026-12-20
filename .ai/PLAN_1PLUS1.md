# Plan: a pipelined 1+1 (milestone M0 of `.ai/ROADMAP_1PLUS1.md`)

Chat AI, 2026-12-20, from reading the source at `d7fce074f` and the earlier design notes
`.ai/design/overlap-1plus1.md` (options c2a / c2b / c3, before report 0100) and `.ai/design/drafter-placement.md`
(option A, the drafter on the NVIDIA card, handoff 0095). Nothing here is built or run. Line numbers are those of
`d7fce074f`.

## 1. The pipeline: a zero-layer stage 0 (c2a)

**Vanilla's pipelined loop needs no change.** It runs when `pipe = o.pipeline_windows > 0 && n_stages >= 2 &&
!split_same && stages.size() == n_stages - 1` (`generate.cpp:13318`). Every stage but the last is a front stage
(`pl_nf = n_stages - 1`, 13842); a guessed window advances only through the front stages (`B.fr < pl_nf`, 21610) and the
last stage waits for the verdict. With two stages, guessed work runs only on stage 0.

The front stage already rides on stage 0: `set_front` sends `pl_launch` / `pl_commit` to it first (`verify.hpp:230`),
with a verifier per parity, a GDN snapshot per launch and `PlUndo` on the front's side (report 0077). Report 0100 gave
stage 0 two AMD layers (`split_at.push_back(front_lb + 2)`, `generate.cpp:5146`) because the split requires it. If stage
0 has **no** layers, the guessed window K+1 runs on the 4070 only and stage 0 on the R9700 only passes the hand-off
through: the overlap the architecture wants, with vanilla's loop as it is.

**What has to be allowed, guarded, only when `front_lb > 0`:**

| Place | Today | Change |
| --- | --- | --- |
| `generate.cpp:5146` | stage 1 starts at `front_lb + 2` | at `front_lb` (stage 0 empty) |
| `generate.cpp:5126` | `split_at[i] > front_lb` | `>= front_lb` for `i == 0` in this layout |
| `verify.cpp:960` | `lb_ >= le_` refused | an empty range accepted when `lb_ > 0` and `hand_in_` is set: a later stage's window reads its hand-off into `R_`, `bo_`, `inj2_`, runs its layers, writes the same buffers out (design note), so with no layers it is a pass-through |
| stage 0's GDN snapshot (`generate.cpp:13853`) | `cudaMalloc(gdn_snapshot_bytes(ss))` | zero bytes with no GDN layers: skip the buffer and the copy (the front keeps its own snapshot) |
| stage 0's session, weights, expert cache, `Prefill` | sized for `[front_lb, front_lb + 2)` | sized for zero layers; `Prefill` with an empty range not yet read: **read and test first** |
| graph capture of stage 0's window (`pl_prepare`, `capture_all`) | layers present | an empty window's graph (the hand-off copy and flags only) |

Everything else of c2b stays: a later stage on device 0 beside stage 0 when `front_lb > 0`, stage 1 as a full `GpuStage`
with its own session and cache on the same card, the free-VRAM sizing after stage 0 (report 0100).

**Update after a closer read (Chat AI, 2026-12-20): an empty stage 0 is more than guarded exceptions.**
`Verifier::init` (`verify.cpp`, before the range check at 960) also requires a profile-filled VRAM expert tier for the
stage, so an empty stage would need a placeholder cache. Stage 0 is not a `GpuStage` but the loop's own first-stage
objects (`wt`, `ss`, the cache): the host's main session holds the PLE history (`ple_prev`, about 20 uses), the QSA
state the verifier sizes from (`ss.qsa_states[ss.qsa_primary()]`), and, with `mtp_first`, the drafter's binding; `ss`
is used about 100 times in `generate.cpp`. A session with no layers has no QSA state to point at. Each of these needs to
be read and tried on the card; this is engine work that wants a build and a GPU at every step.

**c3** (the loop counting the remote front as stage 0 directly) needs no empty stage but changes vanilla's scheduling
code; kept as the fallback if an empty stage turns out to break more than the table above.

## 2. The drafter in the front process (option A of `drafter-placement.md`)

With c2a vanilla's `mtp_first` would put the drafter on stage 0's card, which is the R9700 (stage 0 is local to the
host). So the drafter moves to the 4070 through a **remote drafter**, as the design note lays out:

- **Front process:** vanilla's `MtpDrafter` (`include/strata/core/mtp.hpp:39`) loaded on the 4070 with the draft layer
  and subset head, as `mtp_first` loads it on stage 0's card in one process.
- **Host process:** a remote mode of `MtpDrafter` (`mtp.cpp`, behind the guard) that forwards what the loop calls:
  `chain_launch`, `chain_poll`, `chain_outputs_ready`, `set_source_R`, `draft` and `draft_first` (serial loop),
  `prefill` (prompt), `clear` and the KV operations. The loop's call sites stay as they are (15 chain sites, about 6
  prefill sites, about 19 `kv_state` sites in snapshots, by the design note's count).
- **Per verdict:** the last stage's final rows of the accepted tokens (`pl_mtp_R`: at most `kVerifyNarrowT` = 8 rows x
  `hc x n_embd` = 10,240 fp32, 40 KiB a row; `generate.cpp:13532-13545`) go into a new slot of the shared region; a
  `PlChain` message carries T, the tokens, the probabilities and accept counts the chain needs, and the number of
  outputs; the front copies the rows in, launches the chain, and writes its outputs into the shared region with a
  sequence word per output, which `chain_outputs_ready` polls.
- **State:** the drafter's KV window lives in the front; the front's session book (`FrontSessionBook`) keeps it with
  the front's layers in checkpoints, parks and restores; the host's snapshots carry no drafter state.
- **Prompt:** each chunk's final rows go back to the front for the drafter's prompt pass (`prefill.cpp`, `draft_kv`).
- **Fallback:** a front that cannot load the drafter (VRAM) says so in one line, and the host loads it as today.
- **Link protocol** 4 -> 5.

Measured before (report 0095, 1+2): one draft step takes about 0.69 ms on the 4070, no faster than on the R9700. The
gain in 1+1 is not the step's speed: the chain leaves the only AMD card and runs beside its verify.

## 3. Prompt reading in pipelined mode

Report 0100's 768 / 1,024-token chunks came from stage 0's cache loan; `STRATA_MIXED_SHARED_PREFILL=1` (report 0101)
lends from the larger cache instead (8,192). With an empty stage 0, read first whether the pipelined prompt path still
goes stage by stage (then the loan must come from stage 1, as 0101's opt-in does) or can take the serial mode's
read-ahead path. Target: full 16K chunks.

## 4. Build order and checks

1. **M1, the remote drafter in the serial loop:** link messages, the front's drafter, the host's remote mode; greedy
   tokens equal to today's serial 1+1; then prompt pass and session state (cache tests, a park / restore sequence).
2. **M2, c2a:** the empty stage 0; the pipelined loop's tokens equal the serial loop's; `STRATA_PIPELINE_FORCE_MISS=1`
   not slower than serial; the pipeline trace shows no guessed window run by stage 1.
3. **M3, the prompt path** with full chunks.
4. **M4**, the measurements.

Each step: CPU tests (`mixed_split_tests` with the stub backend and mock worker) where the step is host-only, a build of
both engines, `check_off_is_vanilla.py` 11 of 11.

## 5. Known risks

- The empty stage's parts not read yet (`Prefill`, sizing, graph capture): if they need more than guarded exceptions,
  c3.
- Report 0095 saw a slow chain state on an R9700 that `GPU_MAX_HW_QUEUES=2` removed (streams sharing hardware queues).
  In 1+1 with the drafter on the 4070 the R9700 keeps fewer streams; watch the chain and window times in M2.
- Thinking-off requests carry the model card's `presence_penalty 1.5` and decode serially (report 0138): the pipeline
  helps thinking-on traffic only, as in vanilla.
