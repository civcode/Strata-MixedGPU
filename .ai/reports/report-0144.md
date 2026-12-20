# Report 0144

**Tier 1 — Done, with one token finding open.** The MTP drafter now runs on the RTX 4070 Ti SUPER inside the front process, in serial mode and in c3. It is opt-in with `STRATA_MTP_STAGE0=1` on a host with one AMD card.

What the move did:
- **R9700:** it no longer holds the drafter. It gets about 570 more expert slots, and its verify graph in c3 drops from 15.9 to 15.0 ms, the serial level.
- **Prompts:** reading got faster at every length, by 3.5–9.9% with the ranges apart. The drafter's prompt pass now runs on the 4070.
- **Decode:** no measurable change against c3 with the drafter on the R9700: chat 0.0%, agent +1.3%, ranges overlap. The chain now competes with the front window on the 4070, which grows that window from 4.3 to about 6.4 ms.

Greedy tokens are within the near-tie tolerance on most probes, but not all. Up to 4.47 nat is seen. Every pair compared had different expert-slot layouts, and no same-layout control could be made (see Tokens).

Branch `feat/pipelined-1plus1`: merge of `b05953784`, then the code and this report.

## Design as built

- **Placement.**
  - The host reads `STRATA_MTP_STAGE0=1` (one host card, `--mtp`, `--spec` ≥ 2). It then passes `--mtp DIR --front-drafter` to the front.
  - The front loads the drafter where vanilla loads it, before its expert cache is sized. It loads the output head for a moment, gathers the CJK draft-head subset from it (`bind`), then frees the head. Drafter: 1,016 MiB.
  - The front then sends `MtpStatus` (loaded, max rows, why not). This is the one frame the worker sends unasked, before the hello.
  - The host waits for that status before planning its own VRAM. If the front could not load the drafter, the host prints one line and loads it itself as before. The front's own short-of-VRAM rule and load failures lead to that fallback. The fallback was not exercised on the GPU.
- **Link protocol 4 → 5**, so a mismatch is refused at the status frame and at the hello.
  - `MtpPrefill` (n, cell0, source, prompt length, next tokens).
  - `MtpDraft` (T, p, a, max drafts, min_p, tokens). The reply carries the drafts and their probabilities.
  - `MtpChain` (T, p, a, forced tokens, n_out, n_early, sequence number).
  - `MtpKvRestore`.
  - None of these ends a window or a prompt chunk in flight.
- **Shared slots:**
  - Slot 6 holds the drafter's rows, up to 16 rows of hc × n_embd.
  - Slot 7 holds a chain's outputs (`DraftChainSlot`): sequence, ready, done and failed words, plus 16 tokens and probabilities.
  - A prompt chunk's final rows go back into the prompt row buffer that the chunk's front rows came through. The host's first stage has finished reading that buffer by then, and the read-ahead chunk uses the other one.
- **Host side (`mtp.cpp`, remote mode `set_remote`):**
  - `load`, `bind` and the graph preparations do nothing; `bind_bytes` returns 0.
  - `prefill`, `draft` / `draft_long`, `chain_launch`, `chain_outputs_ready`, `chain_poll` and `kv_restore` go to `MixedSplitDrafter` (`generate.cpp`).
  - `MixedSplitDrafter` copies the rows off the R9700 on a non-blocking stream, then calls the link.
  - The chain's outputs are polled from slot 7 without a link call; a chain that has not ended after 30 s is an error.
  - The loops' call sites are unchanged.
  - The host's parks and restores pass no drafter K/V (`mtp_kv`).
  - `draft_first` (the plain `generate` path, not serve) is refused in remote mode.
- **Front side:**
  - Vanilla's `MtpDrafter` with its cell floor on.
  - `MtpDraft` runs `draft_long` and `MtpChain` runs `chain_launch`. A host function on the drafter's stream after each chain step writes that output into slot 7 (`set_chain_publish`).
  - A prompt chunk's drafter pass waits for the chunk in flight, then runs vanilla's batched E-9 (`Prefill::draft_kv`) on the front's prompt path. The log confirms the batched path ran.
