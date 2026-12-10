# Report 0097

**Tier 2 — Stopped (safety).** The second mixed replay reported non-finite logits at approximately 17:02:44 on December 10, after request 88 of 106. After restoring a 106,783-token checkpoint, the prompt window at position 107,233 was non-finite. The engine reported that affected tokens were not emitted, dropped cached state, and began rereading; the monitor stopped the replay and server cooperatively. The server exited 0, the front link ended cleanly, and no turn process remained. No further GPU run was started. The Human User must clear the stop before resuming. Evidence and the marker are in the local archive under `runs/0097/STOP` and `runs/0097/mixed-2/`.

## Clean install and fixes

Cloned the branch from GitHub into `/tmp/strata-preview-0097`; used a separate copied data directory `/tmp/strata-preview-0097-data`, existing IQ3_XXS GGUF files, copied prepared pack and MTP files, and no model download. Both temporary directories were removed. Both engines compiled; setup's config had the front executable, 15 layers, mmap, SDMA off, no `mixed_split` key, and after the fixes `parallel: 1`. The launch check accepted it. `./setup.sh` named the mixed split, a short chat answered “Hello!”, and SIGINT stopped it; the front process drained shortly afterward. The first chat's 32-token cap yielded thinking but no final answer; a second with a 16-token thinking budget answered. Setup returned exit status 1 on Ctrl-C despite printing `stopped.`

Real deviations and corrections:

- A fresh config omitted `parallel` rather than explicitly writing 1. Setup now writes it for mixed configs.
- `check_launch.py` rejected setup's installed executables because setup copies them outside their CMake build folders. The checker now verifies the installed executable against the setup build, checks setup's source hash and the build cache, and requires mixed support in both builds. An installed-build mismatch/staleness regression test was added. The updated checker accepted the installed pair before the final additional mixed-option guard was added; that guard is covered by the observed ON caches but was not rechecked on GPU.
- Switching to HIP rebuilt without the option and removed front arguments, but carried the SDMA entry because the old front options were already removed by the time the mixed hook ran. The hook now checks the old config; a real switch-off after the fix removed the entry and front args and showed `STRATA_MIXED_SPLIT=OFF`. Switching back rebuilt with it ON and restored the expected config; the launch check accepted it.
- The docs cloned the default branch, not the preview branch; they now name the preview branch and the existing-file options. The engine startup also warned that its version was older than setup expected; no update was performed. Setup printed a misleading generic parallel-requests suggestion after a mixed install; the mixed config still enforces one request.

## Replays

Untraced, fresh servers, the same recorded 106-request input with pauses and greedy sampling. Text only (vision removed from both config copies); generated lengths differ. The partial second mixed run is not included in the comparison. A single completed run per setup cannot establish spread or a speed advantage.

| Run | Requests | Engine decode tok/s | phase_tps overall tok/s | median TTFT s | draft acceptance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mixed 1 | 106 | 129.69 | 129.34 | 3.58 | 83.10% |
| HIP 1 | 106 | 123.50 | 123.14 | 3.285 | 83.59% |
| Mixed 2 | 88 completed; stopped on next | not comparable | not available | not available | not available |
| HIP 2 | not run (safety stop) | — | — | — | — |

Effective engine startup options for both: `--expert-cache auto --mmap-experts --prefill auto --spec 4 --spec-min-p 0.5 --mtp-max-t 2 --mtp-window 16384 --pipeline-windows 2 --max-context 262144 --kv int8 --kv-resident 0 --vram-reserve-mib 700 --prompt-cache 6 --prompt-cache-spread --conversation-cache-slots 4 --conversation-cache-min-tokens 8192 --layer-split auto`, with the same model, pack, profile and MTP. Mixed additionally used `--front-layers 15 --front-arg --vram-reserve-mib --front-arg 450`. The mixed startup reported `spec=4 mtp_max=2`; overlap was disabled beside pipeline windows. The front stage reported **7680 slots, 10.71 GiB**, 7680 of 7680 profiled pairs filled; its auto calculation was 4941 slots before the profile fill. The same 7680-slot line appeared in mixed 2. The docs now show the completed pair with its single-run limitation, not a spread.

## Safety and validation

Baseline at 16:02:00: no compute/memory fault found since boot; the 15:01:29 display `optc31_disable_crtc` REG_WAIT timeout and AMD/NVIDIA initialization lines at 15:01–15:02 were recorded. The earlier 0095 stop had been cleared by the Human User; its marker was absent. Boot identity was unchanged; no coredumps before or after. Swap rose from 0 to 487 MiB. AMD resume/init record lines appeared at 16:03:15–16:03:16. Workqueue restore record signals occurred at 16:13:33–16:23:28 and 16:50:08–16:54:38. Driver-pause lines: mixed 1, 27 (largest 1.948 s); HIP 1, 14 (largest 0.772 s); partial mixed 2, 20 (largest 1.369 s). Engine pause lines carry no individual wall-clock timestamps; run starts were 16:13:19, 16:30:35 and 16:49:36 respectively. No new kernel stop signal was found. All GPU processes had `HSA_ENABLE_SDMA=0`.

CPU checks after changes: vanilla-off 6/6; mixed setup tests 19 passed; existing 0093 mixed CPU CTests 2/2; all 63 `tools/test_setup_*.py` files passed with `PYTHONPATH=.`. An initial run without `PYTHONPATH=.` stopped at an import error in `test_setup_download_length.py`; the corrected full run passed. CPU CTests used the existing known-good 0093 build, not a new build.
