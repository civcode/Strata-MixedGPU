# Fair configs: RTX 4070 Ti SUPER alone against 1+1 at 16 GB

Agreed with the Human User on 2026-12-19, after report 0128 (1+1 at a simulated 16 GB: 103.8 effective tok/s against
108.4 for the 4070 alone, with different effective speculation settings: `spec 12` against `spec 6`).

**Goal:** both variants use identical internal settings wherever the engines can share them. Settings that follow from
the cards stay card-specific, and each run reports the values its engines actually used.

## Shared settings, identical in both

| Setting | Value | Why |
| --- | --- | --- |
| Speculation | `--spec 4 --mtp-max-t 4 --lookup-max-t 6 --spec-min-p 0.5` | With only `--spec 4`, a single-GPU CUDA build serving requests allows prompt-lookup windows of up to 12 tokens, while HIP builds and layer splits keep 6 (`generate.cpp`, around line 5320). Set explicitly, both run MTP depth 4 and windows of up to 6 (effective `spec 6`, `mtp_max 4`, as setup's HIP variants in report 0128). |
| Drafter | `"drafting": "mtp"`, `"draft_vocab": "cjk"`, the same `--mtp` | same drafter |
| VRAM reserve on the 4070 | 300 MiB | 4070 alone: `--vram-reserve-mib 300`; 1+1: `--front-arg --vram-reserve-mib --front-arg 300` |
| Model and data | the same `--pack`, `--native`, `--ple-gguf`, `--expert-profile`, `--expert-cache auto`, `--max-context 262144`, `--kv int8` | |
| Expert storage | a RAM arena: the 4070 alone its own, 1+1 the shared one | no file reads in either |
| Run conditions | `HSA_ENABLE_SDMA=0`, THP off (as report 0128) | |

## Card-specific settings

| Setting | 4070 alone | 1+1, 16 GB | Why |
| --- | --- | --- | --- |
| Resident KV | `--kv-resident 32768` | `--kv-resident 32768` | Same request; each engine shrinks it only if its card has no room (the 16 GB host fell to 4,096 in report 0128). A fixed 4,096 for both would handicap the 4070 (the Human User). |
| Prompt chunk | `--prefill auto` (the CUDA engine's own choice) | `--prefill auto:16384` (measured for one AMD card, report 0118) | card-specific (the Human User) |
| Engines | report 0127's CUDA engine | report 0127's HIP engine as host, its CUDA engine as front stage | |
| Layers | all 48 on the 4070 | 0-14 on the 4070, 15-47 on the AMD card | what is compared |
| Drafter and head | on the 4070 | on the AMD card | what is compared |
| MixedGPU | none | `--front-exe`, `--front-layers 15`, `--pipeline-windows 0` | setup's values for one AMD card |
| 16 GB | - | `--vram-reserve-mib` on the host = the R9700's total VRAM - 16,068 (about **16,550**; was 17000 until report 0133) | see "The simulated 16 GB card" below |
| PCIe split of missing experts | the CUDA engine's default | the HIP host's gfx12 default (0.15) | tuned per card |

**Open:** the vision helper on the CPU in both (`"gpu": false`), or on the GPU as setup writes it (`"gpu": true`: about
1.3 GB on the 4070 in one variant, on the AMD card in the other). The Human User decides.

## The simulated 16 GB card

The R9700 has 32 GB; the host engine leaves part of it unused with `--vram-reserve-mib`, so that it sees a 16 GB card.

- **Rule (the Human User, 2026-12-20):** the simulated card keeps the same reserve as the 4070 in this comparison,
  300 MiB. A 16 GB card has about 16,368 MiB, so the engine gets 16,068 MiB, as on the 4070 (16,376 - 300 = 16,076).
  Host reserve = the R9700's total VRAM - 16,068, rounded down to 10. Read the total from the card
  (`/sys/class/drm/card*/device/mem_info_vram_total`, bytes / 1048576); for 32,624 MiB that is **16,550**.
- **Before (reports 0116 to 0133): 17000.** It assumed setup's default reserve of 700 MiB on a 16 GB card
  (16,368 - 700 = 15,668, and 32,624 - 15,668 = about 17,000): about 480 MiB less for the engine than the 4070 gets.
  Results with 17000 are not directly comparable with results with the new value.
- The front stage's reserve stays `--front-arg --vram-reserve-mib --front-arg 300`.
- A real 16 GB card may differ (its driver's own use, a display). The simulation fixes only the VRAM the engine sees.

## The configs

`<0127>` is report 0127's clone (`out/handoff-0127/mixed`), `<DATA>` the data folder and `<MODEL>` the GGUF folder
(`.ai/DATA.md`). `VISION_GPU` is the open decision above.

### `nv-fair.json` (RTX 4070 Ti SUPER alone)

```json
{
 "exe": "<0127>/engine-front/strata",
 "args": [
  "--pack", "<DATA>/packs/iq3_xxs",
  "--native", "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf",
  "--ple-gguf", "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf",
  "--expert-profile", "<0127>/data/expert-profile.bin",
  "--expert-cache", "auto",
  "--prefill", "auto",
  "--spec", "4", "--mtp-max-t", "4", "--lookup-max-t", "6", "--spec-min-p", "0.5",
  "--mtp", "<DATA>/mtp/rt",
  "--max-context", "262144",
  "--kv", "int8", "--kv-resident", "32768",
  "--vision",
  "--vram-reserve-mib", "300"
 ],
 "tokenizer": "<DATA>/packs/iq3_xxs/tokenizer",
 "model_name": "qwen3.8-flash-next-iq3_xxs",
 "lib_dirs": ["/usr/local/cuda-13.0/bin", "/usr/local/cuda-13.0/lib64"],
 "gpu": 0,
 "drafting": "mtp",
 "draft_vocab": "cjk",
 "parallel": 1,
 "vision": {"exe": "<CUDA vision helper of report 0128>", "cpu_exe": "<0127>/engine/strata-vision",
            "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf",
            "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf",
            "gpu": VISION_GPU, "max_tokens": 1024},
 "env": {"HSA_ENABLE_SDMA": "0"}
}
```

### `1+1-16GB-fair.json` (RTX 4070 Ti SUPER + R9700 card 0 at a simulated 16 GB)

```json
{
 "exe": "<0127>/engine/strata",
 "args": [
  "--pack", "<DATA>/packs/iq3_xxs",
  "--native", "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf",
  "--ple-gguf", "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf",
  "--expert-profile", "<0127>/data/expert-profile.bin",
  "--expert-cache", "auto",
  "--prefill", "auto:16384",
  "--spec", "4", "--mtp-max-t", "4", "--lookup-max-t", "6", "--spec-min-p", "0.5",
  "--mtp", "<DATA>/mtp/rt",
  "--max-context", "262144",
  "--kv", "int8", "--kv-resident", "32768",
  "--vision",
  "--vram-reserve-mib", "16550",
  "--pipeline-windows", "0",
  "--front-exe", "<0127>/engine-front/strata",
  "--front-layers", "15",
  "--front-arg", "--vram-reserve-mib", "--front-arg", "300"
 ],
 "tokenizer": "<DATA>/packs/iq3_xxs/tokenizer",
 "model_name": "qwen3.8-flash-next-iq3_xxs",
 "lib_dirs": ["/opt/rocm/core-10.1/lib"],
 "backend": "hip",
 "gpu": 0,
 "drafting": "mtp",
 "draft_vocab": "cjk",
 "parallel": 1,
 "vision": {"exe": "<0127>/engine/strata-vision-hip", "cpu_exe": "<0127>/engine/strata-vision",
            "mmproj": "<MODEL>/mmproj-Qwen3.8-Flash-Next-BF16.gguf",
            "model": "<MODEL>/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf",
            "gpu": VISION_GPU, "max_tokens": 1024},
 "env": {"HSA_ENABLE_SDMA": "0"}
}
```

## What a run must confirm

From each engine's `engine.json` and start-up lines: the effective speculation (`spec 6`, `mtp_max 4` in both), the
resident KV each engine kept, the prompt chunk, where the vision helper runs, and, for 1+1, the arena registration
(own layers) and the front stage's expert slots. A value an engine changed on its own is reported.