- **Drafter state (task 2).** The drafter's K/V is not saved with checkpoints or parks. After `Restore` or `Unpark`, the front raises the drafter's cell floor to the restored position, so the chain starts fresh there and reads no stale cells; one line is printed the first time. `Reset` sets the floor back to 0. Snapshot and Park do not change the live state, so they leave the floor alone. No restore sequence was run on the GPU.
- **Chain priority (design decision, from measurement).** Vanilla gives the chain's stream the highest priority. On the 4070 that pre-empts the confirmed window the R9700 is waiting for. On the front the chain therefore runs at the default priority, unless `STRATA_MTP_PRIORITY` is set. Measured on one traced start each: 11.54 ms per token at high priority against 9.81 ms at default (`smoke-fd-trace`, `smoke2-fd-trace`).
- All engine changes are inside `#if defined(STRATA_MIXED_SPLIT)` and recorded in `.ai/DIVERGENCE.md`.

## Tests

- HIP (ROCm 10.1, gfx1201) and CUDA (13.0, sm_89) builds pass.
- Mixed CPU CTest 2/2. The new `test_drafter_link` covers: the drafter calls while a prompt chunk is in flight, the draft reply, chain outputs through slot 7, refused bad calls, the status frame (sent, refused, timeout) and `drafter_floor_after`.
- `check_off_is_vanilla.py`: **13 of 13**. `mtp.hpp` and `mtp.cpp` are now in the list, which is why it is no longer 11 of 11.

## Tokens (greedy replays of serial-trace's inputs, top-5 logprobs, tolerance 1.0 nat)

Gap at the first differing token of each probe (3 chat, 6 agent). Expert slots on the R9700 differ in every pair: 5,947 serial with the drafter on the R9700, 6,519 with it on the 4070; 5,856 in c3 with it on the R9700, 6,427 with it on the 4070.

| Comparison | Exact | Within tolerance | Over tolerance (nat) |
|---|---:|---:|---|
| serial, 4070 drafter vs R9700 drafter | 1 | 6 | 1.08, 2.51 |
| c3, 4070 drafter vs R9700 drafter | 1 | 6 | 1.32, 4.47 |
| reference: c3 vs serial, both with the R9700 drafter | 2 | 6 | 2.51 |

- The 2.51 nat at agent turn 4 appears both in c3 against serial with the drafter unchanged and in the serial pair. There the serial reference ended after 6 tokens; the other runs wrote 62–64.
- Attempted same-layout control: the 4070-drafter starts with an explicit `--expert-cache` count. The front took 7,680 slots, but the host still sized its cache itself (6,662 / 6,574). So the pair still differed: up to 2.74 nat in serial, and every c3 probe within tolerance (largest 0.52).
- By construction the drafts only change which windows are verified, not the target's logits. Proving that the remaining gaps come from the slot layout needs a host whose slot count can be pinned; this was not resolved.
- The trace check is as in 0142: every guessed window was submitted during the previous HIP verify, and no HIP launch came before a guess's verdict (457 guesses, 163 accepted).

## Quick bench (untraced, `--runs 1 --long --think`, three fresh starts each, alternating)

Median [range] of the starts' medians, tok/s. Same base config and assets as report 0143 (`model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt`, `mmproj`, `bench-suite`); 1+1 at 16 GB.

| Mode | 4K | 16K | 32K | Chat decode | Agent decode |
|---|---:|---:|---:|---:|---:|
| c3, drafter on R9700 | 1610.7 [1594.6–1664.8] | 2647.8 [2614.7–2655.2] | 3009.9 [2985.3–3051.7] | 95.9 [92.1–97.5] | 99.3 [97.6–116.0] |
| c3, drafter on 4070 | 1769.9 [1750.5–1771.1] | 2741.7 [2690.6–2758.5] | 3189.3 [3149.0–3208.4] | 95.9 [93.7–96.1] | 100.6 [100.5–103.0] |
| 4070 against R9700 drafter | **+9.9%, apart** | **+3.5%, apart** | **+6.0%, apart** | 0.0%, overlap | +1.3%, overlap |
| 4070 drafter against report 0143's serial | +8.1%, apart | +2.6%, apart | +0.4%, overlap | −1.3%, overlap | +3.1%, overlap |

## Split timing (traced, chat and agent follow-up decode, window-weighted, ms; spans overlap)

