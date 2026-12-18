# Project rules

Read this file at the start of every turn. The collaboration protocol is `.ai/WORKFLOW.md` (version 1.6).

> **FIRST RULE — `HSA_ENABLE_SDMA=0` in EVERY run.** The only exception is the one the Human User recorded below
> ("Exception to the first rule"). SDMA has a known bug in the AMD driver. Every
> process that touches a GPU runs with `HSA_ENABLE_SDMA=0`: servers, engines, the front stage, vision helpers, test
> binaries and CTest (`mixed_split/tools/ctest_sdma_off.sh`), probes and one-off scripts. Every run config's `"env"`
> has `"HSA_ENABLE_SDMA": "0"`; setup writes it, `check_launch.py` refuses a config without it, and the tools refuse
> any other value in the shell. A run without it is invalid: its results are discarded and the report says so.

## What this project is

Strata-MixedGPU (`civcode/Strata-MixedGPU`, a fork of `Niko1221/Strata`): one model across an NVIDIA card (CUDA front
stage) and AMD cards (HIP host with vanilla's layer split). Public; users read `docs/MIXED_SPLIT.md`.

## Target configurations

**The design target is general: one or more NVIDIA cards and one or more AMD cards** (Human User, 2026-12-10). No
change may assume a particular count on either side. The CUDA process may run vanilla's layer split over its NVIDIA
cards and the HIP process over its AMD cards; the seam is always from the last CUDA stage to the first HIP stage.

Tested on the test machine, and every change is judged on both:
1. **One NVIDIA + one AMD card**: the configuration most people have; serial windows (`--pipeline-windows 0`, vanilla's
   rule for two stages) by default. It must decode faster than HIP-only on the same AMD card (one R9700 left idle);
   overlap that pays on one AMD card is backlog work (`.ai/STATUS.md`).
2. **One NVIDIA + two AMD cards** (the test machine as it is).

More than one NVIDIA card cannot be tested here with real cards; its code path is exercised with vanilla's same-card
split on the one NVIDIA card (`--front-arg --layer-split ... --front-arg --split-device 0`), and real multi-NVIDIA
setups wait for contributors' reports. The test machine's other specifics (the model and quantization, the narrow PCIe
link of the NVIDIA card, ROCm's `core-X.Y` folder) are test points, not design assumptions.

## Implementation contract

1. Use vanilla Strata code wherever possible. Add code only for CUDA/HIP interoperability.
2. A change to a vanilla file is a behaviour-preserving move or extraction, or the minimal hook the seam needs, inside
   `#if defined(STRATA_MIXED_SPLIT)` (`setup.py`: inside the marked `MIXED_SPLIT` block and hooks). No new scheduling,
   speculation, prefill, cache, sampling or synchronisation logic.
3. Builds without the option behave exactly as vanilla; HIP-only is plain vanilla with a native layer split.
4. One labelled divergence is carried in every build: the HIP pinned snapshot readback (`.ai/HARDENING.md`). "Vanilla"
   in points 3 and in `check_off_is_vanilla.py` means vanilla 0.2.15 plus that commit: commit `5481f5cfb` ("Carried divergence: …", the first on top of 0.2.15).
5. No new config structures: run configs and run scripts keep vanilla's keys and form.
6. A mixed launch config names exactly two builds of the same commit, one HIP (host), one CUDA (front stage), each
   with its own libraries (`check_launch.py`).
7. Numerical differences between CUDA and HIP are low priority.

## The second route: any order, any mix (Human User, 2026-12-18)

- **Goal:** every process a full stage of the loop, whatever the vendor (front stage on CUDA or HIP, any order), so
  one NVIDIA + one AMD card can overlap like vanilla's two-card split (`.ai/design/overlap-1plus1.md`: c3 plus option A
  in general form).
- **A parallel route,** on its own branch with its own design document; it does not take over the project. The main
  line (the setup fixes, the preview, the published benchmarks) keeps priority. No fixed budget while a path to the
  gain is in sight; a stage that shows the path does not lead there ends that path.
- **The condition for changing vanilla's scheduler or drafter placement on the main line:** one NVIDIA + one AMD
  card at least **20% faster** than the AMD card alone, in prompt speed or decode, ranges apart, at 16 and 32 GB, with
  the quick bench and the agent session. Borderline results (about 15-20%) are decided with the Human User. Below that,
  the route's changes stay on its branch.
- **The main line's bar (Human User, 2026-12-18, after report 0119):** 10%. "A ten percent increase compounds over
  days, weeks and months": MixedGPU 1+1 is worth pursuing on the main line where it is at least 10% faster than the AMD
  card alone, ranges apart. The 20% above stays the condition for changing vanilla's scheduler or drafter placement.
  Whether decode holds in long agent work is still open: the agent-session benchmark decides it, not the quick bench.

## Repository

| What | Where |
| --- | --- |
| Base | vanilla 0.2.15, `c77572806996349b49995e4f98d41b5294d36a21`. 0.2.16 read prompts 15-20% slower on 2x R9700 (report 0084), so the branch stayed on 0.2.15. The cause is not known: MMQ is not it (report 0107: on 0.2.15 the MMQ build reads prompts at the same speed; the fused int8 kernels run either way). Moving up is the next milestone |
| Working branch | `main` (until the preview is published: `release/mixed-split-preview`) |
| Full development history | the Human User's private repository; not pushed from here |
| Design and differences | `.ai/SEAM.md`, `.ai/DIVERGENCE.md`, `.ai/HARDENING.md`; RC criteria `.ai/RC.md` |

The engine is at the top level (`src`, `include`, `CMakeLists.txt`); the mixed split's subtree is `mixed_split/`
(namespace `strata::mixed_split`; called `hetero/` before 2026-11-19, as older reports say).

## Environment (test machine)

- Cards: NVIDIA RTX 4070 Ti SUPER (16 GB, sm_89) and two AMD Radeon AI PRO R9700 (gfx1201).
- HIP: ROCm at `/opt/rocm/core-10.1`, `-DCMAKE_HIP_ARCHITECTURES=gfx1201 -DSTRATA_PREFILL_MMQ=ON -DSTRATA_MMQ=OFF` (vanilla's; MMQ made no difference, report 0107).
- CUDA: 13.0 at `/usr/local/cuda-13.0` (`/usr/local/cuda` is 12.0 and cannot build 0.2.15; leave it), driver 580.
- The checkout's own `.venv`; build with 28 jobs.
- **One working directory:** `~/workspace/Strata-heterogeneous`. Further clones only where a handoff asks for them,
  under `out/handoff-NNNN/`; say so in the report.
- **Setup runs in an agent clone:** `STRATA_SETTINGS_FILE=<clone>/settings.json`, so setup's remembered settings stay
  in the clone; then `--data-dir ~/workspace/Strata-data` and `--gguf-dir` may be passed (they are remembered there
  only).
- The vanilla checkout `~/workspace/Strata` and the Human User's own run files are read-only: work on copies in `out/`.

## The Human User's word

An explicit instruction of the Human User in the agent's session overrides this file and the handoff for that turn
(Human User, 2026-12-17, after report 0108 stopped twice against a direct instruction). The agent states once, in one
line, which rule the instruction overrides and what the risk is, then does it without asking again, and quotes the
instruction in its report. Chat AI then brings lasting changes into this file.

**Exception to the first rule (the Human User, 2026-12-17), handoffs 0111 to 0115 only:** the three
`mixed_split/tools/park_stress.py --sdma on` rounds of 0111-0114 (in 0113 and 0114: `.ai/runs/park-011N.json`) and
the three `bench_set.py --sdma-on` benchmarks of 0115 ("First, measure what SDMA=0 actually costs ... => lets do that") run with `HSA_ENABLE_SDMA=1`, to find out whether the current code
still needs it ("can we recreate the exact circumstances but with our current code and try if it works now without
export HSA_ENABLE_SDMA=0"; "make it three rounds"). Nothing else changes: every other process keeps
`HSA_ENABLE_SDMA=0`, and the tools keep refusing another value.

## Storage locations

| Location | Holds | Agents |
| --- | --- | --- |
| The repository | code (harnesses and analysis scripts included), handoffs, reports, `.ai/DATA.md`, short summaries and configs a report refers to; no home paths, host name, boot IDs or other system details | per turn ownership |
| `out/` in the working directory (git-ignored) | run outputs: results, logs, traces, kernel log excerpts, crash evidence, copies of the Human User's files; `out/handoff-NNNN/` per turn, `out/shared/` for reused inputs | write only to their own handoff folder and `shared/`; delete nothing |
| Large inputs: `~/models/` and `~/workspace/Strata-data/` (packs, MTP drafter) | model files and Strata's data | read-only, used in place; exception: Strata's own setup and tools may write their small bookkeeping files there (for example the MTP check's `tensors/verified.json`); no model, pack or drafter file is changed, added or deleted |
| `~/workspace/strata-local-archive/` | the local archive up to 2026-12-17 (older recordings, incident evidence) | read-only |

The data manifest is `.ai/DATA.md`. Nothing a report refers to stays in `/tmp`.

## Hardware the runs use

The NVIDIA card (driver `nvidia`, `nvidia-smi`), the two AMD cards (driver `amdgpu`, `amd-smi`), their PCIe links
(`pcieport`, AER) and the NVMe drives the models are read from. The abnormal-state check below covers these.

## Project stage and hardware test budget

- Stage: **public preview** of the release candidate (Human User, 2026-12-10). `.ai/RC.md` holds the criteria.
- Budget: **up to 30 minutes of GPU time per handoff**, runs sequential, never two GPU jobs at once. A handoff may
  state a larger budget; Chat AI tells the Human User when it hands it over.
- Benchmarks: a replayable workload (the recorded session, or `tools/strata_bench.py`'s generated suite), at least 3
  runs per variant in alternating order, each from a fresh start; median and spread. Where the Human User asks for one
  run per configuration (a published benchmark set, or `strata bench run`, which fixes its own repeats), the handoff
  says so and one run is enough. Never compare a traced run with an
  untraced one. **The MTP drafter in every benchmark** (CUDA, HIP and mixed; `"drafting": "mtp"` in the run config;
  the Human User, 2026-12-17): vanilla's Auto picks DFlash2 on a layer split, which changes prompt speed by about 20%
  (report 0107). Check the drafter the engine reports (`/v1/engine` "drafting").

## Safety in every turn with GPU runs

- **After each GPU run**, check with `mixed_split/tools/after_run.py` (`begin` before the run, `end` after it; do not
  write your own check). It checks (`.ai/WORKFLOW.md`, Section 12):
  - the cards are still there: `nvidia-smi -L` lists the NVIDIA card, `amd-smi list` both AMD cards, and the boot ID
    is unchanged;
  - nothing the run started is still running (engines and servers by executable, never the checking shell);
  - the kernel log has no new error since the run started from the GPU drivers, the PCIe bus or storage:
    `journalctl -k -p err --since '<run start>'`, lines from `amdgpu`, `amdkfd`, `NVRM`/`Xid`, `pcieport`/AER, `nvme`,
    or `BUG:`/`Oops`/`general protection`/page faults. Display-engine timeouts (`REG_WAIT timeout` from
    `optc`/`dcn`/`dce`/`hubp`, a monitor output's timing controller) do not count.
- If a check **finds a symptom** (`after_run.py end` exit 1), or the machine reset: no further GPU runs in this turn. Stop what is still running cooperatively,
  save the log excerpt in `out/handoff-NNNN/`, finish the work that needs no GPU, and report `Stopped (safety)`. The
  stop lasts only for the turn; no stop, lock or marker files. The Human User decides how runs resume.
- **A check that cannot run is not a symptom** (exit 2: a wrong command, a missing tool): fix the cause and run the
  check again for the same run; stop only if it still cannot run, and report that as a tool error.
- **A failed run is not a safety stop:** a crash, an exception or `non-finite logits` with all three checks passing is
  a bug; debug it as usual, and report a `non-finite logits` line with its time and what ran.
- Warnings are not errors: `workqueue: ... hogged CPU` lines (`restore_userptr_worker`, `svm_range_restore_work`), the
  engine's `paused the GPU` lines and growing swap use are noted in the report, not a stop (background: the
  19 November crash case in `.ai/HARDENING.md`).
- `mixed_split/tools/chunk_sweep.py` and `bench_set.py` run these checks after each of their runs. **Benchmarks of
  run configs go through `bench_set.py`**: it puts `HSA_ENABLE_SDMA=0` and the MTP into each config copy itself.
- **Processes:** start servers and engines only through the tools in `mixed_split/tools/` or a script that calls
  `mixed_split_common.reset_ignored_signals()` first (a background shell job inherits SIGINT ignored). Never `&` or
  `nohup`, with two exceptions: `mixed_split/tools/park_rounds.py` and `bench_set.py` are started detached
  (`setsid nohup ... &`) so that no command timeout can end their runs (report 0112); they install their own SIGINT
  and SIGTERM handling, reset inherited ignored signals for what they start, and stop their runs cooperatively. Stop processes with `stop_cooperatively`
  (SIGINT and the drain, then SIGTERM); never SIGKILL, never a killing `subprocess` timeout, and never let an agent's
  command timeout end a GPU process: a GPU job that may outlast it goes through one of these two. Otherwise run each
  GPU job in the foreground; afterwards `pgrep -af 'strata|server.py'` shows nothing
  of it. If something survives SIGINT and SIGTERM, start nothing more and report it.
- Do not dispatch, enable or add GitHub Actions.
