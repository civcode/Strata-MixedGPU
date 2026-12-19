# Report 0132 — restores before non-finite logits

**Found the Human User’s daily maxperf event.** In `daily-maxperf.log:25035–25037`, the November 0093 build restored a **106,783-token checkpoint**, read 450 of the remaining 455 prompt tokens, then reported #879 at **107,233** (row 0). Two separate benchmark runs failed at exactly the same position; **14 other runs restored the same length and finished the same 107,238-token prompt**. This pins down a recurring detection point, not a bad cache entry or a build regression.

## Combined census

| Build cohort | Live restores | Checkpoint restores | #879 after live / checkpoint | #879 without a logged restore in that request | All initial #879 |
|---|---:|---:|---:|---:|---:|
| November | 31 | 1,196 | 1 / 35 | 10 | 46 |
| December | 13,139 | 218 | 3 / 1 | 0 | 4 |
| **Total** | **13,170** | **1,414** | **4 / 36** | **10** | **50** |

**40 of 14,584 restores** were followed by #879 in the same request. This is a count of observations, not an estimated failure probability. The sample includes replays, different models, debug builds, HIP-only runs and mixed splits. A single December source (`log-087.log`) supplies 12,637 live restores without #879. `log-016.log`, the November R9700 debug executable, supplies 31 of the 50 events. Neither source is an independent build comparison. The November row includes 62 successful checkpoint restores *run* in December with the November 0093 executable. Run month and build cohort are separate columns; executable paths identify build families, not binary hashes.

- [Per-run and per-build census](report-0132-runs.csv): one row per scoped run or external engine-start segment containing a park, restore or initial event; `source_log` plus `start_line` identifies it. Counts exclude duplicate excerpts. Two undated preambles contribute no restores or events.
- [All 50 events](report-0132-events.csv): source alias, build, line, park-to-restore interval when identifiable, restore kind/length, bad position, token distance and diagnostic fields. For the ten events without a same-request restore, the last restore seen **in that engine start**, if any, is in `prior_restore_*`; subtraction across requests would not measure distance into the failed request. Two were decode windows and one was a batch-slot failure. A blank is unknown or not applicable, not zero.
- Full restore table and local provenance: `out/handoff-0132/restores.csv` and `out/handoff-0132/logs/index.csv`. The table also includes the ten event-only rows, marked `no same-request restore`.

### The daily event and its closest controls

| Named source (engine start) | Host build | Inferred park → restore → #879 lines | Parked live → checkpoint | `parked=` | Intervening request work* | Restore time |
|---|---|---|---|---:|---:|---:|
| `daily-maxperf.log` (Nov 23 18:05) | 0093 HIP | 25029 → 25035 → 25036 | 107,172 → 106,783 | 4 | 6.854 s | 167.3 ms |
| `log-263.log` (Nov 24 00:32) | 0093 HIP | 769 → 775 → 776 | same | 4 | 6.824 s | 176.0 ms |
| `log-270.log` (Dec 10 16:49) | 0097 preview | 739 → 745 → 746 | same | 4 | 7.313 s | 159.6 ms |

\*Sum of the logged read and generation times of the intervening request, **not wall-clock park age**. In each case one other conversation ran: it read 9,529 tokens from zero, generated 353, and was parked at 9,881; no other restore intervened. No request-pause line, matching-length front Drop, eviction increment, partial retained-K/V warning or Unpark error appeared in that interval. The 107,172 park recorded zero `reused_kv_bytes`. Each failure was at +450, five tokens before prompt end. The next cleanup dropped four *other* parked lengths. That helps identify the incoming image by elimination; it does not verify its key or contents. The named runs have separate startups and different measured restore/request times; they are not duplicate log copies. Report 0097 independently identifies its run as a replay.

All 14 successful length-matched controls also had a checkpoint, one intervening request reading 9,529, one park, no intervening restore, and a 455-token suffix. Thirteen had `parked=4`. For example, `log-249.log:2008` on 0093 restored after 7.125 s of intervening work, with no request-pause line, no partial K/V warning, no matching Drop and no eviction increment; it read all 455 tokens and generated 853. Equal counts and lengths do **not** establish byte-identical input or snapshots.

### What carries across sources

