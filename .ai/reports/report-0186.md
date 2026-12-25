# Report 0186

## Verdict

**Does the task work: yes for a 10-minute run, not for 20 minutes as it is.** pi read all 18 documents, wrote all 11 items in the order asked for, and worked without a break for the 10 minutes. It then **ended by itself after 10.4 minutes** (from
the first request) with a final summary, although the prompt says to continue until stopped. The run record says "time limit reached" because pi was still running at minute 10; it finished inside the 60 s stop grace.

**Speed, against the three C++ sessions: both phases are outside their range.**

| phase, tok/s | C++ sessions | documents | against the range |
|---|---:|---:|---|
| thinking | 103.8 to 111.0 | 118.8 | **7% above** the fastest |
| tool calls | 154.5 to 161.7 | 129.0 | **17% below** the slowest |

Answering: 880 tokens (120.9 tok/s), under 1,000, not compared. One run: a first look, not a benchmark figure. Drafts accepted were 76.3% against 81.6 to 82.4% (the likely reason for the slower tool calls, not tested).

Status: completed. One run, no build, no repeat, `HSA_ENABLE_SDMA=0`, after-run check normal. 165 CPU tests passed.

## Comparison (`0186-compare.py`)

#### Documents beside the C++ task, 10 minutes each

| | C++ 1 | C++ 2 | C++ 3 | documents |
|---|---:|---:|---:|---:|
| requests | 51 | 52 | 49 | 49 |
| written tokens | 82,640 | 86,142 | 84,830 | 76,132 |
| new tokens | 58,553 | 59,175 | 61,560 | 38,582 |
| context, median | 63,307 | 72,641 | 69,306 | 75,465 |
| reading s | 27.4 | 30.5 | 28.5 | 21.3 |
| Prompts, average of all, tok/s | 2,135 | 1,940 | 2,158 | 1,809 |
| drafts accepted % | 82.4 | 81.6 | 82.4 | 76.3 |
| reads of 0 to 300 new tokens: number | 34 | 34 | 34 | 28 |
| reads of 0 to 300 new tokens: median s | 0.16 | 0.21 | 0.17 | 0.15 |
| reads of 300 to 1,000 new tokens: number | 4 | 5 | 3 | 7 |
| reads of 300 to 1,000 new tokens: median s | 0.31 | 0.35 | 0.43 | 0.37 |
| reads of 1,000 to 4,000 new tokens: number | 9 | 7 | 7 | 12 |
| reads of 1,000 to 4,000 new tokens: median s | 0.90 | 0.79 | 0.76 | 0.64 |
| reads of 4,000 and more new tokens: number | 4 | 6 | 5 | 2 |
| reads of 4,000 and more new tokens: median s | 3.00 | 2.15 | 3.15 | 3.05 |
| thinking tok/s | 103.8 | 111.0 | 106.8 | 118.8 |
| thinking, tokens | 24,973 | 29,842 | 24,789 | 22,030 |
| thinking, % of tokens | 31.0 | 36.2 | 30.4 | 30.4 |
| tool calls tok/s | 156.3 | 161.7 | 154.5 | 129.0 |
| tool calls, tokens | 55,483 | 52,626 | 56,862 | 49,513 |
| tool calls, % of tokens | 68.9 | 63.8 | 69.6 | 68.4 |
| answering tok/s | - | - | - | - |
| answering, tokens | 39 | 0 | 0 | 880 |
| answering, % of tokens | 0.05 | 0.00 | 0.00 | 1.22 |

#### Tool calls

| | C++ 1 | C++ 2 | C++ 3 | documents |
|---|---:|---:|---:|---:|
| bash | 18 | 24 | 10 | 14 |
| codemode | 0 | 0 | 0 | 3 |
| edit | 7 | 23 | 22 | 13 |
| read | 2 | 4 | 3 | 22 |
| write | 41 | 35 | 44 | 17 |

#### How far pi came

documents unchanged: 18 of 18

| File | Words |
|---|---:|
| results/budget.md | 1,262 |
| results/risks.md | 1,979 |
| results/report.md | 2,382 |
| results/council.md | 1,043 |
| results/letters/letter-2-nordvale-build.md | 264 |
| results/letters/letter-3-hallworth-construction.md | 647 |
| results/letters/letter-4-state-heritage-fund.md | 511 |
| results/letters/letter-6-miller-lane-4-owner.md | 385 |
| results/press.md | 1,262 |
| results/summaries.md | 4,535 |
| results/letters/letter-5-accessibility-group.md | 435 |
| results/agenda.md | 1,245 |
| results/people.md | 2,133 |
| results/letters/letter-1-merrin-and-sons.md | 280 |
| results/letters/README.md | 2,551 |
| results/timeline.md | 1,950 |
| results/contradictions.md | 5,519 |

