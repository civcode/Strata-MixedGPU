# Mixed split: one model on an NVIDIA card and AMD cards together

**Experimental preview.** This fork of [Strata](https://github.com/Niko1221/Strata) splits one model across GPUs of
both makes. The model's first layers run on an NVIDIA card, in a CUDA engine called the *front stage*. The remaining
layers run on one or more AMD cards in the HIP engine. With more than one AMD card, vanilla Strata's layer split
shares those layers between them. The two engines run as separate processes on the same PC and pass each token's
state through shared memory.

Vanilla Strata drives the cards of one make only. If your PC has an NVIDIA card next to AMD cards, the mixed split puts
the NVIDIA card's VRAM and compute to work on the same model instead of leaving it idle.

- Base: vanilla Strata **0.2.15**. Later vanilla releases were slower on the AMD cards of the test machine, and the
  cause is not known yet, so this preview stays on 0.2.15. Moving to a current vanilla release is the next milestone.
- Linux only, built from source.
- With the mixed split switched off, the engine is vanilla 0.2.15 plus one documented change (see
  [What differs from vanilla](#what-differs-from-vanilla)).

## Tested setup

Everything here has been tested on **one machine only**. Other cards, drivers or models may work, or may not.
The full description of that machine, its daily configuration and its results: **[TEST_SETUP.md](TEST_SETUP.md)**.
The NVIDIA card sits on a narrow link (PCIe 4.0 x4 over OCuLink); no wider link was tried, so results there may differ.

| | |
| --- | --- |
| NVIDIA | ASUS GeForce RTX 4070 Ti SUPER, 16 GB (sm_89), connected over OCuLink from the first M.2 slot (PCIe 4.0 x4); driver 580; CUDA toolkit 13.0 |
| AMD | 2× Gigabyte Radeon AI PRO R9700, 32 GB each (gfx1201), each on PCIe 5.0 x8; ROCm 10.1 |
| CPU | AMD Ryzen 9 9950X (16 cores) |
| Mainboard | ASUS ProArt X870E-Creator WiFi, BIOS 2503 |
| Memory | 64 GB DDR5-5600 (Crucial, 2× 32 GB, CT2K32G56C46U5) |
| System | Ubuntu 24.04, Linux 7.0, 16 GB swap |
| Model | Qwen3.8-Flash-Next, IQ3_XXS (main testing) and Q2_0 |
| Workload | a coding agent: 256K context, several compactions per session, tool-call pruning |

## Performance

**Whole agent sessions, against the NVIDIA card alone** (2026-12-24, [report 0174](../.ai/reports/report-0174.md)). Three recorded
coding-agent sessions with contexts of up to 240K tokens, replayed in nine slices of about 10 minutes; medians over the nine, one run
each. RTX 4070 Ti SUPER and R9700s, IQ3_XXS:

| | Decode, tok/s | | Prompts, average over all of a session, tok/s | |
|---|---:|---|---:|---|
| RTX 4070 Ti SUPER alone | 111 | | 511 | |
| + one R9700 limited to 16 GB | 113 | +1%: no measurable difference | 1,196 | +127% |
| + one R9700, 32 GB | 125 | **+11%** (+8 to +16) | 1,594 | **+198%** |
| + two R9700s | 144 | **+29%** (+23 to +35) | 1,964 | **+278%** |

How much sooner a whole session is done is not stated here yet: a replay reads more than twice the new tokens of the recorded session, because the
model's own answers differ from the recorded ones and are read again as text. The prompt figure is every newly read token of a session over all the time spent reading. It is low because the requests mostly add a few hundred to a
few thousand tokens, and each has a fixed cost. A single long prompt is read
at about 7,100 tok/s on all three cards, up to the full 256K context, and at about 3,700 tok/s with one R9700 at 16 GB (128K). The limit to
16 GB is a simulation on a 32 GB card, and those runs kept fewer of the context's K/V cells in VRAM (4,096 per layer) than a real 16 GB card would
(32,768; [report 0177](../.ai/reports/report-0177.md)): they will be measured again. Setup writes these settings, with small differences that cost no measurable speed
([report 0176](../.ai/reports/report-0176.md)): its own VRAM reserve on the AMD cards (700 MiB, measured with 500) and no `HIP_FORCE_DEV_KERNARG=0`.

The configuration of the last row, with two R9700s, is called **`c3df14-32`** in the reports, and setup writes it for these cards:

| | |
|---|---|
| RTX 4070 Ti SUPER | layers 0 to 13 with all their 7,168 experts, and the drafter |
| First R9700 | layers 14 to 31 with all their 9,216 experts |
| Second R9700 | layers 32 to 47 with all their 8,192 experts, and the output head |
| Layer split | `"layer_split": "32"`, `--front-layers 14` |
| Decode | `--pipeline-windows 2 --spec 5 --mtp-max-t 2 --mtp-window 16384 --spec-min-p 0.5` |
| `"env"` | `HSA_ENABLE_SDMA=0`, `STRATA_MTP_STAGE0=0`, `STRATA_MIXED_FRONT_DRAFTER=1`, `STRATA_MIXED_C3=1`, `STRATA_MIXED_CHAIN_GATE=1`, `STRATA_MIXED_FRONT_PRIO=1` |
| VRAM left after loading, 256K context | 0.5 / 9.4 / 10.1 GiB |

The whole file with placeholders for the paths: [`iq3_xxs-c3df14-32.example.json`](../mixed_split/configs/iq3_xxs-c3df14-32.example.json).

**Earlier results,** with an earlier configuration: 15 layers on the NVIDIA card and the drafter on the second R9700. A 15-minute coding-agent session (IQ3_XXS)
ran at **146 tokens per second** of decoding over the whole session, 163 while writing tool calls, with 83.6% of drafts
accepted. Details and the speed
per phase: [TEST_SETUP.md](TEST_SETUP.md#results).

Speed depends strongly on the task, because thinking, answering and writing tool calls run at different speeds.
Single live sessions vary by about ±7%.

With **one R9700**, three short IQ3_XXS text runs at a 32K context limit gave a median of **116 decode tok/s** with
MixedGPU (RTX 4070 Ti SUPER + R9700), versus **90 tok/s** on the R9700 alone. Median prompt reading was about
**1,305 vs 899 tok/s** for a 1,421-token prompt. These are short-run results, not long agent sessions.
See [report 0099](../.ai/reports/report-0099.md) for the serial-window results. In the follow-up with penalties off,
the experimental **pipelined** decode on the same pair reached a median of **146 vs 138 tok/s** for three short requests (prose, Python
and counting). It was faster for Python and counting but slower for that prose prompt. See
[report 0100](../.ai/reports/report-0100.md) for the ranges and the settings. Setup uses serial windows with one AMD card, vanilla's own choice for two stages.

Settings of the earlier results: the developer's own config up to December 2026, in daily agent use for two weeks without failures. It is published with
placeholders for the paths as [`mixed_split/configs/iq3_xxs-mixed.example.json`](../mixed_split/configs/iq3_xxs-mixed.example.json).
The options that matter for speed:

```text
--spec 5 --mtp-max-t 2 --spec-min-p 0.5 --mtp-window 16384 --pipeline-windows 2
--vram-reserve-mib 700 --front-layers 15 --front-arg --vram-reserve-mib --front-arg 450
```

with `"layer_split": "auto"` for the AMD cards, `--mmap-experts`, `--kv int8`, a 256K context, and in `"env"`:
`HSA_ENABLE_SDMA=0`, `STRATA_SPLIT_OVERLAP=1`, `STRATA_PIPELINE_AUTO=0`, `STRATA_MTP_STAGE0=0`,
`HIP_FORCE_DEV_KERNARG=0`, `GPU_MAX_HW_QUEUES=4`.

## Before you start: two rules for your system's safety

1. **`HSA_ENABLE_SDMA=0` in every run.** The AMD driver's SDMA copy engine has a known fault that showed up as GPU page
   faults on the test machine. Setup writes `"HSA_ENABLE_SDMA": "0"` into the model's run config, and the project's
   launch check refuses a config without it. Do not change it, and do not export `HSA_ENABLE_SDMA=1` in your shell.
2. **Stop the server with Ctrl-C and let it finish.** It saves state and releases the GPUs on the way out. Do not use
   `kill -9` on a running engine: a GPU process killed by force can leave the driver in a bad state.

Also keep swap enabled and some RAM free. Unless the cards hold every expert, the host and the front stage share one copy of the
model's experts in RAM: the server makes a shared expert arena for both (Linux; about the size of the experts, as for one engine). If it
cannot, it falls back to reading the experts through the file cache (`--mmap-experts`), which is much slower when the
AMD card holds only part of the experts.

## Install

You need at least one card of each make, the NVIDIA driver, and the AMD `amdgpu` driver with ROCm
(see vanilla's [docs/AMD_HIP.md](AMD_HIP.md)). Setup installs the CUDA toolkit for the front stage if it is missing,
as it does for an NVIDIA engine.

```sh
git clone https://github.com/civcode/Strata-MixedGPU.git
cd Strata-MixedGPU
./setup.sh --setup
```

**Where is your ROCm?** Setup uses the ROCm in `/opt/rocm`, or the one `ROCM_PATH` names. If yours is elsewhere, for
example ROCm 10 in `/opt/rocm/core-10.1`, name it, or setup will not find it and downloads AMD's ROCm packages into the
checkout instead (about 10 GB):

```sh
ROCM_PATH=/opt/rocm/core-10.1 ./setup.sh --setup
```

On the test machine ROCm 10.1 is in `/opt/rocm/core-10.1`, and `/opt/rocm` leads to the same files, so setup finds it
either way.

On a PC with NVIDIA and AMD cards, the first question offers MixedGPU as a third answer, and with two or more AMD
cards also a fourth:

```text
  1) NVIDIA: ...
  2) AMD: ...
  3) MixedGPU: <NVIDIA card> + 2x <AMD card>, one model on all three   (experimental - docs/MIXED_SPLIT.md)
  4) MixedGPU: <NVIDIA card> + <AMD card>, one model on both   (experimental; another AMD card: --gpu N)
Which cards? [1]:
```

Answer `3` for the NVIDIA card and every AMD card, `4` for the NVIDIA card and the first AMD card. Setup asks how many layers go on the NVIDIA card (on a 16 GB card without a display 14 beside AMD cards of 16 GB or more, 15 beside a smaller one; one fewer
if it drives a display; scaled by its VRAM), then continues
with vanilla's questions: the model, the context, pictures, and so on. It compiles two engines from this checkout:

- the HIP engine with the mixed split built in, into `engine/`, with llama.cpp's MMQ prompt kernels as in the tested
  build (vanilla setup leaves them out);
- the CUDA front-stage engine, into `engine-front/` (10 to 20 minutes, once).

Without questions: `./setup.sh --setup --backend mixed_split --yes`, plus any of vanilla's options.

**Choosing the AMD cards.** The NVIDIA card always runs the front stage; the options choose the AMD side. AMD cards are
numbered as setup lists them ("Your AMD GPUs: GPU 0: ..."):

```sh
./setup.sh --setup --gpu 0        # the NVIDIA card + AMD card 0
./setup.sh --setup --gpu 1        # the NVIDIA card + AMD card 1
./setup.sh --setup --gpus 0,1     # the NVIDIA card + AMD cards 0 and 1 (what answer 3 takes with two AMD cards)
```

With one AMD card, setup writes `"gpu": 0` (one number) and no layer split, and `--pipeline-windows 0`; with two or
more, a list, a layer split (`"32"` for the tested cards, model and 14 layers, otherwise `"auto"`) and `--pipeline-windows 2` (see Tuning). If the AMD cards sit in slots of
different speed, take the faster one for a single card: the hand-off and expert loading go through its link.
Already have the model? See the next section: setup downloads nothing it can find. Add `--vision no` for text only
and `--no-start` to install without starting.

## Use model files you already have

Setup never downloads a model file it can find and verify. For the mixed split it also **asks before it downloads**:
when the model files are not in its data folder, it asks for the folder they are in, and you answer with a path (or
press Enter to download). Which case is yours:

**1. You already run vanilla Strata from source on this PC.** Name its data folder (the prepared pack and the draft
layer are there, usually also the model files):

```sh
ROCM_PATH=/opt/rocm/core-10.1 ./setup.sh --setup --data-dir ~/workspace/Strata-data
```

Naming it matters: without `--data-dir`, setup uses the data folder it remembers (`data_dir` in
`~/.config/strata/settings.json`), or else a new `Strata-data` next to this checkout, and it **moves** model files it
finds in other Strata folders on the same drive into that folder. With `--data-dir` pointing at your existing folder,
nothing is moved out of it.

**2. You have the GGUF files from somewhere else** (a Hugging Face download, the Strata desktop app's model library,
another program, or outside vanilla's data folder). Answer setup's question with their folder, or name it up front;
the folder must hold every part of the model, with the files' original names:

```sh
./setup.sh --setup --backend mixed_split \
    --family qwen --model IQ3_XXS --gguf-dir /path/to/folder-with-the-gguf-files
```

Use the `--model` that matches your files. Setup checks each file against its published SHA-256 and uses it in place;
a file that does not match is reported and left alone. It then builds Strata's pack from the files (this takes a while
and needs disk space) and fetches only what the folder does not have, such as the MTP draft layer (about 5 GB). The
desktop app shows where its model library is; `strata models list` prints it in the Terminal.

**3. You already have a vanilla run config for the model** (`strata-<model>.json` from vanilla's source setup) and
build the engines yourself: `mixed_split/tools/make_mixed_config.py` turns it into a mixed-split config that reuses all
its paths. This is the route the developer uses; the tool's description at the top of the file says how.

## Build by hand

Setup builds both engines with the options of the tested build (below), so most people do not need this. It is for
developers, and for anyone who wants the same build without setup. The commands are those of the test machine's
`build-0093-*`; change the architectures (`gfx1201`, `89`) and the paths for your cards and toolkits.

**Two builds, by design.** The mixed split needs two engines from the same source and the same commit: one built for
HIP (the host, on the AMD cards) and one built for CUDA (the front stage, on the NVIDIA card). Vanilla Strata compiles
one GPU backend per build and refuses both in one (`STRATA_ENABLE_CUDA and STRATA_ENABLE_HIP are separate backends`).
The mixed split keeps it that way: each engine stays an ordinary vanilla build for its own backend, and the two run as
separate processes connected through shared memory. The HIP engine starts the CUDA one itself (`--front-exe`).
[ARCHITECTURE.md](ARCHITECTURE.md#two-builds-two-processes) explains why.

```sh
export ROCM_PATH=/opt/rocm/core-10.1                    # your ROCm folder
export HIP_PLATFORM=amd                                  # else hipcc may pick NVIDIA on a PC with CUDA installed
export PATH="$ROCM_PATH/bin:$ROCM_PATH/lib/llvm/bin:$PATH"

# HIP engine: the host, on the AMD cards
cmake -S . -B build-hip -G Ninja \
   -DCMAKE_BUILD_TYPE=Release \
   -DSTRATA_ENABLE_HIP=ON -DSTRATA_ENABLE_CUDA=OFF \
   -DCMAKE_HIP_ARCHITECTURES=gfx1201 \
   -DSTRATA_PREFILL_MMQ=ON -DSTRATA_MMQ=OFF \
   -DSTRATA_MIXED_SPLIT=ON \
   -DCMAKE_BUILD_RPATH=/opt/rocm/lib
cmake --build build-hip -j "$(nproc)"

# CUDA engine: the front stage, on the NVIDIA card (CUDA 13; name its nvcc if another CUDA comes first in PATH)
cmake -S . -B build-cuda -G Ninja \
   -DCMAKE_BUILD_TYPE=Release \
   -DSTRATA_ENABLE_CUDA=ON -DSTRATA_ENABLE_HIP=OFF \
   -DCMAKE_CUDA_COMPILER=/usr/local/cuda-13.0/bin/nvcc \
   -DCMAKE_CUDA_ARCHITECTURES=89 \
   -DSTRATA_MIXED_SPLIT=ON
cmake --build build-cuda -j "$(nproc)"
```

- These are vanilla setup's HIP options. `STRATA_PREFILL_MMQ=ON` alone does nothing: llama.cpp's MMQ prompt kernels
  are built on HIP only together with `STRATA_MMQ=ON`. On two R9700s with IQ3_XXS, a build with MMQ read prompts at the
  same speed as one without (the prompt's experts run on Strata's fused int8 kernels either way), so MixedGPU builds
  without MMQ, as vanilla does.
- `-DSTRATA_BUILD_TESTS=ON` adds the test suite (the mixed split's CPU tests run with `ctest -R mixed_split`).
- The image helpers are built from `tools/vision` with its default, portable options; setup does that for you.
- Then write a run config: `mixed_split/tools/make_mixed_config.py` turns a vanilla config into one for these builds,
  or start from [`mixed_split/configs/iq3_xxs-mixed.example.json`](../mixed_split/configs/iq3_xxs-mixed.example.json).
  `mixed_split/tools/check_launch.py` checks a config before the first start.
- Two builds of the same commit are not bit-identical: the build embeds its Git revision, and CUDA's compiler does not
  produce byte-identical output from run to run.

## Start

Start it the way you start vanilla Strata: `./setup.sh`, or the `run-<model>.sh` script that setup wrote. The start
prints a line such as:

```text
MixedGPU: layers 0-14 on the NVIDIA card (CUDA), the rest on the AMD cards (HIP)
```

The server offers the same OpenAI- and Anthropic-compatible API on localhost as vanilla.

## Run config reference

The mixed split adds **no new keys** to the run config, `strata-<model>.json`. It uses vanilla's keys and three new
engine options in `"args"`. Setup writes all of this; this section is for reading or editing a config by hand.

**New engine options** (in `"args"`):

| Option | Meaning |
| --- | --- |
| `--front-exe PATH` | The CUDA build's `strata` that runs the front stage on the NVIDIA card. An absolute path; setup uses `engine-front/strata`. Its presence turns the mixed split on. |
| `--front-layers K` | The front stage runs layers 0 to K-1; the AMD cards run the rest. K is 2 or more; on a 16 GB card 14 and 15 were tested. |
| `--front-arg A` | Passes one argument to the front stage; repeat it for each word. Example: `--front-arg --vram-reserve-mib --front-arg 450`. |

How the front stage gets its options: it receives the host's own engine options, minus those that only concern the
host (`--layer-split`, `--split-device`, `--gpu`, `--mtp`, `--draft`, `--conversation-cache-mib`,
`--vram-reserve-later-mib`), then every `--front-arg` in order. A `--front-arg` therefore overrides the same option
given to the host. Useful ones:

| Through `--front-arg` | Meaning |
| --- | --- |
| `--vram-reserve-mib N` | The front stage's VRAM reserve. Lower values leave more room for its expert cache (450 tested). |
| `--gpu N` | Which NVIDIA card, when there are several (setup adds it then). |
| `--host-core first\|last\|sibling` | The CPU core of the front stage's main thread. With `--pipeline-windows` it defaults to a core away from the host's, which matters for speed. |

**Vanilla keys and options that matter for the mixed split:**

| Key or option | Value | Why |
| --- | --- | --- |
| `"backend"` | `"hip"` | The host is the HIP engine. |
| `"exe"` | the HIP build's `strata` (`engine/strata`) | Built with `STRATA_MIXED_SPLIT`. |
| `"gpu"` | `0` for one AMD card, or a list such as `[0, 1]` for more | Selects the AMD cards. |
| `"layer_split"` | `"32"` for the tested 1+2, else `"auto"` for two or more; omit for one | The first layer of the second AMD card. `"auto"`: vanilla spreads the remaining layers over the AMD cards; on the test machine it chose 31, equally fast ([report 0160](../.ai/reports/report-0160.md)). If you change `--front-layers`, change it too or use `"auto"`. With one AMD card and pipelining, the engine automatically puts two stages on that card. |
| `"parallel"` | `1` | One request at a time. |
| `"env"` | `{"HSA_ENABLE_SDMA": "0"}` | Required (safety rule above). |
| `STRATA_MIXED_FRONT_DRAFTER` | `"1"` in `"env"` | The draft layer runs on the NVIDIA card (about 1.3 GB there). Setup writes it since 2026-12-24 when you choose MixedGPU; a config from before keeps its drafter on the last AMD card until you run `./setup.sh --setup` and choose MixedGPU again. If the NVIDIA card cannot load it, the last AMD card does. `"0"` keeps it there. |
| `STRATA_MIXED_C3`, `STRATA_MIXED_CHAIN_GATE`, `STRATA_MIXED_FRONT_PRIO` | `"1"` in `"env"` | Two or more AMD cards with `--pipeline-windows 2`: the NVIDIA card is a pipeline stage of its own, stops drafting on a weak guess, and runs its decode windows before the drafter. Setup writes them. |
| `STRATA_HIP_ADAPT_KERNEL_COPY`, `STRATA_MIXED_RES_PATCH` | `"1"` in `"env"` | One AMD card: it holds only part of its experts, and these make the swaps from RAM faster ([0168](../.ai/reports/report-0168.md): +4%, [0169](../.ai/reports/report-0169.md): +5 to 6% decode at a simulated 16 GB). Setup writes them, unless you set them. With two or more AMD cards that hold every expert they do nothing. |
| `--mmap-experts` | in `"args"`, only when the cards hold every expert | Setup writes it for an NVIDIA card with 16 GB and AMD cards with 64 GB together (this model in IQ3_XXS): no copy of the experts in RAM then, which leaves about 45 GB free on a 64 GB PC, for example for parked conversations. |
| (none) | | Otherwise the server adds `--shared-expert-arena` itself: one copy of the experts in RAM for both engines. Setup does not write `--mmap-experts` there (it did until 2026-12-18; a rerun of setup removes it), because reading through the file cache made prompts much slower on a card that holds only part of the experts ([report 0118](../.ai/reports/report-0118.md)). |
| `--pipeline-windows` | in `"args"` | Setup adds `2` with two or more AMD cards and `0` (serial) with one, unless you pick another value. This follows vanilla Strata's own rule: two stages overlap only when the drafter sits on the first card, and with one AMD card the engine's pipeline gained nothing even with the drafter on the NVIDIA card ([report 0166](../.ai/reports/report-0166.md)). With one AMD card, `0` also keeps all the AMD layers in one stage. |

Refused beside the mixed split (the engine stops with a message): `--split-skip-if-fits`, `--batch` / `--slots`,
`--peer-device`, `--expert-cache-remote`, the DFlash2 drafter. Do not set `--front-stage`: the host passes it to the
front stage itself.

**Environment variables** (in `"env"`, optional): `STRATA_MIXED_PF_AHEAD=0` turns off pipelined prefill (each prompt
chunk waits for the previous one); `STRATA_MIXED_CKPT_AHEAD=0` stops the NVIDIA card from reading ahead past a checkpoint (every 16K
tokens; with it, 128K prompts are read 37% faster on three cards, [report 0173](../.ai/reports/report-0173.md)); `STRATA_SPLIT_TIMING=1` logs the time spent in the front stage and the link.

A shortened example of what setup writes for two AMD cards, `c3df14-32` (paths abbreviated; the developer's earlier config, with the drafter on the last
AMD card, is [`mixed_split/configs/iq3_xxs-mixed.example.json`](../mixed_split/configs/iq3_xxs-mixed.example.json)):

```json
{
 "exe": "~/Strata-MixedGPU/engine/strata",
 "args": ["--native", ".../Qwen3.8-Flash-Next-IQ3_XXS.gguf", "--max-context", "262144", "--kv", "int8",
          "--spec", "5", "--mtp-max-t", "2", "--mtp-window", "16384", "--pipeline-windows", "2",
          "--front-exe", "~/Strata-MixedGPU/engine-front/strata", "--front-layers", "14",
          "--front-arg", "--vram-reserve-mib", "--front-arg", "300",
          "--front-arg", "--expert-cache", "--front-arg", "7168"],
 "backend": "hip",
 "gpu": [0, 1],
 "layer_split": "32",
 "parallel": 1,
 "env": {"HSA_ENABLE_SDMA": "0", "STRATA_MTP_STAGE0": "0", "STRATA_MIXED_FRONT_DRAFTER": "1", "STRATA_MIXED_C3": "1",
         "STRATA_MIXED_CHAIN_GATE": "1", "STRATA_MIXED_FRONT_PRIO": "1"}
}
```

In a real config the paths are absolute (setup writes them so); `~` and `...` only shorten them here. `--front-exe` in particular must be absolute.

## Tuning

Your options go into the model's run config, `strata-<model>.json`, under `"args"`, as in vanilla. Setup keeps your own
options when it runs again.

- **The drafter** (`"drafting"` in the run config): MixedGPU uses the MTP draft layer, and setup writes
  `"drafting": "mtp"`. Vanilla's Auto picks DFlash2 on a layer split. DFlash2 has not been tested with MixedGPU. The
  drafter changes both speeds: on two R9700s alone, DFlash2 read a 32K prompt about 20% faster than the MTP, and the
  MTP decoded agent turns faster. Compare MixedGPU with another setup only when both use the same drafter; the
  benchmark report names the drafter that ran.

- **Layers on the NVIDIA card** (`--front-layers K`): more layers move work off the AMD cards but leave less of the
  NVIDIA card's VRAM for experts. Check the front stage's start-up log for its expert cache: if it reports fewer slots
  than it wants, use fewer layers or a smaller reserve. With one R9700 at 16 GB, 16 and 17 layers no longer fitted: the CPU had to compute
  the missing experts, its load rose from 41 to 71% and every decode window took 9 to 14% longer
  ([report 0174](../.ai/reports/report-0174.md)). With two R9700s, 13 layers read long prompts 3 to 5% faster than 14 and decode the same.
- **Pictures with one AMD card:** setup puts the picture reader on the CPU and starts it with the first picture; after two minutes without one it stops (`"elastic": true`
  in the `"vision"` section). On the card it would take the room of about 770 experts. A picture then takes seconds instead of a fraction of one, and is read at up to 300
  tokens (`--vision-tokens 1024` for small text). `--vision gpu` puts it on the card. With two or more AMD cards it is there already.
- **Several agents in turns:** the server keeps the conversations it switches away from in RAM (`--conversation-cache-mib`). Unless you set it, that is
  40% of the free RAM up to 16 GB (vanilla: 8 GB). Three agents with 150 to 180K tokens each need about 11 GB on two AMD cards; with less, a
  switch reads the whole conversation again ([report 0175](../.ai/reports/report-0175.md)). The NVIDIA card's part of a conversation comes on top of a value
  you set yourself.
- **The front stage's expert cache with 16 GB or more on the AMD side:** `auto` stops short of what fits beside the drafter, so setup writes
  `--front-arg --expert-cache --front-arg 7168` (14 layers of 512 experts) for this model in IQ3_XXS on a 16 GB card without a display. If you
  change `--front-layers`, change it too (512 per layer), or remove it.
- **The front stage's VRAM reserve** (`--front-arg --vram-reserve-mib --front-arg 300`): lower values give the front
  stage more expert slots. Setup writes 300 MiB when the NVIDIA card drives no display; with a display it leaves the
  host's reserve (`--vram-reserve-mib`, 700 by default), because the desktop needs VRAM too. The front stage should hold
  every expert of its layers (with this model 512 per layer: 7,680 for 15 layers): on the test machine at 262K context,
  450 MiB left it at 7,513 slots and chat decode at 84 tok/s; 300 MiB filled all 7,680 and brought it back to 98
  ([report 0105](../.ai/reports/report-0105.md)). A longer context or wider speculative windows take more of the
  card's VRAM.
- **Speculative windows**: `--spec 5 --mtp-max-t 2` limits the model's own draft (MTP) to 2 tokens and lets drafts
  copied from earlier text (repeated code, tool calls) run to 5. Without `--mtp-max-t`, the engine sets the MTP cap to
  `--spec` and allows copied drafts 2 tokens more, so `--spec 2` alone equals `--spec 4 --mtp-max-t 2`. Each window
  width costs the front stage a little VRAM; watch its expert-cache line when you go wider.
- **Prompt chunks** (`--prefill`): the NVIDIA and the AMD cards read different chunks of a long prompt at the same
  time, so a prompt read as one large chunk leaves one side waiting. `auto` picks the largest chunk every card can
  lend memory for; `auto:N` caps it at N; a fixed `N` takes the buffers from the expert cache for good, which costs
  decode. Setup writes `auto` for two or more AMD cards (8K chunks on the test machine; larger chunks were slower) and
  `auto:16384` for one AMD card. A bare `auto` reads up to 32K at once on gfx12 and leaves one side waiting
  ([report 0103](../.ai/reports/report-0103.md)); with the shared expert arena, 16K chunks read 32K-128K prompts
  15-32% faster than 8K chunks on an R9700 limited to 16 GB ([report 0118](../.ai/reports/report-0118.md)).
- `--pipeline-windows 2` lets NVIDIA work on the next decode window while AMD verifies the current one. Setup turns it
  on with two or more AMD cards. **Experimental on one AMD card** (setup writes `0` there): it costs a second set of
  window buffers and splits the AMD expert cache in two, which can mean smaller prompt chunks and slower prompt
  reading. In short tests it was faster for code and counting but slower
  for prose ([report 0100](../.ai/reports/report-0100.md)). Prompt chunks overlap across NVIDIA and AMD either way.
- **Experimental on one AMD card, with `--pipeline-windows 2`:** Add `"STRATA_MIXED_SHARED_PREFILL": "1"` to the run config's `"env"` to use one
  loan from the larger cache for both AMD prompt paths with `--mmap-experts`. On the tested RTX 4070 Ti SUPER + R9700
  with IQ3_XXS, this restored prompt speed to within 2% of serial at 1,421 and 20,318 tokens, but the short decode
  suite was 9% slower than serial. It is off by default. See [report 0101](../.ai/reports/report-0101.md).
- **Quiet mode for one NVIDIA and two AMD cards.** With the drafter on the NVIDIA card, turning the decode pipeline off gives
  up speed for much less power and noise. One replay of a recorded agent session each, on an RTX 4070 Ti SUPER and two R9700s
  ([report 0170](../.ai/reports/report-0170.md)):

  | | Fast mode | Quiet mode |
  |---|---:|---:|
  | Settings | `--pipeline-windows 2 --mtp-max-t 2`, `"STRATA_MIXED_C3": "1"` | `--pipeline-windows 0 --mtp-max-t 4` |
  | Decode, tok/s | 138 | 113 (-18%) |
  | Prompts, average over the session, tok/s | 1,629 | 1,567 (-4%) |
  | Power of the three cards | 425 W | 288 W (-32%) |
  | Energy per token, with the CPU | 4.44 J | 3.55 J (-20%) |
  | Fans on average: NVIDIA / first / second R9700 | 37 / 41 / 33% | 31 / 27 / 27% |

  Setup writes the fast mode. For the quiet mode change the two options in `"args"`; the other settings are the same (`--front-layers 14`, the
  drafter on the NVIDIA card), and the pipeline's entries in `"env"` have no effect then and can stay. The fans of other cards and cases will
  differ; prompts still run the cards at full load for as long as they are read.

## Switch it off

Run `./setup.sh --setup` again and answer `2` (or `--backend hip`). Setup compiles the HIP engine without the mixed
split and removes the front stage from the model's config.

## Limits

- Requests with repetition penalties (including presence or frequency penalties) or coupled draft sampling decode
  serially even if pipelining is enabled. This is also true with two AMD cards.
- On one AMD card, let MixedGPU choose the local stages. Don't set `--split-device 0`: vanilla's same-card mode
  shares a session and does not support parking conversations. The experimental shared prompt loan requires
  file-mapped experts. The RAM-complement and prefill head-alias modes keep their existing loan rules.
- One request at a time (`"parallel": 1`).
- Options the engine refuses beside the mixed split, which setup leaves out and names: `--split-skip-if-fits`,
  `--batch`, `--slots`, `--peer-device`, `--expert-cache-remote`. No DFlash2 drafter.
- Tested with Qwen3.8-Flash-Next only. Setup warns for other models.
- Setup from a source checkout only; the desktop app and `strata launch` do not know the mixed split.

## Known issues

- **Non-finite logits after a conversation restore**, seen only with a special replay tool, never in an agent run. The
  tool re-sends the prompts of a recorded agent session. Each of those prompts contains the replies of the original
  session, not the ones the model has just written, so at almost every request the engine has to go back to an earlier
  cached state and restore it. A normal agent run does that rarely. Under this replay it happened twice, both times
  right after the same restore; in two weeks of live agent use it has not appeared. Vanilla's guard catches it: the
  affected tokens are not sent, and the engine re-reads the prompt, which costs time. If you see `non-finite logits`
  in the log, please report it.
- *A host crash* (19 November) on an earlier build, before the snapshot hardening this release carries, during a
  long stress run with swap in use and the AMD driver busy restoring user memory. The cause was not found; it led to
  that hardening and to the SDMA rule above. Details: [TEST_SETUP.md](TEST_SETUP.md#stability-record).
- Run-to-run variation of about ±7% in live sessions (see [Performance](#performance)).

## Reporting a problem

This is a developer preview: reports are most useful when they come with a diagnosis, and best with a fix or a pull
request (see [Contributing](../README.md#contributing)).

**First collect the facts** (works without a running server, changes nothing, and replaces paths, names and keys):

```sh
python3 mixed_split/tools/mixed_info.py --out mixedgpu-info.md
```

It records the cards and their PCIe links, the drivers, ROCm and CUDA, both engines' build options, the run config,
the launch check, what the server log says about the layout, the pipeline and errors, and the kernel's GPU lines. Attach
the file to the issue. Open the issue with the **Mixed split report** form. It asks for:

- your cards, driver versions (NVIDIA driver, CUDA toolkit, ROCm) and Linux distribution;
- the model file and the run config `strata-<model>.json` (remove anything private);
- the server log around the problem (`strata-<model>.log`), and any `amdgpu` or `NVRM` lines from `journalctl -k` at
  that time;
- what you found out about the cause and what you tried.

For a report that it works, or about speed, also attach the benchmark report: setup offers to run it after an
install, or run `./bench.sh`. For a MixedGPU install it includes a MixedGPU section with the same facts. It records the cards, drivers, PCIe links, versions, the commit and the exact engine
options, and it removes paths and names. It checks speed only, so for a crash or wrong output the logs above are what
helps.

## What differs from vanilla

- **With the mixed split off:** every change to a vanilla engine file is inside `#if defined(STRATA_MIXED_SPLIT)`, so
  the engine compiles to vanilla 0.2.15. `python3 mixed_split/tools/check_off_is_vanilla.py` checks this without a GPU.
  The one exception is a hardening of conversation snapshots on HIP (pinned readback buffers and a checked restore),
  carried as a single labelled commit; see [.ai/HARDENING.md](../.ai/HARDENING.md).
- **How it works inside:** [ARCHITECTURE.md](ARCHITECTURE.md).
- **With it on:** [.ai/DIVERGENCE.md](../.ai/DIVERGENCE.md) lists every change and the reason for it, and
  [.ai/SEAM.md](../.ai/SEAM.md) describes the link between the two engines.
- `setup.py` gains one marked block and a few marked hooks; without answer 3 or `--backend mixed_split` it does what
  vanilla does.

## How this was built

The project was developed with an AI-assisted workflow: a chat AI wrote most of the code, the handoffs and the
reviews, and a coding agent built, ran and measured it on the test machine. Every handoff and report is kept in
[.ai/](../.ai/), starting from [.ai/WORKFLOW.md](../.ai/WORKFLOW.md). The raw run data stays private
([.ai/runs/README.md](../.ai/runs/README.md)).