- **Strongest ordering result:** 44 of 47 prompt-window failures were detected exactly **five tokens before prompt end**, including all 31 events in `log-016.log`. Distance from the restore itself varied: +0 and +2 occurred in the December live tests, but some November failures appeared thousands of tokens after a restore, and ten November events had no same-request parked restore. The tail position describes detection, not the time corruption began. It is not a pre-restore predictor.
- **No separating cache or pressure signal:** November event restores span 7,499–164,318 tokens (event-free: 66–236,946) and occupancy 1–4 (event-free: 0–4). Of 36 November event restores, 22 have an identifiable park. Each had one intervening request; reported intervening work ranged from 2.430 to 39.754 s, inside the clean range of 0.464–248.284 s. Both groups include intervening reads, zero eviction increments, no request-pause line, and both zero and positive K/V bytes reused at park. December event depths and switch counts also overlap clean cases; see matched examples below. None of the matched event intervals had a length-matching Drop. No partial retained-K/V warning or front Unpark diagnostic distinguishes event rows. Lack of front output is not evidence that images matched. Do not equate absence of a front line on a HIP-only build with a successful mixed-front Unpark.
- **What cannot be compared:** Daily engine lines do not timestamp individual parks/restores or identify the client. Where the park is ambiguous the table leaves its interval blank. Where one intervening completed request is identified, it establishes one other conversation; several requests need not mean several clients. The originals have no aligned per-engine pause probe for these event intervals. The benchmark phase-based ages and sampled probe steps below are not interchangeable with intervening engine work. No column here verifies that the state used to produce logits was correct.

## Original handoff runs: census

Counts are live / checkpoint / initial #879, **per named run**, not sums over repetitions. The scan included the shortened, retried and startup attempts (42 run-state engine logs). The historical bench logs bundled inside the 0130/0131 source clones had no matching restore or event. The daily maxperf event is in the additional sources above, not in this 42-run subtotal.

| Handoff | Engine build | Run(s) | Live | Checkpoint | #879 |
|---|---|---|---:|---:|---:|
| 0128 | 0127 `8e06a12af` | `nv`, `r9700`, `2xr9700`, `1+1`, `1+1-16GB`, `1+2`, `maxperf`, each `-1`, `-2`, `-3` | 0 | 0 | 0 |
| 0128 | 0127 | `crashed-runs-2018/nv-1`, `restart-missing-pi/nv-1` | 0 | 0 | 0 |
| 0129 | 0127 | `2xr9700-serial`, `maxperf-hwq2`, `1+2-stage0`, each `-1`, `-2`, `-3`; also `retry/1+2-stage0-1` | 0 | 0 | 0 |
| 0130 | `fb45a859a` | `arena-1`, `arena-2`, `mmap-1`, `mmap-2`, `startup-attempt/arena-1` | 0 | 0 | 0 |
| 0131 | `fb45a859a` | `old-1` | 102 | 12 | 0 |
| 0131 | `fb45a859a` | `old-2` | 147 | 9 | 0 |
| 0131 | `7e7826bd2` | `new-1` | 115 | 12 | 3 |
| 0131 | `7e7826bd2` | `new-2` | 135 | 9 | 0 |
| **Total** | | | **499** | **42** | **3** |

Thus the 0127 build contributes no logged restores, the 0130 build 249 live + 21 checkpoint, and the 0131 build 250 live + 21 checkpoint. Zero logged restores is not evidence that a build restores safely. Ordinary reuse of the active conversation is not a parked restore. The #267 verify timeouts in 0129 are not #879s.

## The three events in the original scope

Line numbers below refer to `scoped-131-runs-new-1.log`. All three host restore lines were immediately followed by the initial #879 line, at row 0, 0 and 2 of the failing prompt window respectively. Each full-prompt retry succeeded. The interval columns end **before** the restore, so the retry is not counted as an intervening read.

| Park → restore → #879 lines | Client | Restored → first bad position (distance) | `parked=` at restore | Approx. age, s | Other clients / requests / parks / restores | Prompt tokens actually read in between, in order | Largest probe step, ms | K/V bytes reused at park |
|---|---|---|---:|---:|---|---|---:|---:|
| 655 → 662 → 663 | pi-2 | 79,093 → 79,093 (+0) | 2 | 4.4 | 1 / 1 / 1 / 1 | 1,110 | 0 | 885,474,048 |
| 718 → 725 → 726 | pi-1 | 86,836 → 87,003 (+167) | 1 | 27.5 | 1 / 1 / 1 / 1 | 31 | 51 | 981,934,080 |
| 811 → 824 → 825 | pi-2 | 99,497 → 99,499 (+2) | 2 | 9.0 | 2 / 2 / 2 / 2 | 611; 35 | 35 | 1,124,445,696 |

For **each** row: build `7e7826bd2`, live park and restore lengths equal; no intervening engine request-pause line, length-matching `front Drop`, or host eviction. No `retained K/V reused for X of its Y tokens` line and no front `Unpark` diagnostic. The five front Drop lines in `new-1` came **after** the failures, during cleanup, for other lengths. Neither host park nor restore prints the key, so key equality and a missing or stale front part cannot be checked directly.

