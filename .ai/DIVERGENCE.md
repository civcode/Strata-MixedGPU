# How this branch differs from vanilla

Reference: vanilla Strata 0.2.15 (`c775728`), plus the one carried divergence below (`base/vanilla-0.2.15-pinned-readback`). Kept current by Chat AI; checked with
`python3 mixed_split/tools/check_off_is_vanilla.py` (no GPU, no build).


The subtree and namespace were called `hetero/` and `strata::hetero` until 2026-11-19 (renamed to `mixed_split/` and
`strata::mixed_split`, the build option's name). Earlier handoffs and reports keep the old names. A re-pin to vanilla
0.2.16 (reports 0083, 0084) was taken back on 2026-11-19 and is archived as `archive/mixed-native-0.2.16`.
## With `STRATA_MIXED_SPLIT` off (the default): vanilla

Every change in a vanilla engine file sits inside `#if defined(STRATA_MIXED_SPLIT)`. With the option off, the six
changed files read exactly as vanilla after the preprocessor. The only change outside a guard is the option itself
in the top-level `CMakeLists.txt` (default `OFF`).

## With `STRATA_MIXED_SPLIT` on: the seam

| File | What it adds |
| --- | --- |
| `CMakeLists.txt` | The option; `add_subdirectory(mixed_split)`; the define on `strata_engine`; links `strata_mixed_split` |
| `include/strata/core/verify.hpp`, `src/core/verify.cpp` | `Verifier::set_front`: the first local stage forwards each window's run and commit to the front stage. `set_launch_mark`: events around the window graph's launch, for `STRATA_SPLIT_TIMING` only. With `--pipeline-windows`, `pl_launch` and `pl_commit_async` launch and commit the front stage's window of the same parity first |
| `include/strata/prefill/prefill.hpp`, `src/prefill/prefill.cpp` | `Prefill::set_remote_out` / `set_remote_in`: a prompt chunk's rows go to, or come from, the shared hand-off instead of a stage in the same process. The fill callback gets the next chunk's size and returns the buffer its rows are in (read-ahead, report 0078). A terminal stage with remote input uses the chunk path so it calls this seam (report 0099). |
| `include/strata/core/conversation_cache.hpp` | `ConversationCache::on_drop`: reports each parked conversation the cache lets go (not one taken for a restore) |
| `src/program/generate.cpp` | See below |
| `mixed_split/` | The seam library (shared region, front link, worker process), its CPU tests, the probe, run configs and tools |

What `generate.cpp` adds:
- **Options:** `--front-exe`, `--front-layers`, `--front-arg` on the host; `--front-stage` on the front stage.
- **Host:** `MixedSplitHost` starts the front stage (`WorkerProcess`), sets up the shared hand-off, and repeats session
  operations on it: Reset, Abandon, Snapshot, Restore, Park, Unpark, Drop, and Steer (each request's control-vector
  switch). Before each request's first prompt chunk it sends the request's image input as vanilla built it: the
  position table, the image rows and the picture keys (link message Images, in pieces under 16 MiB).
- **Front stage:** loads layers `[0, K)`, serves the front link instead of the serve protocol, and keeps its parts of
  checkpoints and parked conversations (`FrontSessionBook`). Their keys are the tokens, the control-vector switch and
  the pictures, as vanilla's cache tells states apart. With `--vision` it uploads the host's position table and points
  its prompt path at the rows it received; it loads the host's control vector for its own layers.
- **Layer ranges:** the host's first stage starts at `front_lb`, and the front stage's process ends at `front_le`. This
  applies wherever vanilla assumed the first stage starts at layer 0 or that one card holds every layer: trimmed
  weights, session sizing, the two whole-model graph captures, PLE wiring, the output head, and the expert profile.
- **Pipelined windows** (`--pipeline-windows`, report 0077): the front stage is part of the host's stage 0. It
  mirrors stage 0's two verifiers (one per window parity), snapshots its GDN state before each launch, and on a wrong
  guess restores it and replays the commit with the real count. One hook in the decode loop's undo; link protocol 3
  adds PlRun, PlCommit and PlUndo, with a hand-off buffer and ready word per parity. Vanilla's scheduling, guessing and
  undo logic is unchanged. The front worker defaults to a different host core from the host's first/last choice, so
  its window runner does not compete with the host pipeline on one CPU (report 0093). An explicit
  `--front-arg --host-core --front-arg first|last|sibling` overrides it. Since report 0135 the serial mode and the
  front stage's CPU pool are placed too (next section).
- **Asynchronous front window** (report 0077): the front stage answers a window call once its window is launched.
  Vanilla's `Verifier::run` runs to its end on a helper thread (`mixed_split/front_runner.hpp`), every later call waits for
  it, and the first R9700 waits on the ready word on its GPU.
- **Prompt chunks across the link** (report 0078, link protocol 4: PfStart, PfWait): while the first R9700 reads chunk c,
  the front stage reads chunk c+1 into a second row buffer (shared slot 5, 320 MiB). Vanilla's chunk plan is
  unchanged. Nothing is read ahead across runs or past a checkpoint position. `STRATA_MIXED_PREFILL_AHEAD=0` turns it off.
- **Timing** also covers pipelined windows and every link call (`STRATA_SPLIT_TIMING`, logging only).
- **Layer placement:** `--layer-split auto` runs vanilla's planner over the host's own layers `[front_lb, 48)`, through
  a starting layer added to the planner (report 0075).
- **One visible HIP GPU (report 0099):** no local split is needed (`auto` is accepted too). Its prefill path and verifier
  start at `front_lb`, read the shared hand-off, and run through the output head. The existing first-stage run/commit
  hooks now also attach to this sole verifier. The link still carries the same cache operations. Decode uses the serial
  path and bounds lookup windows to the shared buffer when `--pipeline-windows` is off.
- **One host GPU with `--pipeline-windows 1` (layout from report 0100):** `generate.cpp` inserts an automatic local
  cut two layers after `front_lb`. The report's decode measurements used that layout with `--pipeline-windows 2`;
  that option now uses the front process directly in this layout (see below). The later stage is a full `GpuStage` on the same device, not vanilla's `split_same`. It skips helper-device
  preflight and sizes its expert cache from the remaining VRAM, reserving room for both stages' pending window
  buffers and any owned prompt buffers. The verifier attachment and vanilla window and cache logic are unchanged.
  The existing per-request serial fallback uses those same two stages. The RTX 4070 Ti SUPER + R9700 measured
  146.3 vs 138.4 decode tok/s across the short no-penalty suite; prose alone was slower.
- **Shared prompt loan (opt-in, report 0101):** under `STRATA_MIXED_SHARED_PREFILL_MEMORY=1`, the two prompt paths on one HIP
  GPU use separate slices of the last stage's expert-cache tail. The existing lender restores only that cache's
  borrowed slots. The ring choice counts only the host's experts (64 slots per ring when at least 75% of those
  experts are resident; explicit `STRATA_SPLIT_RING` still wins). The split's chunk ceiling rose from 1,024 to 8,192 on the
  tested R9700. The option restores prompt throughput, but did not retain the 0100 decode gain on the same suite.
  The default, multi-card paths and cache policies without this option are unchanged.
