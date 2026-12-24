# Report 0182

**Status: Completed.** The unused builds are gone: **130 folders, 62.7 GB.** Free disk space rose from **61.8 to 124.5 GB** (`df`: 58G to 116G; the disk is 87% full instead of 94%). No GPU runs, no builds.

- **The Human User approved the whole list** before anything was deleted: "OK, delete exactly this list."
- **Deleted with the script only,** and exactly the approved list: 130 of 130, nothing skipped, nothing added.
- **Everything kept is still there** and finds its libraries (the script's last line). The engines and picture readers in report 0176's clone have the same checksums as in report 0179.

## What went

| | Folders | GB |
|---|---:|---:|
| Top level of the working directory: `build-0085` to `build-0107`, `build-hip`, `build-front-cuda`, `engine`, `engine-front` | 37 | about 25 |
| Engine builds in `out/`, handoffs 0109 to 0176 | 61 | about 30 |
| Built by pi in its benchmark sessions (`work/build`), handoffs 0123 to 0156 | 32 | 8.0 |

- **pi's builds** are not Strata: they are what pi compiled from its own benchmark work. The sources in the `work` folders stay.
- **The build settings of every deleted folder** (`CMakeCache.txt`, `BUILD.json`) are in `out/handoff-0182/caches/`.

## What stayed, and why

| Folder | GB | Why |
|---|---:|---|
| `build-0093-hip`, `-cuda`, `-vision-hip`, `-vision-cpu` | 4.1 | the Human User's config |
| `out/handoff-0176/clone` (six build and engine folders) | 0.8 | engines of the current runs |
| `out/handoff-0128/build-vision-cuda` | 0.3 | picture reader for the 4070 alone (reports 0180, 0174) |
| `out/handoff-0127/mixed/engine` | 0.1 | picture reader in configs of report 0178 |

- **Left out as "run data", "tracked" or "running":** none. Every folder that stayed is there because a config or the current runs need it.
- **Not found by the script:** 22 single engine files, 1.2 GB together, in `out/handoff-0145` to `0173` (`cuda/strata`, `hip/strata`). They are copies without a build folder around them. They were on neither
  list, so I left them. They are the engines the replays of those reports ran on, so those can still be repeated without a build.

## What no longer starts

- **`strata-iq3_xxs.json`** (`run-iq3_xxs.sh`): needed `engine` and `engine-front`. Setup builds them again.
- **`strata-iq3_xxs-mixed-bench.json`:** needed `engine`.
- **`strata-iq3_xxs-mixed.json`:** needed the four `build-0092-*`.
- **Crash analysis of 2026-11-19** (a Python segfault, outside the repository) names the four `build-0085-*`, which are gone.

`strata-iq3_xxs-mixed-maxperf.json` has all its programs. I did not start it (no GPU runs).

The Human User knew this from the list. The three configs and their run scripts are still there.

## Checks

- **Before:** report 0181 was there; no engine, benchmark or build was running.
- **`git status`:** one change, as expected: `engine-front/` was an untracked folder and is no longer listed.
- **References from elsewhere:** I searched the Human User's other Strata folders and settings for paths into the deleted folders, and the working directory for links into them. Only the crash analysis above and one old failed update log
  named any.

## The largest things left

16 GB are left in the working directory, 12 of them in `out/`. For the Human User to decide on; nothing of this was deleted.

| | GB | Needed? |
|---|---:|---|
| `build-0093-hip` | 1.9 | yes, the Human User's config |
| `build-0093-cuda` | 1.7 | yes, the Human User's config |
| `out/handoff-0109` | 1.4 | three clones of the repository, whose builds are gone now; its results are in there too |
| `out/handoff-0176` | 1.3 | yes, engines of the current runs |
| `out/handoff-0128` | 0.8 | the picture reader yes; the rest are pi benchmark results (0.5 GB) |

There is little left to gain here: the working directory now takes about 2% of the disk.

## Files

`out/handoff-0182/`: `list.txt`, `plan-approved.json`, `delete.txt`, `caches/`, `df-before.txt`, `df-after.txt`.
