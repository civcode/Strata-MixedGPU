# Report 0179

**Status: Completed.** Setup without a build, four runs in the order of `plan.txt`, every after-run check normal. GPU time: 28 of 40 minutes. `HSA_ENABLE_SDMA=0` in every run. Nothing merged.

- **The loader works on 1+1:** the reader started with the first picture, read all three right, stopped when idle and started again. A picture took 1.0 to 2.0 s in all.
- **32 GB: the free VRAM brings no measurable speed.** 781 more experts on the R9700, CPU 38 instead of 41%, prompts -1.0% and decode +0.5% (both undecided).
- **16 GB: perhaps a little.** 777 more experts, prompts +5%, decode +2.1% (undecided), CPU load the same.
- **RAM:** the lowest MemAvailable was about 0.5 GB higher without the reader, at both sizes.

## The loader

`pic`: setup's config with the reader on the CPU and `"elastic": true`; drawn pictures of 640 x 480, greedy, thinking off.

| Step | Seconds | Answer | Reader's RAM, MiB | MemAvailable after it, MiB |
|---|---:|---|---:|---:|
| Before | - | - | no reader | 9,491 |
| Text only | 0.39 | (a reply) | no reader | 9,284 |
| **First picture,** with the reader's start | **1.97** | Red | 918 | 7,920 |
| Second picture | **1.01** | Green | 918 | 7,659 |
| 150 s without a picture | - | - | no reader | 8,493 |
| **A picture after the stop,** with a new start | **1.25** | Blue | 918 | 7,389 |

- **Where the time goes:** starting the reader took 1.0 s the first time and 0.4 s the second (its file was cached by then). The engine read the 326 tokens in 0.4 to 0.5 s. About 0.5 s is left for the reader itself
  (calculated).
- **RAM:** the reader peaked at 959 MiB. MemAvailable rose by 0.8 GB when it stopped, but not back to the value at the start: the kept conversations (0.5 GB in the end) and the engines had grown too.
- **The server's lines about images:**
  - "the image encoder starts with the first picture and stops after 120 s without one"
  - "the expert cache did not make room for the image encoder (VRAM needs an engine started with --vram-elastic (one NVIDIA GPU, --serve)); starting it anyway". It came once, at the first start. It is harmless here
    and misleading, because this reader needs no VRAM.
  - "the image encoder started in 1.0 s, 0 MiB of VRAM", "stopped after 120 s without a picture", "started in 0.4 s, 0 MiB of VRAM"
- **Not tested:** small text (the CPU reader reads at up to 300 tokens per picture, the one on the card at up to 1,024), large photos, a picture in the middle of a long session, and the same pictures with the reader on
  the card for comparison.

## The free VRAM

Agent-session slice, one run each. `32-on` is report 0178's `s32`. 16 GB is simulated with a reserve of 16,950 MiB. In all four: 14 layers and all 7,168 experts on the 4070, the whole K/V in VRAM. No pictures
in the slice, so in the `off` runs the reader never started.

| | `32-on` | **`32-off`** | | `16-on` | **`16-off`** | |
|---|---:|---:|---:|---:|---:|---:|
| **Slots on the R9700,** of 17,408 | 13,441 | 14,222 | **+781** | 4,243 | 5,020 | **+777** |
| Expert hits in decode, % | 99.2 | 99.5 | | 86.2 | 89.0 | |
| **CPU, % average / peak** | 41 / 56 | 38 / 56 | -2 points | 43 / 57 | 44 / 57 | +1 point |
| CPU package, W | 83 | 82 | | 99 | 99 | |
| **Prompt, tok/s** (median) | 1,413 (998) | 1,399 (992) | -1.0% | 907 (672) | 954 (703) | **+5.2%** (+4.5%) |
| **Decode, tok/s** | 126.3 | 127.0 | +0.5% | 115.3 | 117.7 | +2.1% |
| Thinking / tool calls | 96.2 / 132.3 | 96.9 / 132.5 | | 88.9 / 121.2 | 91.3 / 122.0 | |
| First token, median, s | 0.55 | 0.55 | | 0.77 | 0.77 | |
| Warm-up, 171K tokens, tok/s | 4,217 | 4,293 | | 3,408 | 3,394 | |
| Prompt ms: under 300 / 300-800 | 335 / 498 | 314 / 471 | | 444 / 716 | 418 / 710 | |
| 800-2,000 / over 2,000 | 841 / 1,397 | 898 / 1,355 | | 1,357 / 2,453 | 1,269 / 2,291 | |
| **MemAvailable, lowest, MiB** | 6,546 | 7,101 | **+555** | 6,609 | 7,072 | **+463** |
| J per token | 3.96 | 3.88 | -2% | 4.55 | 4.39 | -4% |
| Wall time, s | 398 | 404 | | 438 | 462 | |
| Tokens written | 39,874 | 40,818 | | 37,675 | 41,764 | |
| VRAM free on the R9700, MiB | 842 | 844 | | 17,094 | 17,094 | |

