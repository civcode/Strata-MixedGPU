# Report 0109

**Stopped (safety); incomplete.** Starting revision `4fee8408f`. Five setup-generated configurations and their builds exist under `out/handoff-0109/`, but there are **no valid benchmark results**. I made two mistakes:

1. Setup's HIP-only and CUDA-only configs have no `env` object. I exported `HSA_ENABLE_SDMA=0` in the shell and the processes inherited it, but failed to add the required `"env": {"HSA_ENABLE_SDMA": "0"}` to the 2x HIP config before starting. The first rule requires it in every run config; the 2x HIP benchmark is therefore **invalid and its numbers are discarded**. The mixed configs already contain the key. The other three benchmarks were not started.
2. The after-run kernel-log check used a timestamp in a format `journalctl` rejected. As that check failed, the project safety rule requires stopping GPU runs for this turn. A subsequent correctly formatted query found no relevant errors, but does not undo the stop. The NVIDIA and both AMD devices were listed, and the executable-based leftover check found no server or engine processes. I did not record the boot ID before the run; the current boot began before setup, but an exact before/after boot-ID comparison was not made. The kernel excerpt is `out/handoff-0109/kernel-2xr9700.log`.

The invalid run lasted about 5 minutes 26 seconds including loading. Its archive, including `README.md` and `results.json`, is under `out/handoff-0109/results/2xr9700/`; do not use its measurements. Its reported drafter was **MTP draft layer**; the engine log reported four GPU pause warnings (211–936 ms), and no `non-finite logits` line was found. Other result folders do not exist because of the safety stop. No performance comparisons or claims about correctness of the mixed engine can be made.

## Setup and configurations

Three requested fresh clones are retained in `out/handoff-0109/{cuda,hip,mixed}/`, with clone-local settings, builds and logs; the five config copies are in `out/handoff-0109/configs/`. The retained clones are needed to reproduce the configs and preserve their referenced engines. Setup used the `model-iq3_xxs`, `mmproj`, `pack-iq3_xxs`, and `mtp-rt` assets in `.ai/DATA.md`. The MTP verification bookkeeping file `Strata-data/mtp/tensors/verified.json` was updated by setup; no model, pack or drafter change was observed. Setup used `--draft-vocab cjk` to retain the existing vocabulary and `--build` for the first setup in each clone. Setup selected 16 build jobs, rather than the project-specified 28; all three builds completed. MTP was explicitly added to the three non-mixed configs.

Paths below are relative to `out/handoff-0109/`. All have `--kv-resident 32768`. The two-card HIP config's split is `auto`; an absent pipeline option means setup left the engine default.

| Configuration | `exe` | `gpu` | `--prefill` | `--pipeline-windows` | Front options |
| --- | --- | --- | --- | --- | --- |
| `2xr9700` | `hip/engine/strata` | `[0,1]` | `auto` | absent | none |
| `r9700-gpu0` | `hip/engine/strata` | `0` | `auto` | absent | none |
| `4070-ti-super+2xr9700-gpu0` | `mixed/engine/strata` | `[0,1]` | `auto` | `2` | `mixed/engine-front/strata`, 15 layers, reserve 300 MiB |
| `4070-ti-super+1xr9700-gpu0` | `mixed/engine/strata` | `0` | `auto:8192` | `0` | `mixed/engine-front/strata`, 15 layers, reserve 300 MiB |
| `4070-ti-super` | `cuda/engine/strata` | `0` | `auto` | absent | none |

CMake caches: HIP-only and CUDA-only `STRATA_MMQ=OFF`, `STRATA_MIXED_SPLIT=OFF`; mixed HIP and CUDA front `STRATA_MMQ=OFF`, `STRATA_MIXED_SPLIT=ON`. AMD card 0 is `0000:03:00.0`; its sysfs link reported 32 GT/s x16, maximum 32 GT/s x16.

The benchmark was invoked through a Python wrapper around the same benchmark entry point, rather than `bench.sh`, to call `reset_ignored_signals()` and replace its SIGKILL-capable shutdown with `stop_cooperatively()`, as the standing process rule requires. Five requests per test ran in one server session, not alternating fresh starts; the handoff explicitly requested that benchmark form. No source was changed.

**Next:** the Human User decides when GPU runs resume after this safety stop. Before any new benchmark, add `HSA_ENABLE_SDMA=0` to each copied config's `env`, record the boot ID and use a `journalctl`-compatible start timestamp. Rerun all five; the mixed builds without MMQ remain untested.
