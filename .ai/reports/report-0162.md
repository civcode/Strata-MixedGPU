# Report 0162

**Status: Completed.** All eight replays ran back to back in the planned order: `nv`, `r1`, `g4`, `g4-32`, `2x`, `c3-34`,
`c3df14-32`, `nv`.

**Slice:** `session-0156a` late (`--start 66 --limit 42`). Report 0157 is conclusive by the handoff's rule, and this
slice has the smallest sum (0.484; the next is 1.175). The numbers are in report 0157, "The slice for handoff 0162".

**Results** (one run per config; within about 3% is undecided):
- **Both 1+2 configs beat every single card and `2x`, in decode and in prompts.** Against `2x`: `c3-34` +8.3% decode and
  +10.6% prompt, `c3df14-32` +6.2% and +12.4%.
- **Between the two, speed is undecided** (decode -2.0%, prompt +1.6% for `c3df14-32`). `c3df14-32` draws less power
  (425 W against 477 W) and its R9700 `07:00.0` runs quieter.
- **1+1 at 32 GB (`g4-32`) matches the better single card on each measure:** decode of the 4070 (+2.2%) and prompts of
  the R9700 (-1.8%), both undecided. It is far ahead of each card on that card's weak side.
- **1+1 at 16 GB (`g4`) does not beat the single cards:** decode is 6.0% behind the 4070, and prompts are 24% behind an
  R9700 with its full 32 GB. It reads prompts at 2.3 times the 4070's rate.
- **One R9700 alone (`r1`)** reads prompts at 3.0 times the 4070's rate and decodes 17.8% slower. It ran with `2x`'s
  draft settings, which may understate its decode (see "Limits").

## How the runs went

- `HSA_ENABLE_SDMA=0` was set in every config and environment. Every start reported `"drafting": "mtp"`.
- Engines: report 0155's builds (`aea8877ab`) for every config.
- GPU time: 57 minutes of the 110.
- Checks: all eight after-run checks were normal, the kernel excerpts are empty, and no GPU process is left running.
- Every run: 42 requests, 0 errors, 0 prompt mismatches, 53,937 tokens read. The warm-up is 175,708 tokens.
- No engine change and no build.

## Starts (task 1)

| Config | Layers and expert slots of all experts there | Experts without a slot (CPU or PCIe) | Drafter | VRAM free after load, MiB | Low-VRAM warning |
|---|---|---:|---|---|---|
| `nv` | 4070: 0-47, 5,499 of 24,576 | 19,077 | 4070 | 295 | yes, 171 MiB |
| `r1` | `03:00.0`: 0-47, 13,068 of 24,576 | 11,508 | `03:00.0` | 644 | no |
| `g4` | 4070: 0-14, 7,658 of 7,680; `03:00.0`: 15-47, 6,427 of 16,896 | 10,491 | 4070 | 557; 16,782 (16,550 reserved) | no |
| `g4-32` | 4070: 0-14, 7,595 of 7,680; `03:00.0`: 15-47, 15,438 of 16,896 | 1,543 | 4070 | 559; 530 | yes, 454 MiB |
| `2x` | `03:00.0`: 0-23, 12,288 of 12,288; `07:00.0`: 24-47, 12,288 of 12,288 | 0 | `07:00.0` | 5,880; 3,558 | no |
| `c3-34` | 4070: 0-14, 7,680 of 7,680; `03:00.0`: 15-33, 9,728 of 9,728; `07:00.0`: 34-47, 7,168 of 7,168 | 0 | `07:00.0` | 1,005; 8,190; 11,324 | no |
| `c3df14-32` | 4070: 0-13, 7,168 of 7,168; `03:00.0`: 14-31, 9,216 of 9,216; `07:00.0`: 32-47, 8,192 of 8,192 | 0 | 4070 | 477; 9,648; 10,386 | no |

- **Context:** 262,144 tokens in every start. The longest prompt was 229,440.
- **CPU pool:** 15 workers per engine process. The mixed configs run two processes, so two pools.
- **`nv` and `g4` on the 0155 builds:** only the engine paths changed, and their settings still apply. The slots,
  drafter card and free VRAM are the same as on the 0149 engines. `g4` still logs the front drafter, the guess gate at
  theta 0.40, window stream priority -2 and the mixed decode pipeline with two windows.
- **`g4-32`:** `g4` with a host reserve of 300 MiB, as in report 0147. The server then keeps 32,768 K/V cells resident
  instead of 4,096.