- **CPU expert time:** not recorded. Setup's configs do not switch the decode timing on, and I left them as written.
- **Wall times** follow the tokens written.
- **The +5% at 16 GB is one run.** It is above the 3% line, but report 0177 saw 4.6% between two runs of one config. The gain sits in the prompts over 800 tokens; the short ones hardly change.

### Is it worth it?

- **32 GB:** not for speed, but it costs nothing measurable, gives back half a GB of RAM and a little CPU load; the price is 1 to 2 s per picture and the lower picture resolution.
- **16 GB:** yes, slightly: a small gain in prompts is likely, and a real 16 GB card gets the CPU reader from setup anyway, so there the change is about 1 GB of RAM between pictures.

### Setup's other change on that branch, 14 layers and the whole K/V for 16 GB

This is report 0178's open question, and these runs answer most of it. `16-off` is what a 16 GB user would get from the branch, simulated:

| | `16-off` | 0178: `16a` (setup's 16 GB settings today, tested form) | 0174: `nv` (4070 alone) |
|---|---:|---:|---:|
| Layers on the 4070 / K/V window | 14 / all | 15 / 32K | all / 32K |
| Prompt, tok/s | **954** | 838 | 389 |
| Decode, tok/s | 117.7 | 118.1 | 111.3 |
| MemAvailable, lowest, MiB | 7,072 | 4,285 | 8,324 |

Prompts +14%, decode equal, 2.8 GB more RAM free. `16a` had a smaller reserve (300 MiB) and a CPU reader that was always loaded. Even with the reader on the card (`16-on`, 4,243 slots) decode was 115.3.

**My recommendation: merge the branch.** Its 16 GB settings are the larger gain; the on-demand reader works and does no harm. For small text in pictures the user needs `--vision-tokens 1024`, as the branch's docs say.

## Setup

- **CPU tests in the clone** (`chat/setup-1plus1-reader`, `68583268b`): 147 of 147.
- **No build, no download:** both engines "already built" (same source hash), the binaries unchanged, 1 s. The picture file is the same for both readers.
- **Model, pack and drafter files:** none downloaded, changed, added or deleted; only the bookkeeping file `mtp/tensors/verified.json` was rewritten.
- **The `"vision"` section:** `strata-vision` (CPU), `"gpu": false`, `"max_tokens": 300`, `"threads": 16`, `"elastic": true`.
- **Beside it** setup no longer writes `--vram-reserve-mib 700`. `0179-configs.py` writes it out again; it is the engine's default according to that script.
- **Messages:** "images: on (encoder on the CPU)" and a tip about a smaller Q8_0 encoder. The line does not say that the reader starts on demand.
- **The clone** stays on `chat/setup-1plus1-reader`; the run config of report 0178 is in `out/handoff-0179/setup/`.

**What `0179-configs.py` printed:**

```
picture pic: 32 GB, reserve 700, reader on the card False, on demand True, up to 300 tokens
replay 32-off: 32 GB, reserve 700, reader on the card False, on demand True, up to 300 tokens
replay 16-on: 16 GB, reserve 16950, reader on the card True, on demand False, up to 1024 tokens
replay 16-off: 16 GB, reserve 16950, reader on the card False, on demand True, up to 300 tokens

setup now (off) against report 0178 (on), beside the vision section: nothing
```

## Machine and events

Timed part, unless stated.

| | `32-off` | `16-on` | `16-off` |
|---|---:|---:|---:|
| 4070: busy %, W, fan % average / peak | 28, 89, 30 / 42 | 24, 82, 30 / 32 | 24, 83, 30 / 32 |
| R9700 `03:00.0` | 78, 208, 46 / 52 | 80, 198, 45 / 58 | 82, 202, 46 / 61 |
| Hottest junction, whole run, C | 95 | 99 | 100 |
| Driver pauses, whole run: number, s (longest) | 2, 1.7 (1.4) | 3, 5.0 (3.1) | 6, 12.3 (8.0) |
| of these in the timed part, s | 0 | 0.6 | 1.6 |

- **None in four runs:** non-finite logits, window failures, link errors, restarts, stalls, kernel errors, failed requests, prompt mismatches.
- **`pic`** had one driver pause of 0.6 s, in the text request.
- **Swap** stayed at the 985 MiB it had before the runs.

## Files

- **Runs:** `out/handoff-0179/replay-<run>/` (`pic` too; its steps in `results/pic/picture.json`); `drive.sh`, `drive.log`; configs in `configs/`, setup's in `setup/`.
- **Tables:** `summary-0179.md`, `replay-summary.md`, `prompts.txt`, `sys.md`.
- **Script (committed):** `.ai/runs/0179-prompts.py`.
