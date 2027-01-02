# Mistral mixed split: milestone roadmap

28 December 2026

The split is built in milestones: first correct on two R9700s, then mixed, then fast. The first usable version comes after M3, the first mixed version after M4.

## 1. Overview

```mermaid
flowchart LR
  M0["M0 Go or no-go"] --> G1{"Gate 1:<br/>build it?"}
  G1 --> M1["M1 Exact cut"] --> M2["M2 Serving"] --> M3["M3 Sessions"] --> G2{"Gate 2:<br/>go mixed?"}
  G2 --> M4["M4 Mixed cards"] --> G3{"Gate 3:<br/>what next?"}
  G3 --> M5["M5 Overlap"] --> G4{"Gate 4:<br/>recommend?"}
  G3 --> M6["M6 RAM cache"] --> G4
  G3 --> M7["M7 Pipelining"] --> G4
```

M1 to M4 build on each other and cannot be swapped. After gate 3, M5, M6 and M7 are independent.

| Milestone | What works afterwards | Cards | Status |
| --- | --- | --- | --- |
| M0 Go or no-go | A decision and a one-card baseline | 1× R9700 | Under way: the Human User compares in his daily work |
| M1 Exact cut | Prompts and plain steps over two processes | 2× R9700 | Done (m0002) |
| M2 Serving | Drafting and the Strata server | 2× R9700 | Done (m0003) |
| M3 Sessions | Agent conversations with checkpoints | 2× R9700 | Done (m0005) |
| M4 Mixed cards | The same on NVIDIA and AMD | 4070 + R9700 | Done (m0005) |
| M5 Overlap | Faster prompts, three cards | all | Done (m0012) |
| M6 RAM cache | Fast switching between conversations | all | Done (m0015) |
| M7 Pipelining | Faster writing | all | Works: 6 to 8% faster, identical (m0018, m0019); done and merged; off by default, `--overlap-mtp on` |
| M8 Drafter on any card | The drafter's work and memory where there is room | all | Works: same answers on every card (m0022), done and merged (m0023); stays on the last card by default. Together with M7 on the 4070 it is `--fast`: code 14%, German 8% faster |
| M9 Strata 0.2.47 | The current Strata version under the split | all | Merged and checked without a card; handoff m0025 follows report m0024 |
| M10 Optimization | Faster agent sessions | all | Concept: [`mistral-optimization.md`](mistral-optimization.md); step 1 is handoff m0024 |

Outside the milestones: pictures, on the processor or any card, loaded only when needed. Done (m0006 to m0011).

The [architecture specification](mistral-split-specification.md) says how each part works. This roadmap says in which order it is built and when it counts as done.

## 2. Working rules and preparation

### Rules for every milestone

- **The check decides.** A milestone is done when its check passes on the test machine, not when the code is written. Work stops at the first failed check.
- **The Human User starts every GPU run** and decides which project has the cards.
- **Every process runs with `HSA_ENABLE_SDMA=0`.** A run without it does not count.
- **GPU processes are never killed.** They get SIGINT, then SIGTERM.
- **Every run starts with an explicit `--conversation-cache-mib`.** Without the option `ncx` turns the cache on by itself, but not in a split.
- **Each result names** the commit, the model build, the options and the cards.
- **Work happens on `mistral/<topic>` branches.** Only a passed milestone goes into `feat/mistral-split`.

### Preparation

- [ ] Build `ncx` 0.2.44 for HIP and for CUDA, without split code
- [ ] Add the pinned buffer for checkpoint copies on AMD (`ncx_ckpt_save`, `ncx_ckpt_restore`)
- [ ] Download IQ3_XXS (37.0 GB) and IQ2_XS (31.1 GB)
- [x] Correct the conversation cache rule in `.ai/PROJECT.md`: it is on by default

The pinned buffer comes this early because M0 already runs long agent sessions on an R9700. Unprotected copies are the suspected cause of the host crash of 19 November. The Qwen branch has a tested version in `conversation_readback.hpp`.