- **One host GPU with `--pipeline-windows 2` (c3, report 0142):** `generate.cpp` keeps one local stage with the host's
  entire layer range, session, expert cache and MTP drafter. The remote front is the decode loop's only speculative
  stage. `PlRun` queues its window; the local verifier of the same parity waits on its existing ready word and runs
  only once the window is confirmed. `PlCommit` and `PlUndo` own the front's commit and snapshot; no HIP snapshot or
  verifier stands in for it. The loop retains its gate, verdict and serial fallback. Prefill and prompt-tail windows
  use the existing one-host paths. `src/core/verify.cpp` refuses a timed-out hand-off in `pl_finish`, as serial already
  does. The trace's `Q0` means remote submission, not GPU completion. `STRATA_PIPELINE_FORCE_MISS` is checked at c3's
  launch site so it also forces lookup guesses. No link change. Explicit local splits and the multi-host-card path
  still use 0077's attachment. All engine changes are guarded by `STRATA_MIXED_SPLIT`.
- **Pipelined front commits** (report 0143): the front queues `pl_commit_async` behind the window and the snapshot event without joining the pool runner. The next run, undo or session operation still joins and checks it. In c3 the host keeps servicing HIP until the confirmed window raises its ready word before sending a speculative successor; otherwise the next `PlRun` would block on the same runner. No protocol or default change.
- **Front chain timing** (0145): split timing measures staging the shared rows on the CUDA stream inside `chain_launch`. With pipeline tracing it also records the monotonic launch/end intervals of the front windows and chains (`0145-overlap.py`). No change to scheduling.
- **Pinned host slots for layout comparisons** (0145): on a mixed host with a ranked native profile, `STRATA_MIXED_LIMIT_HOST_SLOTS=1` also limits the ranked prefix to the explicit `--expert-cache N`. The byte budget and free-room checks still apply. Auto and the front are unchanged.
- **The MTP drafter on the front stage** (report 0144, opt-in: `STRATA_MTP_STAGE0=1` with one host card; link protocol
  5). `mtp.hpp` / `mtp.cpp`: a remote mode of `MtpDrafter` (`set_remote`): `load`, `bind` and the graph preparations
  do nothing, `bind_bytes` is 0, and `prefill`, `draft` / `draft_long`, `chain_launch` / `chain_outputs_ready` /
  `chain_poll` and `kv_restore` go to a `Remote`. On the front, `keep_binding` (bound before its expert cache) and
  `set_chain_publish` (a host function after each chain output). `generate.cpp`: the host forwards `--mtp` and
  `--front-drafter`, waits for the front's drafter status before its own VRAM plan and keeps the drafter if the front
  could not load it; `MixedSplitDrafter` copies the rows off the HIP card into slot 6 (window rows) or the prompt row
  buffer the chunk came through, then calls `MtpPrefill` / `MtpDraft` / `MtpChain` / `MtpKvRestore`; chain outputs
  return through slot 7. The front loads the drafter with its cell floor on, gathers the draft head from a temporary
  output head, runs the chain's stream at the default priority (`STRATA_MTP_PRIORITY` unset there), and raises the
  floor to the restored position after `Restore` / `Unpark` (the drafter's K/V is not saved with checkpoints or parks
  yet). The host's parks and restores pass no drafter K/V (`mtp_kv`). Unset or `0`: unchanged.
  **Changed after report 0165:** `Restore` no longer raises the floor. A checkpoint holds the running state only and the
  drafter's cells below it are still the live ones, as in vanilla; raising the floor made the drafter on the front stage
  forget the conversation at every agent turn (MTP acceptance -2 points with one draft, -5 with three). `Unpark` still
  starts the chain fresh.
