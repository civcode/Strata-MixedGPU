# Report 0132 — restores before non-finite logits

**Three of 541 logged restores were followed by #879 in the same request. All three were live restores in `0131/new-1`; none of the measured park-to-restore conditions distinguished them from successful restores in that same run.** Two failures were within two tokens of the restored length. That localizes where the bad logits were detected, not where the bad state originated.

## Census

Counts are live / checkpoint / initial #879, **per named run**, not sums over repetitions. The scan included the shortened, retried and startup attempts (42 run-state engine logs). The historical bench logs bundled inside the 0130/0131 source clones had no matching restore or event. The Human User’s old-engine event after a 106,783-token checkpoint restore is described in report 0130, not present in the scoped run logs and not counted here.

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

## The three events

Line numbers below refer to `out/handoff-0131/runs/run-state/new-1/engine.log`. All three host restore lines were immediately followed by the initial #879 line, at row 0, 0 and 2 of the failing prompt window respectively. Each full-prompt retry succeeded. The interval columns end **before** the restore, so the retry is not counted as an intervening read.

| Park → restore → #879 lines | Client | Restored → first bad position (distance) | `parked=` at restore | Approx. age, s | Other clients / requests / parks / restores | Prompt tokens actually read in between, in order | Largest probe step, ms | K/V bytes reused at park |
|---|---|---|---:|---:|---|---|---:|---:|
| 655 → 662 → 663 | pi-2 | 79,093 → 79,093 (+0) | 2 | 4.4 | 1 / 1 / 1 / 1 | 1,110 | 0 | 885,474,048 |
| 718 → 725 → 726 | pi-1 | 86,836 → 87,003 (+167) | 1 | 27.5 | 1 / 1 / 1 / 1 | 31 | 51 | 981,934,080 |
| 811 → 824 → 825 | pi-2 | 99,497 → 99,499 (+2) | 2 | 9.0 | 2 / 2 / 2 / 2 | 611; 35 | 35 | 1,124,445,696 |

For **each** row: build `7e7826bd2`, live park and restore lengths equal; no intervening engine request-pause line, length-matching `front Drop`, or host eviction. No `retained K/V reused for X of its Y tokens` line and no front `Unpark` diagnostic. The five front Drop lines in `new-1` came **after** the failures, during cleanup, for other lengths. Neither host park nor restore prints the key, so key equality and a missing or stale front part cannot be checked directly.

## Comparison and limits

- **Run, build and restore kind:** `new-1` also had 124 event-free restores; `new-2` had 144. Of the 538 event-free restores, 496 were live. Three clustered observations do not establish a build effect (report 0131), nor does this sample rule out checkpoint failures.
- **Length, occupancy and age:** Event-free lengths ranged from 5,076 to 126,557; 162 were at least 79,093. Both occupancy counts occurred without failure (530 at 2; eight at 1). Known event-free age estimates spanned 1.1–185.2 s. No observed depth, occupancy or wait threshold separates the events.
- **Conversation switches and prompt reads:** Matched event-free intervals had one to five intervening requests, one or two identified other clients, one to five parks and zero to five restores. Individual reads spanned 17–103,639 tokens. As concrete controls, `new-1` restore lines **642, 719 and 800** respectively match the three events on live kind, occupancy, other-client/park/restore counts and absence of an engine pause line. They restored 77,326, 85,554 and 101,984 tokens without #879.
- **Pauses:** 288 matched event-free intervals also had no engine request-pause line; others had request readings up to 8,877 ms. The engine reports accumulated paused time for a request, not the longest continuous stall. Independent probe steps ranged from 0 to 4,398 ms in measured event-free intervals. Neither measure singles out the failures; no pause line does not mean zero paused time.
- **K/V, evictions and front state:** Positive `reused_kv_bytes` at park occurred in 514 matched event-free cases as well as all three events. It is not the partial retained-K/V warning; that warning was absent throughout. No matched event-free interval had a matching-length Drop or positive eviction count either. There is no per-restore front success record, key/length comparison or state checksum here. A host/front mismatch is neither demonstrated nor excluded.

## Reproducing the table

From the repository root: `python3 out/handoff-0132/analyze.py > out/handoff-0132/counts.txt`. `out/handoff-0132/restores.csv` has one row per restore, including park, restore and event line references. No build or GPU process; input logs unchanged.

Park and restore lines are ordered but untimestamped. The table joins engine prompt length and generated count to each pi client’s reported usage (input + cache read, output); a prompt length unique to a client can also identify it on a cancelled attempt. For live restores the parked length must match; for checkpoints the client must match and its parked live length may be longer. Only a single compatible outstanding park is accepted. Eight event-free rows have no unambiguous park; their interval fields are blank, not zero. Distinct clients are reported separately from request/park/restore counts. The script does not infer a key from a length.

Age is a **request-start proxy**: the phase sample time minus request elapsed time for the request that parks the image, subtracted from the corresponding start of the restoring request. It includes boundary overhead; it is not an exact image residence time. Ambiguous sampled starts are left blank. Probe values are the largest same-engine-PID `evicted_ms` increase between two consecutive probe samples wholly inside that estimated interval; boundary steps and vision processes are excluded. This can miss pauses near either end. Event position minus restored tokens is exact from the engine text; it is not the count of successfully emitted tokens.
