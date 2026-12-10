# Test setup: the developer's workstation

The mixed split was developed and tested on one machine. This page describes that machine, the configuration it
runs every day, the workload it was tested with and the results. For setting up your own machine, see
[MIXED_SPLIT.md](MIXED_SPLIT.md).

![Workstation hardware topology: Ryzen 9 9950X, 64 GB DDR5, two Radeon AI PRO R9700 on PCIe 5.0 x8 each, an RTX 4070 Ti SUPER over OCuLink on PCIe 4.0 x4](media/mixedgpu-topology.svg)

## Hardware

| Part | Model | Connection |
| --- | --- | --- |
| CPU | AMD Ryzen 9 9950X, 16 cores / 32 threads | |
| Mainboard | ASUS ProArt X870E-Creator WiFi, BIOS 2503 | |
| Memory | 64 GB DDR5-5600, Crucial 2× 32 GB (CT2K32G56C46U5) | |
| GPU 1 | Gigabyte Radeon AI PRO R9700, 32 GB GDDR6 (gfx1201) | PCIEX16(G5)_1, PCIe 5.0 x8 from the CPU |
| GPU 2 | Gigabyte Radeon AI PRO R9700, 32 GB GDDR6 (gfx1201) | PCIEX16(G5)_2, PCIe 5.0 x8 from the CPU |
| GPU 3 | ASUS GeForce RTX 4070 Ti SUPER, 16 GB GDDR6X (sm_89) | M.2_1 (CPU lanes) with an M.2-to-OCuLink adapter, PCIe 4.0 x4 |