- **The guess gate** (opt-in: `STRATA_MIXED_DRAFT_GATE=1`, c3 only; link protocol 6). In the pipelined loop, a chain
  started fresh (after a wrong guess, or after a window that launched none) is launched for A's drafts only (`S_mtp - 1` outputs). Once A's size is known, the
  chain drafts on for B (`MtpDrafter::chain_extend`, up to `A.T - 1 + S_mtp` outputs) only when B could launch: A
  accepted whole with a chance of at least theta (`STRATA_PIPELINE_THETA`, 0.2; B's own chance is that times its
  bonus's, so below theta vanilla never launches B and its drafts were wasted). The windows launched are the same as
  without the gate; it removes the drafter work no window uses (and at MTP 2 the four outputs past the guess). After
  an accepted guess the chain is unchanged. `chain_extend` stages the new steps' cells and queues their graphs, events
  and output publications behind the chain on its stream; on the front stage the host asks for it with
  `MtpChainExtend` (`a` outputs, `c` the chain's number), and the host ends a remote chain when every output it asked
  for has landed (the front's `done` word is set at the first length already). `STRATA_DECODE_TIMING` prints the
  gate's counts per request. `STRATA_MIXED_FRONT_WINDOW_PRIORITY=1` (CUDA): the front stage's window stream at the middle
  priority, above the drafter's chain (default priority there). Unset: unchanged.
- **The drafter on the front stage with more host cards (1+2)** (opt-in: `STRATA_MIXED_FRONT_DRAFTER=1`, any number of
  host cards; `STRATA_MTP_STAGE0=1` keeps vanilla's meaning, the host's first card, when there are two). Vanilla's
  `mtp_first` is off then (the drafter is not on a host card; if the front stage cannot load it, the host keeps it on
  the last card). `MixedSplitDrafter` copies the rows from the last stage's card (`rows_dev`), with a copy stream per
  card. The guess gate (`STRATA_MIXED_DRAFT_GATE=1`) works in every mixed pipeline: 1+1's c3 and the multi-stage loop
  of 1+2. Unset: unchanged.
  **Prompts of 32K and more (report 0153, fixed on `chat/front-link-long-prompt`):** with several host cards the layer
  split's last stage reports each prompt chunk from its own thread (`next_->run_impl` under `std::async`), so the
  drafter's rows went over the front link while the first stage sent the next chunks: two threads on one unlocked
  socket (`front link: a reply out of order`), and the rows were written into the prompt row buffer the next chunk
  reuses. Now every link call is one locked exchange (`RemoteFrontStage::mu_`), and with several host cards the
  drafter's prompt rows have a slot of their own (slot 8, `MtpPrefill` source 3; link protocol 7). One host card:
  unchanged (slot 8 is a 64-byte placeholder; the rows still go through the prompt row buffers on the one thread).
- **c3 with several host cards** (opt-in: `STRATA_MIXED_FRONT_OWN_STAGE=1`, a mixed split with more than one host card and
  `--pipeline-windows 2`; `.ai/design/c3-several-host-cards.md`). The decode loop runs the front process as front stage 0
  (`queue_remote`, `mixed_host.pl_commit`, PlUndo) and the host's stages but the last as front stages 1 .. n-1
  (`pl_rem`: `VF`, `pl_snaps`, `pl_stream` and the PLE history are mapped to host stages); vanilla's scheduling, guesses,
  commits and undo otherwise. `Verifier::set_front_pl(false)` turns off the first host stage's forwarding to the front
  stage for the loop (0077's `FrontCalls::pl_launch` / `pl_commit`); the prompt's windows and the serial loop keep it.
  Unset: unchanged.
- **Timing** (`STRATA_SPLIT_TIMING`, logging only): GPU events for the front stage's window, the link round trips, the
  host's wait on the ready word and each local stage's window. With c3, the HIP wait and graph timings are recorded
  only for confirmed windows.
- **Front stage settings,** all vanilla options:
  - `--no-prefill-borrow` (no cache-slot loan outside the serve loop);
  - `--mmap-experts`, or the host's `--shared-expert-arena`;
  - lookup windows capped at the hand-off's rows.

## Setup (`setup.py`, a vanilla Python file)

With two or more AMD cards the first question also offers answer 4: the NVIDIA card and the first AMD card (`--gpu N`
picks another); vanilla's hint that the AMD card fits bigger models is left out while MixedGPU is offered.
`./setup.sh` offers the mixed split as answer 3 of its first question (NVIDIA and AMD cards in one PC) and as
`--backend mixed_split` / `--front-layers K` (`docs/MIXED_SPLIT.md`). The code is one block marked
`MIXED_SPLIT (this branch)` plus five marked hooks of one or a few lines: the HIP build's `-DSTRATA_MIXED_SPLIT` and
its build stamp, `write_setup_config`, the start's file check, the flags and the first question. The run config keeps
vanilla's keys only: the mixed split is the engine options `--front-exe` / `--front-layers` in `"args"`, plus
`"HSA_ENABLE_SDMA": "0"` in `"env"` and `--mmap-experts`. Without `--backend mixed_split` or answer 3, and with no
`--front-exe` in a run config, setup does what vanilla does (the HIP build passes `-DSTRATA_MIXED_SPLIT=OFF`
explicitly). For the mixed split, setup builds the HIP engine with vanilla's `-DSTRATA_MMQ=OFF` (until 2026-12-17 ON, as the tested
`build-0093-*`; report 0107: no measurable prompt difference on 2x R9700), and the vision helpers with `tools/vision`'s portable default (vanilla setup: native,
`-DSTRATA_PORTABLE=OFF`), stamped `vision_portable` so a native helper is rebuilt. Before a download, an interactive mixed-split setup asks for the folder
with the model files the person already has (used as `--gguf-dir`; Enter, `--yes` and `--check` download as vanilla). Setup writes `--pipeline-windows 2` for the mixed split with two or more AMD
cards and `--pipeline-windows 0` with one (vanilla's rule: two stages overlap only with the drafter on the first card),
unless the config sets it. When a rerun changes the number of AMD cards across that rule (one ↔ two or more), the earlier
value is set again for the new cards; with one AMD card and a value other than 0 setup warns (2026-12-17: a 1+1 config
with `--pipeline-windows 2` read 32K prompts at 1,753 tok/s, with 0 at 2,825). For one AMD card, setup accepts `--gpu N` or `--gpus N` and lets the engine choose the local stages.
`tools/strata_bench.py` (vanilla) has one marked block: for a config with `--front-exe`, its report names the front stage's
NVIDIA card and the config's AMD cards (amd-smi), and says "mixed split" in its title and settings line; it also adds a MixedGPU section (both engines' build
options, the toolkits, the layout, pipeline and serial-decode lines of the server log) from `mixed_split/tools/mixed_info.py`. With `--url` and no `--config`, it reads the config of the local server behind that URL from the server process's
command line (`/proc`), when that config is a mixed split; without it the report fell back to vanilla's one-make card
list (found 2026-12-14). Its version line names the fork's commit and the Strata release it is built on (`strata_cli`'s
PRODUCT_VERSION) next to the engine's number, instead of vanilla's "project 0.1.x". The report's MixedGPU section summarises the layout (which card runs which
layers, each card's expert cache, the hand-off memory, the decode mode) instead of quoting log lines, where the HIP
process calls its own AMD cards CUDA0, CUDA1. An AMD card's PCIe link is reported as found, with what the slot could
do when that is more (2026-12-17: the second R9700 of the test machine trained down to gen4 x8). `--long` takes optional SIZES (`--long 64k,128k,256k`): these prompts run after vanilla's 32K, so a bare `--long` is unchanged; a size of the whole context (or `max`) is the largest prompt that fits beside the answer, and the table shows its real token count. The method line lists every prompt size run (vanilla's never matched 32K). The report names the drafter that ran (`/v1/engine` "drafting"). For a HIP config without a front stage it names the config's AMD cards (vanilla named the PC's NVIDIA card when the HIP engine called its card only "AMD Radeon"), and every run carries the fork's version line; `mixed_split/tools/bench_rerender.py` writes an older run's README again from its results.json. Its `stop_server` stops the server it started cooperatively (SIGINT and the drain, then SIGTERM; never SIGKILL, the project's process rule) and resets inherited ignored signals before starting it. Setup writes `"drafting": "mtp"` for a mixed split unless the person named a drafter (vanilla's Auto picks DFlash2 on a layer split; DFlash2 is untested with the mixed split). Tests: `mixed_split/tests/test_setup_mixed_split.py`; vanilla's `tools/test_setup_*.py` give the same
results as on vanilla. On an NVIDIA card without a display, setup gives the front stage `--vram-reserve-mib 300` (`--front-arg`;
report 0105); with a display the host's reserve applies. With one AMD card setup also writes `--prefill auto:8192` in place of a bare `auto` (report 0103); another
value stays.

