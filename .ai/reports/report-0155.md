# Report 0155

**Status: Completed.** The long-prompt fix works. With the drafter on the 4070, `c3d` read every prompt length up to
128K without a link error or restart, and its drafts were accepted at the same rate as `c3`'s. On long prompts `c3d`
reads 9-10% slower than `c3`, and its agent decode was 14% lower in this one start.

`HSA_ENABLE_SDMA=0` was set in every config and environment, and both starts reported the MTP drafter. GPU time was
about 7.5 of the 30 minutes (two starts: 3.9 and 3.5 min). Both after-run checks were normal, the kernel excerpts are
empty, and no GPU process is left running. Inputs: `model-iq3_xxs`, `pack-iq3_xxs`, `mtp-rt` and `mmproj`
(`.ai/DATA.md`), with 0127's expert profile.

## Build and tests

- **Build:** a clone at `aea8877ab` (`out/handoff-0155/src`, from `feat/pipelined-1plus1`). Fresh Release/Ninja
  builds, mixed split on, with the same flags as report 0152:
  - HIP: ROCm core-10.1, gfx1201, prefill MMQ on, decode MMQ off.
  - CUDA: 13.0, sm_89.
  - Both built with warnings only. Binaries: `out/handoff-0155/{hip,cuda}/strata`. Build script and logs:
    `out/handoff-0155/build.sh`, `build-{hip,cuda}.log`.
- **CPU tests:** mixed CTest passed 2/2 on each backend (`mixed_split_tests`, `mixed_split_cache_drop_test`).
  `mixed_split_tests` includes the new two-thread link test (400 chunks each way).
- **`check_off_is_vanilla.py`:** 13 of 13 changed files are vanilla with the split off. Reference: `8a1601f80` plus
  3 backports. The `AGENTS.md` pick is no longer counted as a backport, as designed.
- **Fixes:** none needed. No commit on `feat/pipelined-1plus1`.

## Per start (configs `out/handoff-0155/configs/{c3,c3d}.json`)

The configs are report 0153's, with only the engine paths and the run-state paths changed.

| | `c3d` | `c3` |
|---|---|---|
| Layers: 4070 / R9700 #1 / R9700 #2 | 0-14 / 15-30 / 31-47 + head (auto, K=31) | same |
| Drafter | 4070 ("the MTP drafter is here (1272 MiB)"; none on the host) | R9700 #2 (CUDA1) |
| Expert slots: 4070 / #1 / #2 | 6,881 / 8,192 / 8,704 | 7,680 / 8,192 / 8,704 |
| Experts of their layers | 7,680 / 8,192 / 8,704 | same |
| VRAM free after load, MiB: 4070 / #1 / #2 | 843 / 11,682 / 9,136 | 1,005 / 11,682 / 7,848 |
| Decode | `STRATA_MIXED_C3=1`, front drafter, chain gate, front priority | `STRATA_MIXED_C3=1` |

- **Link protocol:** 7 in both starts. The engines do not log the version. The hello refuses a mismatch, and both
  engines come from this build.
- **Hand-off memory:** 961.4 MiB (8 window rows, 8,192 prompt rows) in both starts.
- **PCI addresses:**
  - R9700 #1 (HIP device 0, CUDA0, layers 15-30): `0000:03:00.0`, link probe 28.8 GB/s.
  - R9700 #2 (CUDA1, layers 31-47 and the head): `0000:07:00.0`, 14.4 GB/s.
  - 4070: `0000:04:00.0`.

  The mapping is confirmed by the peak VRAM per address in the system probe.
- **Cost of the drafter on the 4070:** its 1.27 GB there costs the 4070 799 expert slots (6,881 instead of all
  7,680).

## Quick bench (`--long 64k,128k --think`, 3 runs, one start each)

Prompt figures are tok/s, median (range). "Decode" is the decode of the 24 tokens after each prompt.

