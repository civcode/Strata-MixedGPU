# More than one NVIDIA card: a layer split inside the front stage

Chat AI, 2026-12-10, from reading `src/program/generate.cpp` at `21808d6d` (nothing built or run). Priority 2 of
`.ai/STATUS.md`: n NVIDIA + n AMD, after the release. Companion of `.ai/design/overlap-1plus1.md`.

## The front stage today: one card, one verifier, one session

- **Refused:** `--front-stage K ... takes no --layer-split, --batch or --mtp` (near "the front stage of a mixed split,
  started by the host engine").
- **Weights:** `add_foreign(0, front_le, ...)` and `NativeDense::set_layer_range(0, front_le)`: the dense weights of
  layers `[0, front_le)` only.
- **Windows:** one verifier, `ver.set_stage(0, front_le, nullptr, mixed_hand_d)`, which raises the shared ready word
  (`set_handoff_flags(nullptr, nullptr, mixed_flag_h, mixed_flag_d)`); with `--pipeline-windows` a second one, `ver_b`,
  for the odd windows (`mixed_hand_b_d`, `mixed_flag_b_*`), on one stream `mixed_pl_stream`.
- **Prompt:** `sp.set_stage(0, front_le, nullptr)`; each chunk's rows leave through the shared hand-off.
- **Session:** one `SessionState ss`. The link's session operations (Snapshot, Restore, Park, Unpark, Drop, Reset) call
  `conversation_checkpoint_save/restore`, `conversation_snapshot_save/restore` and `session_zero` on `ss`;
  `FrontSessionBook` keeps one part per key. `PlUndo` restores one GDN snapshot (`mixed_snap`, of `ss.gdn_state`) and
  `ss.ple_prev`.
- **The shared memory** is registered `cudaHostRegisterMapped | cudaHostRegisterPortable` (near "registering the shared
  hand-off memory"), as vanilla registers its own hand-off between cards: **every NVIDIA card of the front process can
  write it already.** No change needed there.

Everything else in the seam (the host, the link protocol, the hand-off's format) is unaffected by how many cards the
front process uses: the host only sees the ready word and the rows.

## What a split inside the front stage needs

The principle stays the same: vanilla's own layer split, here inside the CUDA process, with its **last** stage writing
the shared hand-off where today its only stage does.

**Phase 1: it works (serial inside the front process).**
1. **Allow `--layer-split` in front mode** (guarded), with its devices from the front's own options
   (`--front-arg --layer-split --front-arg auto`, `--front-arg --split-device ...`).
2. **The planner over `[0, front_le)`.** For the host, `--layer-split auto` already plans from a starting layer
   (`parts[i].lb = i == 0 ? front_lb : at[i - 1]`, report 0075); the front needs the mirror image, an end layer
   (`front_le` instead of `g.n_layers` for the last part), and no head on the last stage.
3. **Wiring:** stage 0 as vanilla's (`ver.set_stage(0, k1, nullptr, hand[0])`, chained by `set_next`); the **last**
   front stage `set_stage(k_last, front_le, hand[...], mixed_hand_d)` and the shared ready word on it, instead of the
   head. The `n_stages > 1` block sets the last stage's end to `-1` (the head) and its hand-off out to null: guarded
   exceptions there. Same for the prompt path: `sp` chained to `stages[0]->sp`, the last stage's chunk rows to the
   shared hand-off (`set_remote_out` on the last `Prefill`).
4. **Session operations per stage:** each front stage has its own `SessionState` (`stages[i]->ss`). Snapshot, restore,
   park, unpark, drop and reset loop over the stages, as the host's own split does (`stage_ss` near
   "checkpoint_save(part, stage_ss, g)"); `FrontSessionBook`'s part becomes the list of the stages' parts (it is a
   template on the part type, so the book itself can stay).
5. **Weights and caches:** the dense-weights range `[0, front_le)` is split per stage as vanilla splits `[0, L)`; each
   `GpuStage` has its own expert cache on its card.

In phase 1 the front process runs a window's stages one after the other, and the host pipelines against the front
process as a whole, as today (with two AMD cards, or c2b's stand-in with one).

**Phase 2: the front stages overlap among themselves.**
6. **Ready words between the front's stages** (vanilla's `STRATA_SPLIT_OVERLAP` mechanism, `set_handoff_flags` between
   stages): stage 1's window is launched at once and waits on the GPU for stage 0's hand-off, so the front process never
   syncs between its cards, and stage 0 can start the next window while stage 1 still runs this one.
7. **`--pipeline-windows`:** a second verifier per front stage for the odd windows (vanilla's per-stage `ver_b`), and a
   GDN snapshot per front stage; `PlUndo` restores every front stage's snapshot and replays the commit on each. In the
   front process vanilla's own pipelined loop must stay off (it serves link calls, not the generation loop): the
   front builds only the per-stage verifiers, as it builds `ver_b` today.

## Testing on one NVIDIA card

Vanilla's same-card split (`--split-device 0`, `split_same`) is **not** the same code path as a split over cards: its
second stage is a bare `ver_same`, not a `GpuStage`, it shares one session, and vanilla refuses parking and the
pipeline there. Testing phase 1 with it would test the wrong path.

Handoff 0100 is asked to allow, for the host, **a second full `GpuStage` on the first stage's device** (c2b). If that
works, the same exception lets the front process run two full stages on the one RTX 4070 Ti SUPER: the real multi-card
code path (separate stages, sessions, caches, hand-offs), only not two cards. That is the best test this machine can
give; real multi-NVIDIA setups still need contributors' reports.

## Open questions for the build

- Which host-side assumptions name "the front stage's card" (the CPU-core placement of report 0093 pins the front
  process's host thread; the `--gpu` the host passes; `STRATA_SPLIT_TIMING` reads one GPU span).
- The front process's VRAM reserve (`--front-arg --vram-reserve-mib`) applies per card; a planner over two NVIDIA
  cards of different sizes.
- Vision: the front stage uploads the image rows for its own layers; per stage with a split.
- PLE: the front stage holds the PLE (`front_lb > 1` on the host); it belongs to stage 0 of the front.