## Refused in mixed mode (the engine says so at start)

The reasons are Chat AI's reading of the code, not measured.

| Option | Why not yet |
| --- | --- |
| `--split-skip-if-fits` | The host's cards run layers past the front stage's; a one-card fallback has no meaning there. |
| `--batch` / `--slots` | The front link mirrors one session; batch slots would need one front session each (design note in report 0075). |
| DFlash2 | It drafts from taps on every stage, including the front stage's layers. |
| `--peer-device`, the helper caches | Both put experts on other cards, which the front stage's process does not see. |
| Session ops Rollback, Truncate | Vanilla's serve loop never calls them; the front stage refuses them. |

## Supported in mixed mode since

- Control vectors (Chat AI `e7d6d857`; verified in report 0074).
- `--vision` (report 0074, `0bccc402`).
- `--pipeline-windows 2` (report 0077): exactly the serial loop's tokens, also with forced misses and for a seeded
  sampled request. `--pipeline-windows 1` is accepted but untested.
- `--layer-split auto` for the host's cards (report 0075). It picks K = 31 on the test machine, against the fixed 33. Vanilla's
  check for a too-small first stage does not cover the host's first stage; hosts with four or more cards are untested.

## Carried divergence from vanilla: HIP pinned snapshot readback

Private commit `05134f54` (`.ai/HARDENING.md`), carried since 2026-11-19 in every build. Reference for the check above:
`base/vanilla-0.2.15-pinned-readback` (vanilla 0.2.15 plus that commit alone). Against plain vanilla 0.2.15 the branch
also differs by that commit's files: the snapshot and copy code, the restore preparation in `generate.cpp`, and its
tests.

## Not carried

- The rest of the hardening from the private development repository (GPU ownership through shutdown, Phase 10E and 11B): withdrawn
  on 2026-11-18; archived on `archive/hardened-0069`.

## Supported since report 0093: the front stage's CPU core in pipelined mode