| Mode | CUDA kept / undone | Chain on 4070 (GPU) | HIP graph | HIP wait for CUDA | Rows copy / MtpChain or MtpDraft link | Commit / undo link | Decode wall per window | Tokens per window | ms per token |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| serial, R9700 drafter | 4.54 / — | — (draft 2.51 on R9700) | 15.14 | 4.34 | — | 0.15 / — | 24.56 | 2.28 | 10.77 |
| serial, 4070 drafter | 4.28 / — | MtpDraft 1.87 on front; 2.97 host view | 15.18 | 4.05 | 1.16 / 1.89 | 0.09 / — | 23.37 | 2.29 | 10.20 |
| c3, R9700 drafter | 4.31 / 4.24 | — | 15.92 | 3.11 | — | 0.03 / 0.07 | 22.23 | 2.12 | 10.49 |
| c3, 4070 drafter | 6.71 / 4.78 | 5.81 (5.85 launch to last output, host view) | 14.99 | 5.11 | 0.09 / 0.11 | 0.03 / 0.02 | 23.31 | 2.23 | 10.45 |

- **Extra traced starts with the 4070 drafter:**

  | Start | What differs | ms per token |
  |---|---|---:|
  | `smoke2-fd-trace` | default chain priority | 9.81 |
  | `pipe-fd-same-trace` | front at 7,680 slots | 9.83 |
  | `serial-fd-same-trace` | front at 7,680 slots | 9.89 |
  | `smoke-fd-trace` | high chain priority | 11.54 |

  Traced c3 ranges from 9.8 to 10.5 ms per token across starts, so single traced starts do not separate the modes.
- **Where the c3 time goes now.**
  - The R9700 no longer carries the chain: its graph drops from 15.9 to 15.0 ms.
  - On the 4070, the chain (7 outputs, about 5.8 ms) overlaps the guessed and fresh front windows. The kept front window grows from 4.3 to 6.7 ms, and the R9700's wait for it from 3.1 to 5.1 ms.
  - The next step is the chain against the window on the 4070: shorter chains (MTP 2/3), or an order that puts the confirmed window first.
- **Prompt pass on the front:** 17–24 ms for a 16K chunk. The host's copy of a 16K chunk's rows into shared memory took 23 ms.

## VRAM, slots, safety

- **4070 peak:**
  - c3 with the drafter: 15,581 MiB, against 14,549 without it (+1,032), with 7,658 of 7,680 slots.
  - Serial with the drafter: 15,397 MiB, 7,680 slots.
- **R9700 peak:** about the same, 16,064 against 16,068 MiB, because the expert cache takes the freed room. Expert slots: c3 5,856 → 6,427, serial 5,947 → 6,519.
- **Runs:**
  - 14 GPU starts, about 18 minutes in total, sequential, each in a transient user service.
  - Every start had `HSA_ENABLE_SDMA=0` in the environment and the config, used `bench_set.py --no-thp` and the system probe, and ran under the PSI-full 40% / 10 s cooperative watchdog.
  - The watchdog never tripped. Every after-run check was normal, and no engine process is left running.
- **Engine events:** no non-finite events, window failures, pipelined-decode or chain errors.
- **Memory:** minimum MemAvailable 3,872 MiB; swap at most 1,056 MiB.
- **Driver pause lines (count / longest ms):**

  | Start | Pause lines |
  |---|---|
  | pipe | 4 / 1,554 |
  | pipe-r2 | 2 / 1,160 |
  | pipe-r3 | 2 / 1,467 |
  | pipe-fd | 1 / 309 |
  | pipe-fd-r2 | 6 / 280 |
  | pipe-fd-r3 | none |
  | serial-trace | 4 / 2,868 |
  | serial-fd-trace | 2 / 352 |
  | pipe-trace | 2 / 174 |
  | pipe-fd-trace | 1 / 349 |
  | serial-fd-same-trace | 4 / 1,751 |
  | pipe-fd-same-trace | none |
  | smoke-fd-trace | 7 / 5,081 |
  | smoke2-fd-trace | 3 / 3,062 |

- **Outputs:** `out/handoff-0144/` holds the configs, logs, traces, `analysis.txt` and `token-trace.txt`.
- **Scripts:** `.ai/runs/0144-runner.py`, `0144-summary.py`, `0144-tokens.py`. No pi sessions.
- **Not run:** a park / restore sequence with the 4070 drafter, the fallback path, and 1+2.