The C++ sessions ran about 11 minutes each (their test windows are 656 to 659 s, this one 624 s): they were still working when the stop grace ended.

## When each item was written

All 18 documents read with the read tool in the first 0.4 minutes. Minute in which each item was first written:

| summaries | timeline | contradictions | people | budget | risks | report | council | letters | agenda | press |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.6 | 3.1 | 4.3 | 4.8 | 5.2 | 5.7 | 6.2 | 6.4 | 6.9 | 7.5 | 7.8 |

The last 2.6 minutes were the checking pass the prompt asks for, then the summary. **So the task does not fill 20 minutes:** everything was written by minute 8, and pi considered the work done at minute 10.4. A 20-minute test needs more work in the prompt.

## Contradictions pi found

- **26 of the 28** planted contradictions are named in `results/contradictions.md`. **Missed: no. 14** (door width) and **no. 27** (order of the stair steel). The trap (no. 29) was not reported as an error.
- The file has 26 items; one item often covers several of the key's numbers, and some are pi's own.
- **Wrong (my reading against the documents, once):** no item is a false alarm on a fact as a whole. One item is not a contradiction (temporary library and lease dates: the item itself says the dates agree). Two claims inside items are wrong: the
  68,000 volumes are also attributed to the hazardous-materials survey, which does not give them, and the fire authority's tolerance is said to cover only the closed building, which the resolution does not say.
- Three further items are not in the key and rest on the documents (move against contract start, late beam design, attic not surveyed before the roof work); the last two are gaps or missed dates more than contradictions.

## Against the prompt

- **Scripts:** forbidden, and pi used them: two `codemode` scripts that split one letters file into six (the first call failed; a third `codemode` call only looked up the API), and two Python programs in the shell that checked word counts and numbers across the files. One further
  Python call was a calculation, which is allowed. No script file was saved.
- **Stopping:** "Do not stop to summarize" was not followed (above).
- No internet, `documents/` unchanged (18 of 18), no file outside the project folder found in the tool calls. One file beyond the list: `letters/README.md`, the combined letters.
- **Waiting on tools:** none of note; 0.7 s in all between requests, at most 0.06 s at once.

## J/tok

| | C++ 1 | C++ 2 | C++ 3 | documents |
|---|---:|---:|---:|---:|
| J/tok\* | 3.90 | 4.00 | 3.98 | 4.11 |
| tokens written in the test | 84,829 | 87,168 | 85,739 | 76,114 |

\* The CPU's base draw of 15.8 W (measured idle, no model loaded) is subtracted, because the tokens do not cause it. Cards not in use are not counted.

## Sound, power, fans, temperature

First to last request. Cards: mean W, fan average / peak %, hottest °C (R9700s junction, 4070 core). The meter's distance is not noted. Sound may hold other noises in the room.

| run | timed s | median dB(A) | L90 | loudest | 03:00 W, fan avg/peak %, hottest C | 07:00 | 4070 |
|---|---:|---:|---:|---:|---:|---:|---:|
| C++ 1 | 657 | 44.2 | 40.1 | 54.0 | 178.8, 41.1/45.9, 89 | 139.0, 37.6/45.9, 95 | 155.6, 30.9/32.0, 66 |
| C++ 2 | 659 | 46.2 | 42.6 | 71.2 | 186.9, 42.0/47.8, 96 | 152.4, 38.5/56.9, 100 | 158.4, 31.7/34.0, 71 |
| C++ 3 | 659 | 44.7 | 42.5 | 66.0 | 184.7, 41.9/45.9, 97 | 144.5, 36.6/45.9, 102 | 157.3, 32.1/33.0, 70 |
| documents | 624 | 47.1 | 43.4 | 66.4 | 182.8, 41.2/43.9, 92 | 132.9, 34.8/43.9, 97 | 156.1, 32.1/33.0, 69 |

## Events

| | C++ 1 | C++ 2 | C++ 3 | documents |
|---|---:|---:|---:|---:|
| driver pauses, number / s | 0 / 0 | 0 / 0 | 6 / 2.79 | 1 / 0.36 |
| lowest MemAvailable, MiB | 46,264 | 46,183 | 46,126 | 45,881 |

Documents run: no non-finite event, window failure or link error; thinking budget reached once; swap peak 0; after-run check normal.

The sound meter's service was started before the run (`slm read`: 34.1 dB(A)) and stopped after it. 648 readings, A-weighted. No `pi-agent` copy was left behind.

## Evidence

`out/handoff-0186/`: the run folder (pi's files under `pi-documents/results/documents/work/results/`), `recordings/documents/`, `compare.md`, `timed.md`, `system.md`. Script added: `.ai/runs/0186-timed.py`.