With `--pipeline-windows` asked for, the front stage pins its host thread to the other end of the CPU set from the
host's (`--host-core`: host first or sibling -> front last; host last -> front first); an explicit front
`--host-core` (`--front-arg`) wins; serial mode unchanged (`mixed_split/front_placement.hpp`). Both processes used to
pin to CPU 0; when the front stage's expert cache was a little short of full (pipelining keeps 234 MiB out of it), its
window graph needed CPU service and the two contended: the front window took 43 ms instead of 4, and IQ3_XXS
pipelined decode fell to 26 tok/s (report 0093: 108.7 / 102.7 tok/s after, short / long).

## Since report 0135: the front stage's threads off the host's logical CPUs, serial mode and the pool too

Without explicit front-stage options, the host now starts the front stage with (`mixed_split/front_placement.hpp`,
`generate.cpp` at the worker launch, inside `STRATA_MIXED_SPLIT`):
- `--host-core sibling` in serial mode (the first core's SMT sibling; the host's main thread is on the first core).
  Since report 0138 in pipelined mode too (0093's "other end of the CPU" put the front stage's main thread on the host's
  last pool core once the front pool had moved to the siblings). A host that is itself on `sibling` keeps 0093's rule
  (pipelined) or today's layout (serial).
- `--pool-cores <the SMT siblings of the host's pool cores>`, in both modes. None if a core has no free sibling (SMT
  off) or the host's pool cores are unknown.