## 3. M0: go or no-go

**Goal:** find out whether Mistral 5 Nano is worth a split before any split code exists.

**Needs:** the preparation above. One R9700, one model at a time.

### Work

- [ ] **Task comparison.** Nano IQ3_XXS and Qwen3.8-Flash-Next IQ3_XXS, each on one R9700, on the same real agent tasks. Record success, total time and tokens written.
- [ ] **Ceiling test.** Nano IQ2_XS against IQ3_XXS on one R9700 at 128K context, with the same prompts. IQ2_XS fits completely, IQ3_XXS only to about 82% (upstream’s planner). The difference suggests how much full VRAM can gain.
- [ ] **Baseline of one card.** Save outputs of IQ2_XS at 32K context: the engine’s `golden` files, and the results of its own tests `ident2` (draft windows against plain steps) and `spec2` (answers with and without drafting).
- [ ] **Repeat test.** Run the same baseline twice and compare the files.

### Check

The Human User decides, with these questions answered:

1. Does Nano solve his tasks as well as Qwen does?
2. Is the ceiling high enough to pay for the work?
3. Are two runs on one card bit-identical?

**If the answer to 3 is no,** the bit-identical checks of M1 to M3 need a new measure before M1 starts.

**If the decision is no,** the project ends here. The plain engine on one R9700 stays usable, and no code has to be removed.

## 4. M1: the cut is exact

**Goal:** two processes on two R9700s produce exactly the numbers of one process. This is the largest milestone, because it builds the whole path once.

**Needs:** gate 1 passed, and the one-card baseline from M0.

### Work

- [ ] **1. Library.** Fix the include path in `mixed_split/CMakeLists.txt`, remove `cache_drop_test`, and add the `STRATA_MIXED_SPLIT` option to both engine builds.
- [ ] **2. Protocol 9.** New identity fields, model fingerprint for one file, environment variables for the worker. Tested without a GPU against the mock worker.
- [ ] **3. Load a layer range.** Narrow the model after `pack.open`, skip what the stage does not need, and refuse to start when its experts do not fit.
- [ ] **4. Row hand-off.** Copy `d_streams` out after the last layer of a stage, and in before the first layer of the next.
- [ ] **5. Worker loop.** The `front-stage` command answers Hello, Prefill, Run with one token, Reset and Shutdown.
- [ ] **6. Host side.** Options, worker start, and the calls inside `Engine::forward` and `Engine::reset`.
- [ ] **7. Start line.** `INFO` shows `stages=2` and the layer range of each stage.

Packages 1 and 2 can be finished and tested without a GPU. For packages 3 to 7, only compiling can be checked without one.

### Check

All runs use IQ2_XS, 32K context, chunks of 2,048 tokens and the same cache format as the baseline.

- [ ] The `golden` files are byte-identical to the baseline.
- [ ] Greedy answers without drafting are identical, token by token.
- [ ] Both hold for three cuts: before a GDP layer, before a DSA layer and before an expert layer.
- [ ] A build without the option still equals upstream plus the carried fix.
- [ ] Both processes end cleanly, and the kernel log shows nothing new.

**If numbers differ:** dump the streams per layer with `--taps` in both setups. The first layer that differs shows whether the cut or the loading is wrong.

**Not part of M1:** drafting, checkpoints, the server, and speed.

## 5. M2: drafting and serving

**Goal:** the split writes with drafts and answers through the normal Strata server.

**Needs:** M1 passed.

### Work

- [ ] **1. Draft windows.** Run with up to 8 rows, and Commit on every stage. `spec2_cycle` and the `ident2` test each need the call.
- [ ] **2. Drafter on the host.** Load DMTP5 on the last stage only, and feed it from the host’s final rows during a prompt.
- [ ] **3. Server.** Start the split through `run_serve_ncx`, with sampling, stop requests and error replies. Every request starts with a Reset.
- [ ] **4. Failure paths.** Refused operation, lost worker, late reply, and a clean stop.
- [ ] **5. Launch check.** Adapt `check_launch.py`: same commit, one card per process, SDMA off, conversation cache off, `stages=2` present.
- [ ] **6. Time records.** Per window: drafting, each stage, both copies, link and waiting.

