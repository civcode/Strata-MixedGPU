# Project rules

Read this file at the start of every turn. The collaboration protocol is `.ai/WORKFLOW.md` (version 1.8).

> **FIRST RULE — `HSA_ENABLE_SDMA=0` in EVERY run.** SDMA has a known bug in the AMD driver. Every process that
> touches a GPU runs with it, and every run config's `"env"` has `"HSA_ENABLE_SDMA": "0"`; setup writes it and the tools
> enforce it. A run without it is invalid: its results are discarded and the report says so.
>
## What this project is

Strata-MixedGPU (`civcode/Strata-MixedGPU`, a fork of `Niko1221/Strata`): one model across an NVIDIA card (CUDA front
stage) and AMD cards (HIP host with vanilla's layer split). Public; users read `docs/MIXED_SPLIT.md`.

## Target configurations

**The design target is general: one or more NVIDIA cards and one or more AMD cards** (Human User, 2026-12-10). No
change may assume a particular count on either side. The CUDA process may run vanilla's layer split over its NVIDIA
cards and the HIP process over its AMD cards; the seam is always from the last CUDA stage to the first HIP stage.

Tested on the test machine, and every change is judged on both:
1. **One NVIDIA + one AMD card**: the configuration most people have; serial windows (`--pipeline-windows 0`, vanilla's
   rule for two stages) by default.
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

## The target (Human User, 2026-12-21)

- **Mixed split 1+1, at 16 GB and 32 GB on the AMD card, clearly outperforms the 4070 alone.** In general a mixed split
  must beat a single card in every case, on the same CPU settings. An all-over improvement is faster prompt reading
  with decode on par (the Human User, 2026-12-21); on par = inside one session's spread (report 0123: about 1-3%).
- Where the model fits on one card, the split must not lose either (fall back to one card, as vanilla's
  `split_skip_if_fits` does).
- **Status 2026-12-24 (report 0174, nine slices, against the 4070 alone):** 16 GB: decode on par (+1.2%), prompts 2.3 times as fast; 32 GB: decode +10.8%, prompts 3 times as
  fast, ahead on every slice. Against one whole R9700 not measured on this engine.
- Status 2026-12-21: prompt reading is ahead at 16 GB (+21 to +139%, report 0133). Agent decode (pi effective 35/65)
  against the 4070 alone (112.4, report 0133, another night): 1+1 16 GB 107.5-110.4 (behind), 32 GB 118.7-120.8
  (+6-7%, not yet clearly ahead; report 0147). On the same replay (report 0150) 1+1 16 GB is ahead: decode +14-15%,
  prompts +70-74%. On the pi benchmark's own recorded session (report 0151): prompts +126-129%, decode -4.5% (`g4`) /
  -9.2% (`c3r`): not yet on par there. Qwen4 and other models that fit on one card are out of scope for now.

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
| Base | vanilla 0.2.15, `c77572806996349b49995e4f98d41b5294d36a21`; moving up is the next milestone |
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
- **One working directory:** `~/workspace/Strata-heterogeneous`. Further clones go under `out/handoff-NNNN/`.
- **Setup runs in an agent clone:** `STRATA_SETTINGS_FILE=<clone>/settings.json`, so setup's remembered settings stay
  in the clone; then `--data-dir ~/workspace/Strata-data` and `--gguf-dir` may be passed (they are remembered there
  only).
- The vanilla checkout `~/workspace/Strata` and the Human User's own run files are read-only: work on copies in `out/`.

## The Human User's word

An explicit instruction of the Human User in the agent's session overrides this file and the handoff for that turn
(`.ai/WORKFLOW.md`, Section 3, "Precedence").

## Storage locations

| Location | Holds | Agents |
| --- | --- | --- |
| The repository | code (harnesses and analysis scripts included), handoffs, reports, `.ai/DATA.md`, short summaries and configs a report refers to; no home paths, host name, boot IDs or other system details | per turn ownership |
| `out/` in the working directory (git-ignored) | run outputs: results, logs, traces, kernel log excerpts, crash evidence, copies of the Human User's files; `out/handoff-NNNN/` per turn, `out/shared/` for reused inputs | delete nothing, except the `pi-agent` folders (below) |
| Large inputs: `~/models/` and `~/workspace/Strata-data/` (packs, MTP drafter) | model files and Strata's data | used in place; agents do not change or delete files there |
| `~/workspace/strata-local-archive/` | the local archive up to 2026-12-17 (older recordings, incident evidence) | agents do not change or delete files there |

The data manifest is `.ai/DATA.md`.

## Hardware the runs use

The NVIDIA card (driver `nvidia`, `nvidia-smi`), the two AMD cards (driver `amdgpu`, `amd-smi`), their PCIe links
(`pcieport`, AER) and the NVMe drives the models are read from. The abnormal-state check below covers these.

## Project stage and hardware test budget

- Stage: **public preview** of the release candidate (Human User, 2026-12-10). `.ai/RC.md` holds the criteria.
- Budget: **up to 30 minutes of GPU time per handoff**, runs sequential, never two GPU jobs at once. A handoff may
  state a larger budget; Chat AI tells the Human User when it hands it over.
- Benchmarks: at least 3 runs per variant in alternating order, each from a fresh start; median and spread. Where the
  Human User asks for one run per configuration, one run is enough. Never compare a traced run with an untraced one.
- **Replays of a recording (the Human User, 2026-12-21; 2026-12-22):** one run per config, with the reference config
  first and last in the session (it shows drift). A replay averages over its requests: in reports 0150-0153 two runs
  of a config differed by about 1% (up to 6%), and one run gave every conclusion of 5% or more.
  **Every handoff fixes its runs in advance, so its time is known:** no run is added during a handoff because of a
  result, and there are no waits between runs (no cool-downs: the Human User, 2026-12-22: the cards cool down within
  seconds; the temperatures at each start are recorded, and the reference first and last shows the drift). A config within about 3% of the reference is reported as undecided; repeats, where they matter, are a
  later handoff's fixed plan. Differences that small are not compared across sessions (`c3`: 145.8 in report 0152,
  143.9 in 0153).
  **Which recording (confirmed by report 0157; the development slice `session-0156a` late, `--start 66 --limit 42`):** `session-0156a/b/c` (report 0156,
  `.ai/DATA.md`), three slices each (early, middle, late). The segments are reported separately, never averaged: the
  early ones start from a short context, middle and late run at about 150-240K. Development: one fixed slice per
  config (the one whose ranking best matches all nine in the replay test). Confirmation (final candidates, published
  figures): all nine slices; solid when the three recordings rank it the same way.
  **Two slices, two jobs** (the Human User, 2026-12-23):
  - **Naming the prompt figure of a replay (the Human User, 2026-12-24):** "Prompts, average of all, tok/s", never just "Prompt, tok/s": it is every newly read token over
    all reading time, so many short prompts with a fixed cost each. Give the reading time in seconds beside it; single long prompts (quick bench) keep their length as label.
  - **Decode speed (the Human User, 2026-12-25):**
    1. Measured and compared are the three phases of his script (`phase_tps.py`): **thinking, tool calls and answering, in tok/s**, each its tokens / its seconds. No overall or weighted value in a table or a comparison.
       Answering stands with its number of tokens; agent sessions have under 1% of it (618 of 89,140 tokens in his), and with fewer than 1,000 tokens it is shown but not compared.
    2. Setups are compared on the same work: the same slices of the same recordings.
    3. The evaluation may say in a sentence what this means in use, always for the same two sessions, by **tokens / seconds** (the Human User, 2026-12-25: "Tokens / seconds is the correct way"): "a session with 30% of its tokens in thinking and
       70% in tool calls effectively writes X tok/s, one with 50/50 Y tok/s"; X = 1 / (0.3 / thinking + 0.7 / tool calls). 0.3 x thinking + 0.7 x tool calls is not used: it holds for shares of the writing time only and gives too much for shares
       of the tokens. It is calculated, not measured, and the text says so. Answering, under 1%, is left out; for chat without tools it is measured on its own.
  - **Session time and speedup (the Human User, 2026-12-24):** every report with replays shows both, from `replay_session.py summary ... --ref nv`. The session time is for the same number of written tokens
    in every setup (the recording's), because setups write up to a fifth more or less in a replay; the speedup includes the agent's pauses. A stated speedup is the median over the nine
    slices with its range; one slice is named as one slice. **Only from replays run with `--as-live` (report 0180: within 1.1% of
    the live session's total).** Without it a replay reads 2.2 to 2.8 times the new tokens of the recorded session: decode is not affected, session time and speedup are too large, and its prompt
    average cannot be compared with one from `--as-live`.
    **Replays run with `--as-live --length own --sampling recorded` (report 0185):** pi's own answer limit and sampling. Against the three live sessions they were recorded from: thinking +0.4 / +1.1 / -2.3%, tool calls -0.6 / -0.3 / +0.8%,
    new tokens -0.2%, reading +1 to +3%. The share of thinking and the number of tokens scatter from run to run, so compare the phases. Greedy replays with answers limited to the recorded length (all before 2026-12-25) wrote thinking 9 to 15% too fast on
    1+2 and cut some of it short: their comparisons between setups on one slice stand, their absolute speeds do not.
  - **The default configuration of 1+2 is `c3df14-32`** (the Human User, 2026-12-25), for tests, setup and documentation: layers 0-13 with the drafter on the 4070, 14-31 and 32-47 on the R9700s, the 4070 a pipeline stage of its own.
    The tested file is report 0174's `b-late-12`; published as `mixed_split/configs/iq3_xxs-c3df14-32.example.json`. Not `12-live` (split 31, reports 0180 to 0186) and not `strata-iq3_xxs-mixed-maxperf.json`. A test does not change the
    configuration without the Human User knowing: a handoff that uses another one says so in its objective.
  - **The development slice, `session-0156a` late** (`--start 66 --limit 42`): for comparing configs. Report 0157
    chose it because its differences between configs lie closest to the medians over the nine slices. Its absolute
    rates are low (49% thinking, a long context): about 5% below the typical slice in decode.
  - **The recording's mix is not the replay's (Chat AI, 2026-12-25, from report 0157):** the agent-session slice has 27.6% thinking in the recording, but only about 15% when 1+2 replays it, because the replay's answers are its own
    and shorter. Its overall decode speed is therefore flattered and must not be set against a live session with 27% thinking; compare thinking with thinking and tool calls with tool calls.
  - **The agent-session slice, `session-0156b` late** (`--start 110 --limit 73`, warm-up first): the slice that most
    truthfully represents an agentic work session, for the absolute figures we state. Its mix (27.6% thinking, 72.2%
    tool calls) matches the Human User's live sessions (24-31% thinking), and its rate agrees with them
    (`c3df14-32` 147.9 tok/s in report 0157; his live session 146.2, STATUS). Stated beside it: the median over the
    nine slices and the thinking-heavy start of a session, and for the 1+1 gap both its own value and the nine-slice
    median (report 0157: -3.9% on this slice, -6.8% over the nine). `session-0151` and the older
  recording are retired for new work: their results compare only with each other.
  **The MTP drafter in every benchmark** (`"drafting": "mtp"`; the Human User, 2026-12-17): check the drafter the
  engine reports.
- **Quick benches for development run with `--think`** (`--bench "... --think"`; the Human User, 2026-12-20). Without
  it the suite runs thinking off, the server then adds the model card's instruct sampling (`presence_penalty 1.5`), and
  a pipelined config decodes serially (report 0138): earlier quick-bench decode numbers of pipelined configs were
  serial decode, and none is comparable with a `--think` run. Prompt numbers are unaffected. Published benchmarks: open
  (the community benchmark's default is without `--think`); the Human User decides.
- **Development iterations use the quick bench** (`bench_set.py --tool quick`: fixed prompts, chat and agent decode),
  with `STRATA_SPLIT_TIMING` where the question is where a window's time goes, and the system probe for per-card
  utilisation and power. **Agent runs (pi sessions) only when the Human User asks for them explicitly**, once the
  development has converged (the Human User, 2026-12-20). GPU power and utilisation show how busy each card is: more
  power is not a cost (the Human User, 2026-12-21: energy per token is not his concern), it is a sign of better
  scheduling, as long as tok/s rises with it (wasted or waiting work also draws power: report 0146's c3 drew more
  at equal tok/s).
- **J/tok (rule of the Human User, 2026-12-25):** the total energy of a test divided by the tokens it wrote.
  1. **Record** the power of the CPU package and of every card in use, four times a second (`system_probe.py`).
  2. **Add it up:** power times time over all samples of the test. Active cards count in full, their idle draw too; cards not in use do not count.
  3. **Subtract the CPU's base draw:** the average W of an idle minute with no model loaded, times the duration of the test. Measured on the same machine before a series.
  4. **Divide by the tokens written** in the test, the actual number, not the recorded one.
  - **The test** runs from the first timed request to the end of the last: reading and pauses are in it; loading, the warm-up and the untimed requests of `--as-live` are not. Live sessions or `--as-live` replays only.
  - **Shown as** one value with two decimals, from each run's own samples, never from averages in a report; over several runs the median and the range. No second column with the base draw, but this footnote:
    "\* The CPU's base draw of N W (measured idle, no model loaded) is subtracted, because the tokens do not cause it. Cards not in use are not counted." The 16 GB setup is marked as simulated.
  - **Limits:** no RAM, mainboard or power supply losses, so not comparable with figures from a wall socket. A replay writes fewer tokens than the recording and reads as much, which makes its value too high, more
    for slow readers (Chat AI's estimate from report 0180: 10% for the 4070 alone, 5% for 1+2); say so where a table is from replays. Reports up to 0180 counted every card and the whole CPU package.
- **1+2 against 2x R9700, prompt reading (the Human User, 2026-12-22):** about 10% behind is acceptable. His own
  benchmark set (2026-12-17, `~/workspace/Strata-benchmark`, `bench.sh --long`; older engines, no
  `HSA_ENABLE_SDMA=0` in the AMD-only configs) has 2x R9700 at 3,275 / 4,780 / 5,543 tok/s for 4K / 16K / 32K, against
  report 0161's `c3df14-32` 2,928 / 4,496 / 5,066 (-6 to -11%).
- **Balance and fan noise count too (the Human User, 2026-12-22).** In 1+2 one R9700 runs hot and its fan gets loud.
  A config with somewhat lower tok/s but a more even power load across the cards and a quieter fan is a valid option
  to offer, not a loss to discard (his records: `layer-split=34` decoded about 5% below `auto` in a live session, with
  the second R9700 quieter). Configs that move load between cards report, per physical card (PCI address): power,
  junction temperature and fan duty / RPM, beside tok/s.
- **Quiet mode for 1+2 (the Human User, 2026-12-23: "lets document this setting as a silent mode"):** `c3df14-32` with
  `--pipeline-windows 0 --mtp-max-t 4` (report 0170): 113 against 138 tok/s decode, 288 against 425 W on the three cards, the first
  R9700's fan at 27% instead of 41%. In `docs/MIXED_SPLIT.md` (Tuning).

## Safety in every turn with GPU runs

- **After each GPU run:** `mixed_split/tools/after_run.py` (`begin` before the run, `end` after it). Exit 1 is a symptom:
  no further GPU runs in this turn, stop what still runs cooperatively, save the log excerpt in `out/handoff-NNNN/`,
  finish the work that needs no GPU, and report `Stopped (safety)`. Exit 2 means the check itself could not run: fix
  that and check again. A crash, an exception or `non-finite logits` with a normal check is a bug, not a safety stop.
- Warnings are not errors: `hogged CPU` lines, the engine's `paused the GPU` lines and swap use are noted in the
  report.
- **GPU jobs** start through the tools in `mixed_split/tools/`; benchmarks of run configs through `bench_set.py`, which
  writes `HSA_ENABLE_SDMA=0` and the MTP into each config copy and runs the after-run check. Jobs that may outlast an
  agent's command timeout are started detached through `bench_set.py` or `park_rounds.py`.
- **Memory pressure:** long GPU jobs run in a separate transient user service (not the terminal's scope), with
  `bench_set.py --no-thp` and a memory-pressure watchdog that stops the run cooperatively when system-wide memory PSI
  `full avg10` stays at **40% or more for 10 seconds**. That is still before systemd-oomd's own limit (50% for 20
  seconds), which killed report 0128's first attempt; short spikes while an arena loads and the page cache is pushed
  out pass (report 0133 was stopped by a 3-second spike at 35.65% under the earlier 30% / 3 s). No separate
  free-RAM check before a run; report `MemAvailable` and swap from the system probe instead.
- **pi benchmarks:** each run's `pi-agent` folder is a working copy of pi's agent folder, with pi's npm modules (about
  1 GB) and a copy of `auth.json`. When a turn's benchmarks are finished, delete every `pi-agent` folder under
  `out/handoff-NNNN/` (`find out/handoff-NNNN -type d -name pi-agent -prune -exec rm -rf {} +`); the results next to
  them stay.
- **Never SIGKILL a GPU process.** Stop it with `stop_cooperatively` (SIGINT, then SIGTERM). If it survives both, start
  nothing more and report it.