`--front-arg --host-core` / `--front-arg --pool-cores` override each. Before, in serial 1+1 both processes put their
main thread on CPU 0 and their pool on CPUs 1-15 (report 0135 from report 0134's logs); pool workers spin for 20 ms
after each batch (`kSpinBeforeSleep`), so with work in both pools two spinning threads shared each logical CPU. Report
0135, one 10-minute pi session each with the placement given by hand: 17 front layers +21.5% effective (100.4 against
82.6), 15 front layers +1.9%.

## Known differences in output

- Greedy output can differ from HIP-only at an early token. In reports 0068 and 0074 this was a near-tie: the
  CUDA-only build picks the same token as mixed.
- Serial and pipelined mixed output can differ when the front stage's expert cache differs in size between the two
  (pipelining keeps 234 MiB of the front card out of the cache: report 0093, IQ3_XXS, 7680 against 7510 slots, first
  difference at token 29). With the caches matched, 300 of 300 tokens are identical, so the pipeline mirrors the
  serial loop; the difference is which experts the front card holds (vanilla's pipelining also keeps VRAM out of
  each card's cache).
- With a control vector loaded but switched off, mixed output is not bit-identical to mixed without a vector. Report
  0074 traced it to layer 14, the front stage's last layer, where a covered layer's FFN write happens in another kernel.
  The likely cause is a rounding difference; not confirmed bit by bit.

## Repository files

- **`AGENTS.md` removed** (the Human User, 2026-12-21). pi and other coding agents read every `AGENTS.md` from their
  working folder up: vanilla's (installing and contributing to upstream Strata) reached the pi benchmark's agent as
  project instructions while its project folder was under `out/` (report 0151's recording). The links to it in
  vanilla's `CONTRIBUTING.md`, `README.upstream.md`, the translated READMEs and `docs/` now point at a missing file;
  upstream's copy is at https://github.com/Niko1221/Strata/blob/main/AGENTS.md. The handoff agents' rules are in
  `.ai/WORKFLOW.md` and `.ai/PROJECT.md`.

## Vanilla findings (upstream candidates, not caused by this branch)

- **HIP first copy stream:** on gfx1201 with ROCm 10.1, the first conversation copy stream and event take about
  148 MiB of VRAM. `conversation_copy_streams_test` allows 16 MiB and the restore guard `kRestoreFirstUseMib`
  assumes 64 MiB (reports 0070, 0071).
- **`ple_parity`:** it needs fixtures (`bench/micro/ple_in.bin`, `ple_out.bin`) captured with `ple_layer_xcheck.cpp`.
  Without them it returns 2 (a failure), not 77 (a skip) (reports 0071, 0072).
- **`cuda_spill_guard`:** it has no sm_89 baseline. Two `native_gu_swiglu_kernel` specializations use 8 bytes of
  stack each (report 0072).

- `strata_cli/cli.py`, `bench_facts.py`, `bench_standard.py` (marked `MIXED_SPLIT` hooks, 2026-12-18): `strata bench
  run --url URL --config RUN_CONFIG.json` gives the standard report the run config's options and model files without
  starting a server; for a HIP or mixed config `bench_facts.mixed_split_cards` names the cards the config uses (the
  NVIDIA front card, then the AMD host cards) instead of vanilla's nvidia-smi-first guess. Without `--config`, and for
  CUDA configs, nothing changes.

- `serve/server.py` (marked hook `mixed_split_arena`, 2026-12-18): for a MixedGPU config (`--front-exe`) without a RAM
  mode of its own, the server makes one memfd and adds `--shared-expert-arena /proc/<pid>/fd/<n>` (vanilla's replica
  method, `serve/replicas.py`), so the host and the front stage share one pinned expert arena; without memfd or RAM it
  adds `--mmap-experts` as setup did before. Setup's MIXED_SPLIT block no longer adds `--mmap-experts` (and removes a
  bare one from an older config), and gives one AMD card `--prefill auto:16384` instead of `auto:8192` (report 0118).
  Configs without `--front-exe` are unchanged.

- `src/core/expert_source.cpp`, `include/strata/core/expert_source.hpp`, `src/program/generate.cpp` (inside
  `STRATA_MIXED_SPLIT`, 2026-12-18): with a shared expert arena, each process registers only its own layers' part of
  it with the GPU driver (`ArenaExpertSource::set_own_layers`, vanilla's `PinnedArena::ByNeed` registration, one range
  per layer): the CUDA front stage layers `[0, K)`, the HIP host `[K, n)`. Before, both registered the whole arena, so
  pages the NVIDIA driver pinned were also mapped by the AMD driver; report 0122 tied that to most of the GPU pauses.
  Pages are rounded inward per layer, so a blob on a layer's boundary page may go through the staging copy. Builds
  without the option, and runs without a shared arena, are unchanged.

- `setup.py` (MIXED_SPLIT block, `mixed_split_config`, 2026-12-18): a MixedGPU config with two or more AMD cards and
  pipelined windows gets `"STRATA_MTP_STAGE0": "0"` in `env` (the drafter on the last card; report 0095: 131.7 against
  117.2 tok/s with it on the first card, which with a front stage is part of the longest path). A value the person set
  stays; switching MixedGPU off removes it with `HSA_ENABLE_SDMA`. Vanilla configs are unchanged.

- `src/core/verify.cpp` (2026-12-19): the host's window limit (#267: a window whose next layer or whose graph has not
  finished after 20 s is declared dead and its GPU waits released) is a constant `g_window_limit_ms`; inside
  `STRATA_MIXED_SPLIT` the environment variable `STRATA_MIXED_WINDOW_TIMEOUT_MS` sets it (at least 1000 ms; unset: 20 s, as
  vanilla). Report 0129: driver pauses of 17.6 and 34.2 s ended two 1+2 agent sessions with "the window never
  finished". Each of the four vanilla `20000.0` / `seconds(20)` uses has a guarded `#else` with vanilla's own line, so a build
  without the option is vanilla's text (`check_off_is_vanilla.py`, 2026-12-20).

- Upstream backports (2026-12-19, vanilla code, not guarded; all in vanilla 0.2.16+): `be8f4d1f3` (#5848),
  `4df219b15` (#5847), `b683a5f03` (#6011), cherry-picked with `-x` as `e186c3ef8`, `1ab8a8ba2`, `ac7a03d5a`: checkpoint
  handling of layer splits on the conversation-cache park/restore path. A later rebase onto 0.2.16+ drops them.

- `src/program/generate.cpp` (inside `STRATA_MIXED_SPLIT`, 2026-12-23), `STRATA_MIXED_RESIDENCY_PATCH=1`, off by default: after an
  expert-swap round the serial loop on one card sends the changed residency entries with vanilla's `res_patch` kernel
  on the verifier's stream instead of the whole table with a copy the host waits for. `res_put` remembers what the device
  holds (`mx_res_dev`), and a pending patch lands before a whole table goes up. With `STRATA_DECODE_TIMING=1` a new line per request
  splits a swap round into the wait for the copies and the table. Check: vanilla's `STRATA_ADAPT_CHECKRES=1`. Report 0169: the table
  took 4.9 to 5.6 ms a round, 0.03 to 0.05 with the patch; 0 mismatches; decode +6.4% on serial 1+1 (about 5% of it direct).

- Removed 2026-12-23 (the Human User): `STRATA_MIXED_PROMPT_KERNEL_COPY`, a kernel copy for the experts streamed while a prompt is
  read and for the lent slots' refill (in `4dede2df3` only). Report 0169: one of three starts stalled for about 170 s, cause
  unknown; the clean ones hinted at 1-3% on 1+1 and nothing on one R9700.

- `src/program/generate.cpp` (inside `STRATA_MIXED_SPLIT`, 2026-12-23): parking and restoring a conversation on a layer split asks
  `mtp_kv` (the drafter's K/V is in this process) instead of `use_mtp` for the last stage's part, as the first stage's part already did:
  with the drafter on the front stage (1+2) every park was skipped with "invalid or overflowing K/V byte estimate" (report 0170).
  The drafter's own K/V is not parked, as in 1+1: after a return it starts without context (`drafter_floor_after`, `Unpark`).

- `src/program/generate.cpp` (`MixedSplitHost`, inside `STRATA_MIXED_SPLIT`, 2026-12-23): **prompt chunks are read ahead past checkpoints.** Where a
  checkpoint falls, the host asks the front stage for its part as soon as the front stage's own chunk is done, then starts its
  next chunk; the later request from the first host stage (or `checkpoint_at`) for the same tokens is answered without a call.
  Before, the front stage read nothing ahead there and the first host card waited a whole chunk (report 0170: 7.6 of 23.2 s of a
  128K prompt on 1+2; with 16K chunks, as in 1+1, at every chunk). **On by default; `STRATA_MIXED_PREFILL_AHEAD_PAST_CHECKPOINT=0` turns it off** (the Human User's word, 2026-12-23, after report 0173: the front stage's prompt
  rows are the same bits with and without it, and report 0171's wrong code comes without it too; prompts 16 / 28 / 37% faster at 32K / 64K / 128K on
  1+2, 11 / 18% at 64K / 128K on 1+1, decode unchanged). The default changed twice: on in `9e16af05e`, off in `99d83c56f` and `8477530fd`, so
  configs for those builds name the value. The link protocol is unchanged (7). Test: `test_checkpoint_ahead`.

- `src/program/generate.cpp` (inside `STRATA_MIXED_SPLIT`) and `mixed_split/include/strata/mixed_split/row_check.hpp`, 2026-12-23, diagnostics only:
  `STRATA_MIXED_LOG_CHECKSUMS=1` logs a checksum of every prompt chunk's rows when they reach the host, says so if they changed while the first host stage
  read them, and logs checksums of each checkpoint part the front stage saves or restores (report 0171's finding). Off: nothing computed.

- `setup.py` (`MIXED_SPLIT` block, 2026-12-24): when MixedGPU is chosen, setup writes the settings of report 0174: the drafter on the NVIDIA card
  (`STRATA_MIXED_FRONT_DRAFTER=1`); with two or more AMD cards also `STRATA_MIXED_FRONT_OWN_STAGE`, `STRATA_MIXED_DRAFT_GATE`, `STRATA_MIXED_FRONT_WINDOW_PRIORITY`, since 2027-01-01 `STRATA_MIXED_KEEP_GPU_AWAKE_EVERY_MS=1` (report 0196), and
  `--spec 5 --mtp-max-t 2 --mtp-window 16384` (serial: `--mtp-max-t 4`); with one `STRATA_MIXED_RESIDENCY_PATCH` beside `STRATA_HIP_ADAPT_KERNEL_COPY`. Layers offered: 15
  on a 16 GB card, one fewer beside two AMD cards, one fewer with a display. The front stage's `--expert-cache` is fixed (512 per layer) only for the tested
  case, and there, with 60 GB or more on the AMD cards, `--mmap-experts` is written (no copy of the experts in RAM). A run that does not ask keeps an earlier config's drafter place; a person's own `--spec` or drafter place stays. Off again: all of it is taken out.

- `src/program/generate.cpp` (inside `STRATA_MIXED_SPLIT`) and `mixed_split/include/strata/mixed_split/cache_budget.hpp`, 2026-12-24 (reports 0172, 0175): the automatic
  size of the conversation cache goes up to 16 GiB (vanilla: 8), still 40% of the free RAM; beside a front stage, what goes beyond 8 GiB is the host's share by
  layers of a total for both, because the front stage keeps its own part of each parked conversation. Never less than vanilla's size; an explicit
  `--conversation-cache-mib` is not touched. Test: `test_cache_budget`.
- `setup.py`: no RAM estimate for a long context where the cards hold every expert (`mixed_holds_all`, two marked hooks in `main()`).

- `strata_control/vram_fit.py` (`fit_start`, marked `MIXED_SPLIT`, 2026-12-24, report 0177): no check of the free VRAM beside a front stage. It took the NVIDIA card's size and
  the AMD card's options, and vanilla skips layer splits here too. `strata_control/setup_config.py`: one marked branch leaves KV streaming out where
  the cards hold everything (report 0176).
- `setup.py` (2026-12-24, report 0177): beside one AMD card of 30 GB or more setup offers 14 layers, fixes the front stage's `--expert-cache` (512 per layer) and leaves
  `--kv-resident` out (`mixed_kv_in_vram`), as beside two cards that hold every expert. A 16 GB AMD card keeps 15 layers and the KV streaming.
- `setup.py` (2026-12-24, report 0178 and the Human User): the settings above also beside one 16 GB AMD card (`MIXED_KV_HOST_GB` 15.5). Beside one AMD card the picture reader runs on the CPU
  (`mixed_reader`, one marked hook in `main()`) and on demand (vanilla's `"elastic": true`).
- `setup.py` (2026-12-25, the Human User: `c3df14-32` is the default): beside two 32 GB AMD cards, with the tested model, 14 layers and no display on the NVIDIA card, setup writes
  `"layer_split": "32"` instead of `"auto"` (`mixed_pair_split`). `--layer-split` wins; everything else stays on auto; a run that does not ask keeps the split.

- `mixed_split/` and `generate.cpp` (2026-12-26, branch `fable/front-parts-sync`; CPU-tested and type-checked, no engine built with it yet), link protocol 8:
  - `FrontSessionBook::key_at`: the key of any prefix of the front stage's history from the key state kept after every token, instead of hashing the
    tokens again for every part at every checkpoint (36 ms a checkpoint at 242K tokens and 32 parts, 0.1 ms now; timed with the header alone).
  - `FrontStage::snapshot` / `FrontBackend::keep_parts` / `FrontSessionBook::keep_parts`: a Snapshot may carry the token counts of the host's
    checkpoint chain, and the front stage lets every other part of that chain go. Its own rule (`part_victim`) follows the host's least-recently-used
    policy only: with `--prompt-cache-spread` or a pinned prefix it dropped a part the host still held, and the restore then ended the engine
    (`test_session_retention`). `MixedSplitHost::at` sends the list with every Snapshot, `MixedSplitFrontBackend::keep_parts` uses it. `HostCheckpoints` holds it under a lock and
    names the checkpoints on their way through the host's cards too: with several cards the first one's thread asks while the last one's stores and evicts.
  - A `Drop` no longer makes the link forget a prompt chunk read ahead (`test_drop_beside_chunk`; no `Drop` fell there so far).
  - **No borrowed prefix beside a front stage** (`selected_prefix` in `generate.cpp`, one AMD card only): vanilla may start a request from a checkpoint inside a parked conversation that stays parked; no call told the
    front stage, whose K/V below that checkpoint then stayed another conversation's. The parked conversation is taken whole instead, which `Unpark` follows.
  - `expert_source.cpp`: a shared expert arena refused with ENOMEM is asked for again, up to five times, two seconds apart (report 0189: with the RAM full of file cache Linux refused one of the two processes and served the other moments later;
    the start then ended). A real lack of RAM has another message and is not repeated.
  - The front stage loads the drafter by the host's rule: 8 rows and the chain graphs only for `--pipeline-windows 2` (`front_chains`); with 1 the two sides disagreed and the start ended.
- `generate.cpp`, `mixed_split/.../prompt_plan.hpp` (2026-12-26, branch `feat/front-prompt-plan`, reports 0190 and 0191): `STRATA_MIXED_PREFILL_CHUNK_COST=R`, off in the engine without it; `setup.py` writes 700 for 1+2 and 1+1 with a 32 GB card (2026-12-26, `mixed_plans_prompts`). Beside a front stage a prompt segment of at most one chunk is read in smaller ones, by vanilla's
  `Prefill::pipeline_chunk` with the front stage counted as a stage. With one local stage `lend` gets the planned chunk (its `exact` argument), so the layout fits it. `prefill.cpp` is not changed.
- `generate.cpp`, `mixed_split/.../finite_check.hpp` (2026-12-26, branch `feat/nonfinite-check`, report 0191): when the guard for non-finite logits (#879) fires, the engine counts the non-finite values in the checkpoints and prompt rows it still holds in
  RAM and logs them ("finite check"). Nothing happens before an event. `STRATA_MIXED_FINITE_CHECK_AFTER_PROMPT=N`: the same once after the Nth prompt.
- `generate.cpp`, `mixed_split/.../keep_awake.hpp` (2026-12-31, branch `chat/keep-awake`, from the Mistral split, reports m0036 and m0037): `STRATA_MIXED_KEEP_GPU_AWAKE_EVERY_MS=X`, off without it. In the pipelined decode loop the last stage's card gets an empty kernel
  (vanilla's `gpu_noop`) every X ms while it has no window, for at most a second. An R9700 starts its next kernel 0.3 ms late after 2 ms of rest, 0.45 after 5. The first host card needs none: it waits for the front stage's rows in a kernel. The serial loop (1+1) is not changed.
  With `STRATA_DECODE_TIMING=1` a line per request says how often and how long the last card rested, with the option on or off. For tests: `awake=<ms>` in the file of vanilla's `STRATA_PIPELINE_SWITCH` changes it per request. Test: `test_keep_awake`. Measured in report 0196: windows 2.0 to 2.4% shorter on 1+2, 0.5 to 1.5% on two R9700s without the 4070, identical answers.
- `serve/server.py` (marked hook `mixed_split_stop_once`, 2026-12-31): for a config with `--front-exe`, a second Ctrl+C, SIGTERM or closed terminal during the stop only prints a line; vanilla ends the engine with SIGKILL then. Other configs are unchanged. Vanilla's own limits stay:
  QUIT, after 20 s SIGTERM, after 5 more SIGKILL. Test: `test_server_stop.py`.
- `settings.hpp`, `generate.cpp`, `serve/server.py` (marked line in `narrate_start`), 2027-01-01: our environment variables renamed (`.ai/SETTING_NAMES.md`), and at the start the host names every `STRATA_MIXED_` variable it does not know ("unknown setting ...: ignored"); the server repeats the line in its window. Test: `test_settings.py`, `test_unknown_settings`.
- `setup.py` (`mixed_split_config`), 2027-01-01: when the cards are chosen again, the settings setup wrote for the earlier cards go first (values equal to `MIXED_ENV`); a person's own values stay. Before, a folder changed from 1+2 to 1+1 or back kept them, without effect. Test: `test_other_cards_leave_no_settings_of_the_earlier_ones`.
- `setup.py` (`run_server`, split off from the end of `_start`), 2027-01-01, report 0198: for a config with `--front-exe` setup's process becomes the server (vanilla does this for Docker, `STRATA_EXECV`). As a child the server got SIGKILL 0.25 s after Ctrl+C from `subprocess.call`, in the middle of its stop. Other configs are unchanged. Test: `test_ctrl_c_lets_the_server_finish_its_stop`.
- `setup.py` (`hip_source_hash`), 2027-01-01, report 0198: the check for an outdated engine at a start and in an update counts the `mixed_split` sources for an engine with the split, as the build does. Before, every `./setup.sh` called a fresh engine outdated and recommended `./update.sh` (which then found it already built). Test: `test_a_start_does_not_call_a_fresh_engine_old`.
- `conversation_copy.hpp`, `conversation_snapshot.{hpp,cpp}`, `conversation_state.cpp`, `generate.cpp`, `mixed_split/.../swap_copy.hpp` (2027-01-02, reports 0203 and 0204): on HIP a parked conversation or checkpoint goes from ordinary memory
  to the card through two page-locked buffers of 4 MiB in turn, as the other direction has since 2026-11-19. Upstream does the same with one of 2 MiB since 0.2.37 (`642d27b6a`, #10402); its code is not taken over because it also changes the readback this fork already has.
  `STRATA_MIXED_PINNED_RESTORE=0` keeps the direct copy, for comparisons. `STRATA_MIXED_SWAP_CHECK=1` (off without it) compares the K/V on the card with the copy in RAM, byte by byte, after every park and restore, and logs one line per card ("swap check"); it only reports.
  When the guard for non-finite logits fires, the finite check now also looks at the K/V scales and the block index on the AMD cards, per attention layer, and names the tokens. Tests: `test_pinned_upload`, `test_kv_diff`.