During M2 the server runs with `--prefix-cache 0`, because checkpoints follow in M3. Every request reads its whole prompt.

### Check

- [ ] `ident2` reports the same result as on one card. It replays fixed windows of 1 to 8 rows with planted wrong tokens.
- [ ] `spec2` gives the same answers with and without drafting wherever one card does.
- [ ] The server answers normal, stopped and faulty requests, and stays usable afterwards.
- [ ] Stopping the worker ends the request with `ERR`, and the host exits without hanging.

The drafting policy picks window sizes from measured times, so two runs can use different windows. `ident2` is the strict check because its windows are fixed.

## 6. M3: sessions

**Goal:** an agent conversation continues from its last checkpoint instead of reading everything again. After M3 the split is usable for daily work on two R9700s.

**Needs:** M2 passed, and the pinned buffer from the preparation.

### Work

- [ ] **1. Snapshot and Restore** on every stage, called next to the host’s own checkpoint calls.
- [ ] **2. One list.** The host sends the checkpoints it holds with each snapshot, and workers drop all others.
- [ ] **3. Keys.** Compare position and token key on every stage before any state changes.
- [ ] **4. Fallback.** If one stage lacks a part, reset all stages and read the prompt again.
- [ ] **5. Default settings.** Turn the prefix cache back on. The conversation cache stays off.
- [ ] **6. Session test.** Adapt the replay tools in `mixed_split/tools/` to `ncx`. They were written for the Qwen engine.

### Check

- [ ] An agent session with many restores (`mixed_split/tools/ncx_session.py`) gives the same greedy answers as one process that got the same requests, drafting off. Fresh reads are a second check only if one process passes it: written and prompt tokens go through different kernels.
- [ ] After every step, all stages report the same position, key and checkpoint list.
- [ ] A checkpoint removed on purpose from one worker leads to a full read, not to a wrong answer.
- [ ] A long session leaves RAM and swap use stable, and the kernel log clean.

### Result: gate 2

The first complete version runs on two R9700s. Measure IQ3_XXS and IQ3_S there against IQ3_XXS on one R9700. The numbers become the baseline for the mixed cards.

## 7. M4: mixed cards

**Goal:** the RTX 4070 Ti SUPER runs the first layers and one R9700 the rest.

**Needs:** M3 passed. The CUDA build should compile after every earlier milestone, so M4 brings no surprises there.

### Work

- [ ] **1. CUDA baseline.** Save `golden` files from the 4070 alone, with IQ2_XS and part of the experts in RAM.
- [ ] **2. CUDA worker.** Pin the shared memory in both processes, and fix chunk size, cache format and full-size K/V on both sides.
- [ ] **3. Planner command.** List every cut that fits, with the free memory left on each card.
- [ ] **4. Setup.** Write a mixed run config, separate from the Qwen setup.
- [ ] **5. Measurement.** IQ3_XXS at 128K against one R9700 and against two R9700s.

### Check

- [ ] The checks of M2 and M3 pass on the mixed pair, each compared with the mixed pair itself.
- [ ] Its `golden` files differ from the R9700 files no more than the 4070 files do. CUDA and HIP round differently, so identical files are not expected.
- [ ] Every cut the planner lists loads and reads a full 128K prompt without running out of memory.

### Result: gate 3

The time records show where the cards wait. That decides which of M5, M6 and M7 comes first. At this point the cards still take turns, so a result slower than two R9700s does not end the project.

## 8. M5: overlapped prompts, three cards

**Goal:** the cards read a prompt at the same time, and all three cards can work together.

**Needs:** M4 passed.

### Work