80 GB of VRAM in total, on three separate devices (not one memory pool). The NVIDIA card sits on the narrowest link
of the three. What crosses it per draft window is small (the activation rows of the window's tokens), but the effect
of a wider link was not measured.

## Software

| | |
| --- | --- |
| System | Ubuntu 24.04, Linux 7.0, 16 GB swap |
| NVIDIA | driver 580, CUDA toolkit 13.0 |
| AMD | ROCm 10.1 |
| Strata | vanilla 0.2.15 with the mixed split, tag `mixed-split-preview-1` of this repository (see the stability record) |
| Model | Qwen3.8-Flash-Next, GSQ-RCO IQ3_XXS (daily use and most measurements); Q2_0 in earlier tests |

## Layer placement

| Device | Layers | Role |
| --- | --- | --- |
| RTX 4070 Ti SUPER (CUDA process) | 0 – 14 (15 layers) | front stage |
| 2× R9700 (HIP process) | 15 – 47, split by vanilla's `layer_split: auto` | host: the rest of the layers, output head, MTP drafter, caches, API |

## Configuration

The configuration in daily use is published with placeholders for the paths:
[`mixed_split/configs/iq3_xxs-mixed.example.json`](../mixed_split/configs/iq3_xxs-mixed.example.json). It has been in
daily coding-agent use for two weeks (up to 2026-12-10) without a failure.

| Setting | Value | What it does |
| --- | --- | --- |
| `--front-layers` | 15 | Layers on the NVIDIA card. |
| `--front-arg --vram-reserve-mib --front-arg` | 450 | The NVIDIA card's VRAM reserve; at 450 MiB its expert cache gets all its slots. |
| `--vram-reserve-mib` | 700 | The AMD cards' VRAM reserve. |
| `--pipeline-windows` | 2 | Pipelined speculative windows (off by default with the mixed split). |
| `--spec` / `--mtp-max-t` | 5 / 2 | Draft windows: the MTP layer drafts up to 2 tokens, copied text up to 5. |
| `--spec-min-p` | 0.5 | How sure the MTP layer must be to extend a draft by another token. |
| `--mtp-window` | 16384 | The MTP layer attends to the last 16,384 tokens (vanilla's default: 32,768). |
| `--max-context`, `--kv` | 262144, int8 | 256K context with an int8 KV cache. |
| `--expert-cache auto`, `--mmap-experts` | | Experts cached in VRAM, the rest shared from RAM by both processes. |
| `--vision` | | Image input (GPU encoder on the AMD cards). |
| `"env"` | `HSA_ENABLE_SDMA=0` | Required: avoids a known AMD driver fault. |
| | `STRATA_SPLIT_OVERLAP=1`, `STRATA_PIPELINE_AUTO=0`, `STRATA_MTP_STAGE0=0`, `HIP_FORCE_DEV_KERNARG=0`, `GPU_MAX_HW_QUEUES=4` | Strata and ROCm tuning carried over from the HIP-only configuration; `GPU_MAX_HW_QUEUES=4` is ROCm's default. |

## Workload

The pi coding agent working on real code: up to 256K tokens of context,
compaction at 92% of it, several compactions per long session, and an extension that prunes old tool calls. One such
session (106 requests) was recorded and is replayed for measurements, so different setups can be compared on exactly
the same requests.

## Results

### Best live session so far

One 15-minute pi agent session on the configuration above (`--spec 5 --mtp-max-t 2 --mtp-window 16384`,
`layer_split: auto`, `HSA_ENABLE_SDMA=0`). This is the best of the developer's sessions, not an average.

| | |
| --- | ---: |
| Requests | 63 |
| Generated tokens | 94,066 |
| Decode time | 643.5 s |
| **Decode speed (engine)** | **146.2 tok/s** |
| Draft acceptance | 83.6% |

Decode speed per phase of the agent's output, measured from the server's `/metrics` while the session ran:

```mermaid
---
config:
  xyChart:
    width: 640
    height: 320
    showDataLabel: true
  themeVariables:
    xyChart:
      plotColorPalette: "#2a78d6"
---
xychart-beta
    title "Decode speed per phase (tokens per second)"
    x-axis ["Thinking", "Answering", "Writing tool calls", "Overall"]
    y-axis "tokens per second" 0 --> 180
    bar [115.6, 98.4, 162.8, 146.0]
```

| Phase | tok/s | Tokens | Seconds | Samples |
| --- | ---: | ---: | ---: | ---: |
| Thinking | 115.6 | 24,040 | 208.0 | 828 |
| Answering | 98.4 | 618 | 6.3 | 25 |
| Writing tool calls | 162.8 | 64,482 | 396.1 | 1,577 |
| **Overall** | **146.0** | **89,140** | **610.4** | **2,430** |

Tool calls dominate this workload (72% of the tokens) and are the fastest phase, most likely because their text often
repeats earlier text, so the copied drafts are accepted in long runs. Answering is a small sample (618 tokens). Live sessions
differ from each other by about ±7%, so a single session is an upper reference, not a typical value.

### Same-workload comparison with HIP-only

The recorded 106-request session replayed on fresh servers, untraced, text only, with the same options on both setups
(`--spec 4 --mtp-max-t 2 --spec-min-p 0.5 --mtp-window 16384 --pipeline-windows 2`); the mixed split adds
`--front-layers 15` and the front stage's 450 MiB reserve. One run each so far:

| Setup | Requests | Decode tok/s (engine) | Median time to first token | Draft acceptance |
| --- | ---: | ---: | ---: | ---: |
| Mixed split | 106 | 129.7 | 3.58 s | 83.1% |
| HIP only (2× R9700) | 106 | 123.5 | 3.29 s | 83.6% |

The mixed split decoded about 5% faster; the first token came about 0.3 s later. With one run per setup this is a first
reading, not a measured difference: the planned repeats were stopped (stability record below). The front stage's
expert cache was full (7,680 of 7,680 slots).

## Stability record

- Two weeks of daily use with the configuration above (up to 2026-12-10): no crash, no driver fault, no non-finite
  logits. **Tested version: tag `mixed-split-preview-1`.** The build used for those two weeks was made during
  development from engine sources identical to that tag's (`src/`, `include/`, `mixed_split/`, the CMake files); the
  only difference is two comment lines in the CMake files.
- Non-finite logits after a conversation restore, **under investigation**: in replays of the recorded session it
  happened in 2 of 8 mixed-split runs (24 November and 10 December), both times right after restoring the same cached
  conversation of 106,783 tokens; the other 6 runs passed that point. Both ran the engine code of this release, the
  first with a ROCm queue setting under test, the second with the options in the comparison above. Vanilla's guard
  caught it both times: no wrong tokens were sent. It has not appeared in the two weeks of live use.
- 19 November: one host crash in a synthetic long-context stress run (214K tokens, swap in use). It ran an earlier
  build, before the snapshot hardening that this release carries, and a different configuration. The cause was not
  found; the hardening and the `HSA_ENABLE_SDMA=0` rule were the response.

See [MIXED_SPLIT.md](MIXED_SPLIT.md#known-issues).
