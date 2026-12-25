# Report 0187

## Verdict

**Both tasks work: pi was still working when each session was stopped** (both reached the time limit; the last request of each was cut off after the 60 s stop grace, about 11 minutes from the first request).

| tok/s | C++ (3 sessions) | documents | python | web |
|---|---:|---:|---:|---:|
| thinking | 103.8 to 111.0 | 118.8 | **102.8** | **106.7** |
| tool calls | 154.5 to 161.7 | 129.0 | **155.8** | **157.8** |
| setup | `12-live`, split 31 | `12-live`, split 31 | `c3df14-32` | `c3df14-32` |

- **The two code tasks are as fast as C++:** web is inside the C++ range in both phases, python inside it in tool calls and 1% below it in thinking. Only the documents task stands apart. One run each: a first look.
- **The comparison differs in more than the split** (the handoff's context names only the split). `c3df14-32` against `12-live`: AMD reserve 500 MiB against 700, another expert profile (report 0127's against 0176's), and in `env`
  `HIP_FORCE_DEV_KERNARG=0`, `STRATA_WINDOW_WAIT_MS=120000` and `STRATA_DECODE_TIMING=1`; the config also carries `draft_vocab: cjk` and report 0127's CPU vision helper. Engines are the same (report 0176's). The effect of these was not measured.
- **What pi left behind does not run yet, in both:** python was stopped in the middle of moving functions between modules; the web app imports a data file that pi never generated.

Status: completed. `python`, then `web`, once each, no build, no repeat, `HSA_ENABLE_SDMA=0`; after-run checks normal. `0187-runner.py check` printed `c3df14-32: ...` (split 32, gpu [0, 1]) before the runs. 167 CPU tests passed.

## Comparison (`0187-compare.py`)

| | C++ 1 | C++ 2 | C++ 3 | documents | python | web |
|---|---:|---:|---:|---:|---:|---:|
| requests | 51 | 52 | 49 | 49 | 101 | 63 |
| written tokens | 82,640 | 86,142 | 84,830 | 76,132 | 82,010 | 81,064 |
| new tokens | 58,553 | 59,175 | 61,560 | 38,582 | 49,197 | 29,485 |
| context, median | 63,307 | 72,641 | 69,306 | 75,465 | 75,321 | 73,949 |
| reading s | 27.4 | 30.5 | 28.5 | 21.3 | 33.8 | 19.12 |
| Prompts, average of all, tok/s | 2,135 | 1,940 | 2,158 | 1,809 | 1,454 | 1,542 |
| drafts accepted % | 82.4 | 81.6 | 82.4 | 76.3 | 81.0 | 83.7 |
| reads of 0 to 300 new tokens: number | 34 | 34 | 34 | 28 | 71 | 53 |
| reads of 0 to 300 new tokens: median s | 0.16 | 0.21 | 0.17 | 0.15 | 0.15 | 0.13 |
| reads of 300 to 1,000 new tokens: number | 4 | 5 | 3 | 7 | 18 | 7 |
| reads of 300 to 1,000 new tokens: median s | 0.31 | 0.35 | 0.43 | 0.37 | 0.37 | 0.40 |
| reads of 1,000 to 4,000 new tokens: number | 9 | 7 | 7 | 12 | 10 | 0 |
| reads of 1,000 to 4,000 new tokens: median s | 0.90 | 0.79 | 0.76 | 0.64 | 0.90 | - |
| reads of 4,000 and more new tokens: number | 4 | 6 | 5 | 2 | 2 | 3 |
| reads of 4,000 and more new tokens: median s | 3.00 | 2.15 | 3.15 | 3.05 | 2.61 | 3.12 |
| thinking tok/s | 103.8 | 111.0 | 106.8 | 118.8 | 102.8 | 106.7 |
| thinking, tokens | 24,973 | 29,842 | 24,789 | 22,030 | 25,783 | 30,595 |
| thinking, % of tokens | 31.0 | 36.2 | 30.4 | 30.4 | 34.5 | 37.9 |
| tool calls tok/s | 156.3 | 161.7 | 154.5 | 129.0 | 155.8 | 157.8 |
| tool calls, tokens | 55,483 | 52,626 | 56,862 | 49,513 | 48,900 | 50,210 |
| tool calls, % of tokens | 68.9 | 63.8 | 69.6 | 68.4 | 65.5 | 62.1 |
| answering tok/s | - | - | - | - | - | - |
| answering, tokens | 39 | 0 | 0 | 880 | 0 | 0 |
| answering, % of tokens | 0.05 | 0.00 | 0.00 | 1.22 | 0.00 | 0.00 |

#### Tool calls

| | C++ 1 | C++ 2 | C++ 3 | documents | python | web |
|---|---:|---:|---:|---:|---:|---:|
| bash | 18 | 24 | 10 | 14 | 50 | 12 |
| codemode | 0 | 0 | 0 | 3 | 1 | 0 |
| edit | 7 | 23 | 22 | 13 | 39 | 20 |
| read | 2 | 4 | 3 | 22 | 6 | 7 |
| write | 41 | 35 | 44 | 17 | 22 | 28 |