## Within the original scope: comparison and limits

- **Run, build and restore kind:** `new-1` also had 124 event-free restores; `new-2` had 144. Of the 538 event-free restores, 496 were live. Three clustered observations do not establish a build effect (report 0131), nor does this sample rule out checkpoint failures.
- **Length, occupancy and age:** Event-free lengths ranged from 5,076 to 126,557; 162 were at least 79,093. Both occupancy counts occurred without failure (530 at 2; eight at 1). Known event-free age estimates spanned 1.1–185.2 s. No observed depth, occupancy or wait threshold separates the events.
- **Conversation switches and prompt reads:** Matched event-free intervals had one to five intervening requests, one or two identified other clients, one to five parks and zero to five restores. Individual reads spanned 17–103,639 tokens. As concrete controls, `new-1` restore lines **642, 719 and 800** respectively match the three events on live kind, occupancy, other-client/park/restore counts and absence of an engine pause line. They restored 77,326, 85,554 and 101,984 tokens without #879.
- **Pauses:** 288 matched event-free intervals also had no engine request-pause line; others had request readings up to 8,877 ms. The engine reports accumulated paused time for a request, not the longest continuous stall. Independent probe steps ranged from 0 to 4,398 ms in measured event-free intervals. Neither measure singles out the failures; no pause line does not mean zero paused time.
- **K/V, evictions and front state:** Positive `reused_kv_bytes` at park occurred in 514 matched event-free cases as well as all three events. It is not the partial retained-K/V warning; that warning was absent throughout. No matched event-free interval had a matching-length Drop or positive eviction count either. There is no per-restore front success record, key/length comparison or state checksum here. A host/front mismatch is neither demonstrated nor excluded.

## Reproducing the table

From the repository root, with the archived inputs present: `python3 out/handoff-0132/analyze.py > out/handoff-0132/counts.txt`. Outputs include `restores.csv`, `events.csv`, `run-census.csv`, the raw-versus-deduplicated `external-runs.csv` and `duplicate-lines.csv`. No build or GPU process; originals unchanged.

The home-directory search included hidden directories, extensionless files, text and rotated logs, and gzip contents. It did not follow symlinks, enter other mounts, the two model directories, the already-scoped output trees, dependency trees, version-control objects or agent session/transcript trees. Binary matches and quoted/tool-result text were not counted; only actual, line-anchored engine records qualified. Three unrelated non-log legacy archives marked `.gz` could not be decompressed. The local index maps each copy to its original path, observed timestamp range, file mtime and startup executable(s). Its timestamps bound the *dated lines*, not necessarily the final request. `find-logs.sh` and `archive.py` document collection; `collect` and `add-scoped` are for a fresh archive, not needed to rerun analysis on the copies.

270 additional log files qualified, including 212 with parks but no restore/event. The index also includes the 42 scoped copies. Split appended files at each engine start. The scan found 14,635 raw restore lines and 54 raw initial event lines across the two sets. Fifty-one restore lines and four event lines were copied excerpts: match the full engine line **and both neighboring lines** across sources, prefer the longer log, never collapse repeats within one log. No overlap with the original 42-run set was found. Retries and `after non-finite` lines are not events.

For the external logs, match live parks by length and checkpoint parks by a compatible live length; exclude the outgoing park and observed Drops. A later Drop of an unreparked unique length rules that image out. Accept only a single compatible candidate; retain ambiguous candidates rather than arbitrarily consuming one. This can leave intervals unresolved. `engine_work_s` sums intervening read/generation time, `evictions` is the change in the cumulative park-line counter over the matched interval. Neither identifies a specific evicted key. In the original handoff logs the counters were zero throughout.

Park and restore lines are ordered but untimestamped. The table joins engine prompt length and generated count to each pi client’s reported usage (input + cache read, output); a prompt length unique to a client can also identify it on a cancelled attempt. For live restores the parked length must match; for checkpoints the client must match and its parked live length may be longer. Only a single compatible outstanding park is accepted. Eight event-free rows have no unambiguous park; their interval fields are blank, not zero. Distinct clients are reported separately from request/park/restore counts. The script does not infer a key from a length.

Age is a **request-start proxy**: the phase sample time minus request elapsed time for the request that parks the image, subtracted from the corresponding start of the restoring request. It includes boundary overhead; it is not an exact image residence time. Ambiguous sampled starts are left blank. Probe values are the largest same-engine-PID `evicted_ms` increase between two consecutive probe samples wholly inside that estimated interval; boundary steps and vision processes are excluded. This can miss pauses near either end. Event position minus restored tokens is exact from the engine text; it is not the count of successfully emitted tokens.