- [ ] **1. Second prompt buffer** per hop, and the messages `PfStart` and `PfWait`.
- [ ] **2. Read-ahead.** A stage starts the next chunk while the following stage reads the current one. A stop request waits for the chunk in flight.
- [ ] **3. Checkpoints in between.** Save a checkpoint only after the stage has finished exactly that chunk.
- [ ] **4. Middle stage.** One worker that both reads and writes rows, first tested with three processes on fewer cards using IQ2_XS.
- [ ] **5. Balanced cut.** Choose the cut with equal time per chunk instead of the most free memory.

### Check

- [ ] The final prompt rows are identical with and without read-ahead.
- [ ] The M3 session test passes with read-ahead on, and with three stages.
- [ ] Prompts of 16K tokens and more are faster than in the serial split, by more than the scatter.

## 9. M6: conversation cache

**Goal:** switching between several conversations no longer means reading each one again.

**Needs:** M3 passed. It does not depend on M5 or M7.

### Work

- [ ] **1. Park, Unpark and Drop** on every stage, including the K/V rows of its attention layers.
- [ ] **2. Pinned copies** in both directions on AMD.
- [ ] **3. One RAM budget** for all processes, set on the host and shared out by size.
- [ ] **4. Eviction by the host only.** Workers drop exactly what the host names.

### Check

- [ ] Two parked conversations, switched ten times, give the same greedy answers as fresh reads.
- [ ] Total RAM use stays within the budget, and swap use does not grow.
- [ ] Continuing a parked conversation is faster than reading it again.

M6 has passed: `./nano` starts with 8 GiB (`--conversation-cache-gib`).

## 10. M7: pipelined windows

**Goal:** the first card already works on the next window while the last one checks the current window.

**Needs:** M4 passed. This is the riskiest milestone, because a wrong guess must be undone on every stage.

### Work

- [ ] **1. Undo copy.** Each worker copies its recurrent state on the card before it commits early.
- [ ] **2. Messages** `PlRun`, `PlCommit` and `PlUndo`, with a second window slot and ready word per hop.
- [ ] **3. GPU waiting.** The reading card waits for the ready word itself instead of the host waiting for the stream.
- [ ] **4. Early drafts.** The host drafts the next window before the current one is confirmed.
- [ ] **5. Off switch.** Pipelining can be turned off, and the serial path stays the reference.

### Check

- [ ] A version of `ident2` with forced wrong guesses reports the same result as the serial split.
- [ ] The M3 session test passes with pipelining on.
- [ ] Writing is faster than in the serial split, by more than the scatter.

On Qwen with three cards this step raised decode from 113 to 138 tok/s. Nano’s windows are different, so the gain has to be measured again.

## 11. M8: the drafter on any card

**Goal:** the drafter runs on the 4070 or the first R9700 when the user wants it, as in the Qwen split (the Human User, 2026-12-30: "as flexible as qwen flash next").

**What it may bring:** less work for the second R9700, which has the weaker cooler and the most other tasks, and with windows started ahead two cards that work at the same time. On Qwen it made the fans quieter, not the writing faster (report 0158).

### Check

- [x] Every answer is identical with the drafter on each card.
- [x] As many drafts are accepted as on the last card.
- [x] A drafter that ends in the middle of an answer costs no token and no restart.
- [x] Speed, power and fans of all cards, against the drafter on the last card (m0022, m0023).

## 12. M9: Strata 0.2.47

**Goal:** the split on the current upstream version, with the same behavior.

**Needs:** the baseline of handoff m0024, measured before.

### Check

- [x] A build without the split option equals upstream 0.2.47 plus the carried fixes.
- [ ] All stand-in checks pass, and both compilers accept every file.
- [ ] On the cards: the split gives the answers of one process with the same build and settings.
- [ ] Writing and reading are not slower than in m0024, beyond the scatter.
- [ ] The old `draft` builds stay as the way back.

## 12a. Toward a preview