Answering: under 1,000 tokens everywhere, not compared.

## How far pi came (on copies, nothing repaired)

Given files unchanged: python 10 of 10, web 6 of 6. No file over 400 lines.

### python: 23 files, 2,681 lines; step 4 of 15 in progress

- Steps 1 to 3 had passed their tests (70 of 70) before step 4 began. Step 5 (statistics) has code and no tests.
- **At the stop 51 of 84 tests pass:**

| tests of step | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|
| pass / all | 14 / 15 | 27 / 27 | 4 / 28 | 6 / 14 |

  The failures seen come from the move in progress (`cleaning.py` calls a function that is now in `detect.py` without importing it).
- **It gives no figures,** so there is nothing to set beside `reference.py`: `summary` fails on the same error and `check` is a placeholder for step 8.

### web: 26 files, 2,640 lines; code for steps 1 to 13, none of it run as an app

- **The app cannot load:** `js/store.js` imports `js/data.js`, and the converter `tools/convert-data.mjs` was never run. It also loads ES modules from `index.html`, which browsers block for a page opened from the disk (step 1 asks for that). Not
  tried in a browser.
- **No tests,** although step 3 asks for them and node is installed.
- **Its booking rules on the given data find 9 of the 10 wrong bookings** (`0187-rules-check.mjs`). Missed: B092, the day of the check after a return. Two good bookings are flagged as well (B050, B101, both for the member's limit).
- Step 14 (phone, keyboard, print) was not checked; step 15 (the two READMEs) is missing.

## Against the prompts

- **python:** nothing forbidden found. No internet, no file written outside the project folder.
- **web:** pi **wrote a script outside its folder** (`/tmp/analyze.mjs`, its analysis of the data; still there, a copy is in `out/handoff-0187/`). It went on from step 3 without tests and from step 1 without the converted data. No internet, no
  library.
- **Waiting on tools:** none of note. Between requests 3.7 s in all in python and 0.6 s in web, at most 0.26 s at once. No server was started.

## VRAM and expert slots

VRAM in the test window, MiB, average / peak (constant through each run):

| | R9700 `03:00` | R9700 `07:00` | 4070 |
|---|---:|---:|---:|
| documents (`12-live`) | 21,929 | 23,640 | 15,625 |
| python, web (`c3df14-32`) | 23,177 | 22,390 | 15,625 |
| expert slots, `12-live` | 8,704 (layers 14-30) | 8,704 (layers 31-47) | 7,168 (layers 0-13) |
| expert slots, `c3df14-32` | 9,216 (layers 14-31) | 8,192 (layers 32-47) | 7,168 (layers 0-13) |

## J/tok

| | documents | python | web |
|---|---:|---:|---:|
| J/tok\* | 4.11 | 4.04 | 4.01 |
| tokens written in the test | 76,114 | 82,565 | 85,704 |

\* The CPU's base draw of 15.8 W (measured idle, no model loaded) is subtracted, because the tokens do not cause it. Cards not in use are not counted.

## Sound, power, fans, temperature

First to last request. Cards: mean W, fan average / peak %, hottest °C (R9700s junction, 4070 core). Sound is dB(A); the meter's distance is not noted and the room may add other noises.

| run | timed s | median dB(A) | L90 | loudest | 03:00 W, fan avg/peak %, hottest C | 07:00 | 4070 |
|---|---:|---:|---:|---:|---:|---:|---:|
| documents | 624 | 47.1 | 43.4 | 66.4 | 182.8, 41.2/43.9, 92 | 132.9, 34.8/43.9, 97 | 156.1, 32.1/33.0, 69 |
| python | 659 | 45.5 | 43.6 | 63.0 | 193.2, 42.3/48.6, 90 | 129.0, 34.8/44.7, 90 | 155.9, 31.9/33.0, 69 |
| web | 659 | 46.3 | 44.2 | 54.8 | 199.0, 44.3/49.8, 96 | 135.5, 33.8/45.9, 103 | 158.2, 31.9/33.0, 66 |

## Events

| run | pauses n / s | non-finite | window failures | link errors | thinking budget reached | min MemAvailable MiB |
|---|---:|---:|---:|---:|---:|---:|
| documents | 1 / 0.35 | 0 | 0 | 0 | 1 | 45,881 |
| python | 3 / 1.28 | 0 | 0 | 0 | 0 | 45,885 |
| web | 3 / 2.00 | 0 | 0 | 0 | 1 | 45,957 |

Swap peak 0. The sound meter's service was started before the runs (`slm read`: 42.8 dB(A)) and stopped after them; 682 and 681 readings. No `pi-agent` copy was left.

## Evidence

`out/handoff-0187/`: the two run folders, `recordings/python/` and `recordings/web/`, `look/` (the copies looked at), `compare.md`, `timed.md`, `system.md`, `rules-check.txt`. Scripts added: `.ai/runs/0187-timed.py`, `.ai/runs/0187-rules-check.mjs`.
