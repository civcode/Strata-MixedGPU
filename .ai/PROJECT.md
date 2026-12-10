# Project rules

Read this file at the start of every turn. The collaboration protocol is `.ai/WORKFLOW.md` (version 1.4).

> **FIRST RULE — `HSA_ENABLE_SDMA=0` in EVERY run, no exceptions.** SDMA has a known bug in the AMD driver. Every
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
1. **One NVIDIA + one AMD card, with overlapping windows**: the configuration most people have; it must decode faster
   than HIP-only on the same AMD card (one R9700 left idle).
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

## Repository

| What | Where |
| --- | --- |
| Base | vanilla 0.2.15, `c77572806996349b49995e4f98d41b5294d36a21`. Later releases are slower on the AMD cards (cause unknown); moving up is the next milestone |
| Working branch | `main` (until the preview is published: `release/mixed-split-preview`) |
| Full development history | the Human User's private repository; not pushed from here |
| Design and differences | `.ai/SEAM.md`, `.ai/DIVERGENCE.md`, `.ai/HARDENING.md`; RC criteria `.ai/RC.md` |

The engine is at the top level (`src`, `include`, `CMakeLists.txt`); the mixed split's subtree is `mixed_split/`
(namespace `strata::mixed_split`; called `hetero/` before 2026-11-19, as older reports say).

## Environment (test machine)

- Cards: NVIDIA RTX 4070 Ti SUPER (16 GB, sm_89) and two AMD Radeon AI PRO R9700 (gfx1201).
- HIP: ROCm at `/opt/rocm/core-10.1`, `-DCMAKE_HIP_ARCHITECTURES=gfx1201 -DSTRATA_PREFILL_MMQ=ON -DSTRATA_MMQ=ON`.
- CUDA: 13.0 at `/usr/local/cuda-13.0` (`/usr/local/cuda` is 12.0 and cannot build 0.2.15; leave it), driver 580.
- The checkout's own `.venv`; build with 28 jobs.
- **One working directory:** `~/workspace/Strata-heterogeneous`. No further worktrees or clones without saying so in
  the report, and remove them before the turn ends.
- **Local archive** for everything that stays out of the repository (raw logs, traces, recordings, core dumps, kernel
  logs, incident evidence): `~/workspace/strata-local-archive/`. Committed: short summaries and tables only, with no
  home paths, host name, boot IDs or other system details.
- The vanilla checkout `~/workspace/Strata` and the Human User's own run files are read-only: work on copies.
- Reference run config: the Human User's IQ3_XXS mixed config (`docs/MIXED_SPLIT.md`, Performance); the recorded
  agent session for replays is in the local archive (`recordings/session-20261123T170506Z.jsonl`).

## Project stage and hardware test budget

- Stage: **public preview** of the release candidate (Human User, 2026-12-10). `.ai/RC.md` holds the criteria.
- Budget: **up to 30 minutes of GPU time per handoff**, runs sequential, never two GPU jobs at once. A handoff may
  state a larger budget; Chat AI tells the Human User when it hands it over.
- Benchmarks: replays of the recorded session, at least 3 runs per variant in alternating order, median and spread.
  Never compare a traced run with an untraced one.

## Safety in every turn with GPU runs

- **Baseline** before the first GPU run: the kernel lines since boot that match the record signals, `coredumpctl list`
  since boot, swap use (`free -m`), the boot ID. The same after the last run. After any pause in a turn, check the boot
  ID before the next run.
- **Stop signals** count only when they appear **after the baseline** (during or between the turn's runs). Then end
  the run cooperatively at once, and the handoff: report `Stopped (safety)`.
  - kernel lines matching `gfxhub|GCVM|page fault|segfault|general protection|Bad page|Bad swap|Oops|BUG:|rcu.*stall|
    amdgpu.*(fault|reset|timeout|hang)|ring .* timeout|MES failed|Xid|NVRM`, except the display-engine lines named
    below;
  - a `non-finite logits` line from the engine; a crash outside the run; a reboot.
- **Record signals** (report with their times; they do not stop a run):
  - every matching line already in the baseline (from boot or before the turn), including NVIDIA driver-load `NVRM`
    lines and AMD initialization lines. **Exception:** a baseline line showing a fault on the compute or memory path
    (`gfxhub|GCVM|page fault|Bad page|Bad swap|Oops|BUG:|ring .* timeout|Xid`) means the machine already had a fault
    since boot: start no GPU run, report `Stopped (safety)`, and the Human User decides (usually a reboot first);
  - display-engine timeouts at any time: `REG_WAIT timeout` from `optc`/`dcn`/`dce`/`hubp` (a monitor output's timing
    controller, not the compute or memory path);
  - `amdgpu|workqueue:.*\[amdgpu\]|restore_userptr_worker|svm_range_restore_work|MES`, the engine's `paused the GPU`
    lines, and growing swap use. Background: the 19 November crash case in `.ai/HARDENING.md`.
- **After a safety stop** the next handoff states the Human User's decision on GPU runs. No stop-marker files: agents
  do not create them, and a file left by an earlier turn is not a stop signal.
- **Processes:** start servers and engines only through the tools in `mixed_split/tools/` or a script that calls
  `mixed_split_common.reset_ignored_signals()` first (a background shell job inherits SIGINT ignored). Never `&` or
  `nohup`. Stop them with `stop_cooperatively` (SIGINT and the drain, then SIGTERM); never SIGKILL, never a killing
  `subprocess` timeout. Run each GPU job in the foreground; afterwards `pgrep -af 'strata|server.py'` shows nothing
  of it. If something survives SIGINT and SIGTERM, start nothing more and report it.
- Do not dispatch, enable or add GitHub Actions.