The list since 2027-01-02. No date; the Human User decides on every step and on the release.

| # | Step | State |
| --- | --- | --- |
| 1 | Installation on other PCs: both builds, cards and layers found by setup or the start script | open |
| 2 | One NVIDIA card and one R9700 in the start script (the split itself passed with it in m0005) | open |
| 3 | README and guide, as on `main` | in progress, branch `mistral/docs` |
| 4 | One night on the `daily` builds without a fault | open |
| 5 | **Two agents at the same time on one slot:** 180 turns each, the conversations change after every answer. No value that is not finite, no damaged byte after a restore, no mixed-up conversation | **passed** (report m0041): no damage in 587 restores; 294 and 293 per run instead of 300, because of the test's own design |
| 6 | Installation from scratch, with two and with three cards | open |
| 7 | Tag, release text, the table in the README on `main` | open |

**Why step 5:** the Qwen split had non-finite output 3 times in 362 requests in such a test (its report 0203), none with one agent. The cause, found in
its report 0204, is the direct copy from RAM to an AMD card. It does not exist here: `ncx_state_copy.hpp` stages both directions, also in the workers and in a drafter of its own.
But only about 50 stored and 30 restored conversations are on record (m0015), and **`ncx` does not notice non-finite logits:** the choice of the best
token skips them and returns token 0, sampling then draws from arbitrary tokens, and the request ends as `stop` or `length`. So the engine has
a check for the test, off by default: `NCX_CHECK_VALUES=1`.

## 13. Gates and risks

The Human User decides at every gate, based on the reports of the milestones before it.

| Gate | Go on if | Otherwise |
| --- | --- | --- |
| 1, after M0 | Nano does his tasks well enough, and full VRAM promises a clear gain | Stop. Use the plain engine on one R9700 |
| 2, after M3 | Two R9700s give correct results and stable sessions | Fix first. Mixed cards would only hide the error |
| 3, after M4 | The mixed pair is correct | Keep the two-R9700 version, which is complete on its own |
| 4, after phase D | The mixed setup beats two R9700s on the same model build | Keep it for people without a second AMD card |

### Risks that change the order

| Risk | Sign | Reaction |
| --- | --- | --- |
| One card is not repeatable | M0 repeat test differs | Agree on a tolerance before M1 |
| Little gain from full VRAM | M0 ceiling test shows a small difference | Reconsider at gate 1. The split then depends on M5 and M7 for speed |
| Upstream changes `ncx` | A new Strata release | Decide on an update after each milestone; 0.2.47 is M9 |
| AMD host crash | Reset or freeze during long sessions | Stop GPU runs and report. No new session tests until the cause is understood |

This roadmap contains no dates. The work depends on when the cards are free, and no part of it has been built yet.

## 14. Sources

- [Mistral mixed split: architecture specification](mistral-split-specification.md), mainly section 12
- Engine tests in upstream 0.2.44: [`golden`](https://github.com/Niko1221/Strata/blob/v0.2.44/engine/src/nemochonk/ncx/ncx_main.cu), [`ident2`](https://github.com/Niko1221/Strata/blob/v0.2.44/engine/src/nemochonk/ncx/ncx_fastmtp_ident2.inc), [`spec2`](https://github.com/Niko1221/Strata/blob/v0.2.44/engine/src/nemochonk/ncx/ncx_spec2_cmd.inc)
- Memory figures: upstream’s [fit planner](https://github.com/Niko1221/Strata/blob/v0.2.44/terminal/strata_control/nemochonk_fit.py), run for a 32 GB card with the drafter on
- Pinned copy: [`conversation_readback.hpp`](https://github.com/civcode/Strata-CrossBackendSplit/blob/release/mixed-split-preview/src/core/conversation_readback.hpp) on the Qwen branch
- Project rules: [`.ai/PROJECT.md`](https://github.com/civcode/Strata-CrossBackendSplit/blob/feat/mistral-split/.ai/PROJECT.md)