- **`r1`: three changes to `2x`.**
  - One card (`"gpu": 0`) without the layer split.
  - No `--pipeline-windows`, which needs two stages.
  - No `--mmap-experts`. `2x` holds every expert in VRAM; one card does not, and report 0118 measured much slower
    prompts through the file cache. `r1` has its experts in a RAM arena, as `nv` and `g4` do. **This is my deviation
    from "`2x` with that one card".** It gives `r1` a fairer speed but costs it about 40 GB of RAM.

## Results per config (tasks 2 and 3)

The three tables have the same rows. All figures are for the timed part, after the warm-up.

**Speed** (tok/s; phase seconds in brackets):

| Config | Decode | Thinking | Tool calls | Drafts accepted | Prompt (median) | Wall s | Generated |
|---|---:|---|---|---:|---|---:|---:|
| `nv` (1) | 108.32 | 96.1 (98) | 117.3 (142) | 81.1% | 421 (298) | 416.8 | 28,107 |
| `r1` | 88.90 | 79.3 (146) | 94.8 (176) | 76.5% | 1,280 (1,026) | 412.9 | 30,388 |
| `g4` | 101.64 | 88.0 (127) | 112.7 (125) | 70.9% | 974 (714) | 356.9 | 27,693 |
| `g4-32` | 110.48 | 91.7 (109) | 124.8 (130) | 70.5% | 1,257 (883) | 331.9 | 28,740 |
| `2x` | 127.49 | 108.3 (96) | 142.1 (112) | 84.8% | 1,436 (1,067) | 296.4 | 29,347 |
| `c3-34` | 138.13 | 117.3 (89) | 155.7 (93) | 85.2% | 1,588 (1,217) | 266.3 | 28,100 |
| `c3df14-32` | 135.34 | 113.9 (84) | 151.8 (104) | 81.3% | 1,613 (1,216) | 271.5 | 28,281 |
| `nv` (2) | 107.89 | 96.3 (105) | 117.5 (138) | 80.9% | 423 (295) | 422.4 | 28,648 |

**RAM and CPU:**

| Config | MemAvailable min GB | Used avg / peak GB | PSS / RSS peak GB | Swap peak MiB | CPU % avg / peak | CPU package W | CPU experts, share of the decode window |
|---|---:|---|---|---:|---|---:|---:|
| `nv` (1) | 7.1 | 53.3 / 53.3 | 48.7 / 48.8 | 720 | 38.6 / 56.1 | 99.7 | 28.8% |
| `r1` | 11.6 | 48.8 / 48.9 | 45.1 / 45.3 | 728 | 43.4 / 55.5 | 90.4 | 5.6% |
| `g4` | 4.8 | 55.4 / 55.7 | 52.0 / 82.7 | 722 | 56.8 / 92.6 | 97.6 | 8.2% |
| `g4-32` | 4.6 | 55.5 / 55.9 | 52.0 / 82.7 | 717 | 49.1 / 97.2 | 85.4 | 0.3% |
| `2x` | 49.8 | 10.6 / 10.7 | 29.6 / 29.8 | 717 | 4.4 / 9.1 | 41.2 | 0% |
| `c3-34` | 45.6 | 14.6 / 14.9 | 51.6 / 52.4 | 713 | 5.6 / 11.2 | 44.1 | 0% |
| `c3df14-32` | 45.4 | 14.8 / 15.1 | 51.6 / 52.8 | 709 | 5.5 / 11.3 | 43.7 | 0% |
| `nv` (2) | 7.4 | 53.1 / 53.1 | 48.7 / 48.7 | 757 | 38.6 / 56.3 | 99.8 | 28.7% |

- **PSS and RSS mislead for `2x`, `c3-34` and `c3df14-32`:** they map the model files, so their PSS includes page cache the
  system can take back. "Used" is the RAM they really need. In `g4` and `g4-32`, RSS counts the shared arena twice.
- **The pool's busy share is not logged.** The last column is the time the decode loop spends in CPU experts, from the
  engine's decode-timing lines.

**Power, VRAM and fans** (order: 4070 / `03:00.0` / `07:00.0`; energy is cards plus CPU package over the timed part):