| Config | Length | ok | Prompt tok/s | Decode | Drafts accepted |
|---|---|---:|---|---|---|
| c3d | 4K | 3/3 | 2,846 (2,785-2,847) | 141.3 | 30/35 (86%) |
| c3d | 16K | 3/3 | 4,107 (4,069-4,115) | 139.5 | 30/34 (88%) |
| c3d | 32K | 3/3 | 4,431 (4,421-4,445) | 141.3 | 30/33 (91%) |
| c3d | 64K | 3/3 | 4,732 (4,729-4,733) | 139.6 | 30/33 (91%) |
| c3d | 128K | 3/3 | 4,782 (4,778-4,787) | 142.0 | 30/33 (91%) |
| c3d | chat | 9/9 | - | 119.9 (108.5-142.2) | 351/476 (74%) |
| c3 | 4K | 3/3 | 2,467 (2,002-2,496) | 143.0 | 30/35 (86%) |
| c3 | 16K | 3/3 | 3,928 (3,790-3,970) | 142.9 | 30/33 (91%) |
| c3 | 32K | 3/3 | 4,562 (4,560-4,639) | 145.5 | 30/33 (91%) |
| c3 | 64K | 3/3 | 5,197 (5,164-5,264) | 143.2 | 30/33 (91%) |
| c3 | 128K | 3/3 | 5,304 (5,263-5,318) | 140.5 | 30/34 (88%) |
| c3 | chat | 9/9 | - | 128.3 (111.3-147.6) | 351/478 (73%) |

- **Agent decode:** `c3d` 109.9 (84.2-128.7; n=15), `c3` 128.2 (109.0-148.6; n=15).
- **Medians of `c3d` against `c3`:**

  | 4K | 16K | 32K | 64K | 128K | Chat | Agent |
  |---:|---:|---:|---:|---:|---:|---:|
  | +15.4% | +4.6% | -2.9% | -9.0% | -9.8% | -6.5% | -14.3% |

  - The 64K and 128K ranges are apart.
  - The chat and agent decode ranges overlap.
  - Report 0153 had `c3d` agent decode at -5.2% against `c3`. With one start per config, -14.3% is not a firm figure.
- **The fix holds:**
  - 0 failed requests in each start.
  - One engine start per run, with no restart and no `exit code` line.
  - Neither the engine log nor the server log has any `front link` or `out of order` line.
  - Drafts accepted per length are the same as `c3`'s (86-91%), so the drafter's prompt rows are right.
- **Long prompts are slower with the drafter on the 4070.** The fix makes long prompts work but they are not faster:
  at 64K and 128K, `c3d` reads 9-10% slower than `c3`. The 4K and 16K gains of report 0153 remain. These are logs
  only, not measured further: with the drafter there the 4070 has 799 fewer expert slots, and it also builds the
  drafter's prompt K/V ("batched through the prompt path (E-9)").

## Other observations

- **Firmware:** `linux-firmware-amd-graphics` 20240318.git3b128b60-0ubuntu3.5 (`linux-firmware` 0ubuntu3.1). The
  DMUB firmware is 0x0A000800 on both R9700s (`0000:03:00.0` and `0000:07:00.0`) in this boot's kernel log. The iGPU
  `0000:7e:00.0` runs 0x05002E00.
- **Events:**
  - No non-finite logits, no CPU hog warnings and no window failures.
  - One serial-decode notice per start: a request with repetition penalties decodes serially, as in reports
    0152/0153.
  - `paused the GPU` lines: `c3d` 2 (199 ms and 1,042 ms), `c3` 5 (102-1,403 ms).
  - Minimum MemAvailable: 46.3 GB (`c3d`) and 40.2 GB (`c3`). Swap peaked at 256 MiB.
- **Per card over each whole start** (system probe; busy %, average / peak W, peak junction):

  | Start | R9700 #1 `03:00.0` | R9700 #2 `07:00.0` | 4070 |
  |---|---|---|---|
  | `c3d` | 41%, 121/328 W, 90 °C, fan peak 44% | 43%, 124/334 W, 99 °C, fan peak 46% | 54%, 132/209 W |
  | `c3` | 45%, 136/338 W, 96 °C, fan peak 44% | 54%, 152/361 W, 105 °C, fan peak 50% | 50%, 140/238 W |

  With the drafter on the 4070, the load is more even between the R9700s.

## Files

- Runs: `out/handoff-0155/quick-{c3d,c3}/` (results, engine and server logs, system probe, kernel excerpts).
- Tables: `out/handoff-0155/quick-summary.md`.
- Scripts (committed): `.ai/runs/0155-runner.py` (0153's runner, new paths) and `.ai/runs/0155-quick.py` (table).
  The driver is `out/handoff-0155/drive.sh`.