| Config | Cards, average W | All cards W | J per token | VRAM peak GB | Fan duty average % | Fan duty peak % |
|---|---|---:|---:|---|---|---|
| `nv` (1) | 156 / 12 / 13 | 181 | 4.17 | 15.5 / 0.1 / 0.1 | 42 / 25 / 25 | 100* / 25 / 25 |
| `r1` | 11 / 247 / 13 | 271 | 4.91 | 0 / 31.5 / 0.1 | 0 / 54 / 25 | 0 / 60 / 25 |
| `g4` | 117 / 192 / 13 | 322 | 5.41 | 15.2 / 15.7 / 0.1 | 32 / 43 / 25 | 40 / 56 / 25 |
| `g4-32` | 125 / 203 / 13 | 340 | 4.92 | 15.2 / 31.5 / 0.1 | 34 / 46 / 25 | 42 / 58 / 25 |
| `2x` | 10 / 183 / 234 | 428 | 4.74 | 0 / 26.3 / 28.5 | 0 / 45 / 67 | 0 / 60 / 80 |
| `c3-34` | 115 / 181 / 181 | 477 | 4.94 | 14.7 / 24.1 / 21.0 | 34 / 44 / 50 | 52 / 53 / 66 |
| `c3df14-32` | 134 / 171 / 120 | 425 | 4.50 | 15.3 / 22.6 / 21.9 | 36 / 42 / 33 | 48 / 49 / 45 |
| `nv` (2) | 156 / 12 / 13 | 182 | 4.15 | 15.5 / 0.1 / 0.1 | 43 / 25 / 25 | 100* / 25 / 25 |

\* A burst at the end of the warm-up that ends within seconds. The histogram below has the rest.

**Fan histogram** (5-point bands of duty, share of the timed part; bands under 1% left out; idle cards left out):

| Config | 4070 | R9700 `03:00.0` | R9700 `07:00.0` |
|---|---|---|---|
| `nv` (1) | 30-35: 8%, 35-40: 33%, 40-45: 26%, 45-50: 20%, 50-55: 10% | idle | idle |
| `r1` | off | 40-45: 1%, 45-50: 11%, 50-55: 42%, 55-60: 45%, 60-65: 1% | idle |
| `g4` | 30-35: 73%, 35-40: 26%, 40-45: 1% | 20-25: 2%, 25-30: 4%, 30-35: 5%, 35-40: 6%, 40-45: 50%, 45-50: 28%, 50-55: 4% | idle |
| `g4-32` | 30-35: 70%, 35-40: 20%, 40-45: 10% | 25-30: 2%, 30-35: 3%, 35-40: 3%, 40-45: 32%, 45-50: 43%, 50-55: 15%, 55-60: 2% | idle |
| `2x` | off | 25-30: 3%, 30-35: 3%, 35-40: 5%, 40-45: 34%, 45-50: 42%, 50-55: 8%, 55-60: 4% | 45-50: 2%, 50-55: 7%, 55-60: 16%, 60-65: 21%, 65-70: 14%, 70-75: 18%, 75-80: 22%, 80-85: 1% |
| `c3-34` | 30-35: 57%, 35-40: 28%, 40-45: 13%, 45-50: 1% | 20-25: 1%, 25-30: 3%, 30-35: 3%, 35-40: 6%, 40-45: 54%, 45-50: 29%, 50-55: 4% | 25-30: 4%, 30-35: 4%, 35-40: 2%, 40-45: 18%, 45-50: 23%, 50-55: 16%, 55-60: 12%, 60-65: 21% |
| `c3df14-32` | 30-35: 34%, 35-40: 35%, 40-45: 30%, 45-50: 1% | 25-30: 4%, 30-35: 8%, 35-40: 10%, 40-45: 64%, 45-50: 14% | 20-25: 12%, 25-30: 31%, 30-35: 22%, 35-40: 16%, 40-45: 18% |
| `nv` (2) | 30-35: 10%, 35-40: 28%, 40-45: 21%, 45-50: 28%, 50-55: 12% | idle | idle |

**Values at each start** (R9700s: edge / junction / memory °C, fan duty; 4070: core °C, fan duty):

| Config | 4070 | `03:00.0` | `07:00.0` |
|---|---|---|---|
| `nv` (1) | 42, 0% | 53 / 53 / 54, 24.7% | 46 / 47 / 50, 24.7% |
| `r1` | 46, 39% | 37 / 37 / 37, 24.7% | 33 / 34 / 36, 24.7% |
| `g4` | 44, 0% | 65 / 66 / 77, 55.7% | 33 / 34 / 36, 24.7% |
| `g4-32` | 44, 30% | 63 / 64 / 70, 35.7% | 33 / 35 / 36, 24.7% |
| `2x` | 45, 30% | 64 / 64 / 71, 44.7% | 33 / 35 / 36, 24.7% |
| `c3-34` | 44, 0% | 68 / 69 / 76, 47.8% | 54 / 57 / 67, 67.8% |
| `c3df14-32` | 46, 30% | 67 / 67 / 73, 38.8% | 54 / 57 / 64, 38.8% |
| `nv` (2) | 47, 32% | 67 / 68 / 74, 42.7% | 60 / 62 / 68, 36.9% |

## Comparisons

`nv` is the mean of its two runs (decode 108.1, prompt 422). They differ by -0.4% in decode and +0.3% in prompt, so
there is no measurable drift.

| Pair | Decode | Prompt | Thinking | Tool calls |
|---|---:|---:|---:|---:|
| `g4` vs `nv` | -6.0% | +130.7% | -8.6% | -4.0% |
| `g4` vs `r1` | +14.3% | -24.0% | +11.0% | +18.9% |
| `g4-32` vs `nv` | +2.2% (undecided) | +197.9% | -4.7% | +6.3% |
| `g4-32` vs `r1` | +24.3% | -1.8% (undecided) | +15.7% | +31.7% |
| `r1` vs `nv` | -17.8% | +203.4% | -17.6% | -19.2% |
| `c3-34` vs `2x` | +8.3% | +10.6% | +8.3% | +9.6% |
| `c3-34` vs `r1` | +55.4% | +24.1% | +48.0% | +64.2% |
| `c3df14-32` vs `2x` | +6.2% | +12.4% | +5.1% | +6.8% |
| `c3df14-32` vs `r1` | +52.2% | +26.0% | +43.7% | +60.2% |
| `c3df14-32` vs `c3-34` | -2.0% (undecided) | +1.6% (undecided) | -2.9% | -2.5% |

**Report 0157's runs of this slice agree:** `g4` against `nv` was -8.2% / +126%, `c3df14-32` against `2x` +7.4% / +12.7%.

## Which configs beat their baselines

- **Beat every single-card setup on prompts, with decode at least on par:** `c3-34` and `c3df14-32`. They are also ahead
  of `2x` on both. Compared with `2x` they use about 4 GB more RAM and about one point more CPU.
  - **`c3df14-32` is my recommendation for 1+2.** At speed that is undecided against `c3-34` it uses 9% less energy per
    token and spreads the load: `07:00.0` averages 120 W and 33% fan, against 181 W and 50%.
  - Part of `c3-34`'s fan figure is order: it started right after `2x`, with that fan still at 68%.
- **On par with the better single card on each measure:** `g4-32`. It is the only 1+1 config without a clear loss, but
  it does not beat `r1` on prompts. It uses as much RAM as `g4` (4.6 GB left), more CPU than either single card, and
  4.92 J per token against 4.16 for `nv` and 4.91 for `r1`.
- **Trades decode for prompts:** `g4`. Against the 4070 it gives up 6.0% decode for 2.3 times the prompt speed. It saves
  nothing else: it has the highest CPU load (57%) and energy per token (5.41 J).
- **Does not meet its baseline:** `g4` against `r1` on prompts (-24%). That compares a card limited to 16 GB with one
  using 32 GB. An R9700 alone limited to 16 GB was not in the plan, so the like-for-like 16 GB comparison is missing.

## Limits

- **One run per config on one slice.** Report 0157 puts two runs of a config within 1.8% in decode, but the difference
  between two configs moves by up to 8 points from slice to slice.
- **`r1`'s draft settings are `2x`'s** (at most 2 MTP drafts per window). `nv` and `g4` draft up to 4. `r1` decodes
  serially like `nv`, so longer drafts could help it; that was not measured. Its decode gap, and the mixed configs' lead
  over it in decode, may therefore be overstated.

## Events

- **None:** no non-finite logits, window failures, link errors, engine restarts, penalty fallbacks or `hogged` lines, and
  no memory watchdog stop.
- **Driver pauses in the timed part** (count, total): `r1` 1, 0.2 s; `g4-32` 12, 4.4 s; `c3-34` 6, 1.1 s; `c3df14-32` 2,
  4.4 s; none in `nv`, `g4` and `2x`. In the warm-ups: at most 5.1 s (`g4-32`).
- **K/V streaming "OVERFLOW" lines:** `g4` only (4,096 resident cells), as before.

## Files

- **Runs:** `out/handoff-0162/replay-<config>/` (`nv1`, `nv2` for the two `nv` runs); configs in `configs/`.
- **Summaries:** `summary-0162.md` (all tables), `figures.json`, `replay-summary.md` (`replay_session.py summary`),
  `sys.md` (`system_probe.py report`, whole starts), `start-snapshots.jsonl`.
- **Driver:** `drive.sh`, log `drive.log`.
- **Scripts (committed):** `.ai/runs/0162-configs.py`, `0162-summary.py`; the runner, snapshot and figures are report
  0157's (`0157-runner.py`, `0157-snap.py`, `0157-summary.py`).
