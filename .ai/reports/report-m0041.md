# Report m0041: two agents on one slot

**Neither run meets the stated pass criterion of 300 restores:** quiet had 294 and fast 293. The checks found no non-finite rows, differing bytes, changed conversations in RAM, mixed-agent codes, failed requests or empty answers; 17 of 240 checked first codes were wrong in quiet and 14 of 240 in fast. Of 24 wrong answers asked again alone, two gave the right first code and 22 were still wrong.

## Interruption and continuation

On 2027-01-02 at 19:10:59 CET the previous boot logged NVRM Xid 79 for the 4070, fallen off the bus. The first `quiet` run was active: its first turn ended at 18:50:50 and its last recorded turns at 19:11:00; it had no `done`. The Human User identified the touched OCuLink cable as the cause, shut down, reseated it and restarted. That unfinished folder is kept as `out/handoff-m0041/quiet-try-1`; its numbers are not results.

After the restart the 4070 and both R9700s were visible. This boot had a display initialization message at 19:17:27: `amdgpu 0000:7e:00.0: [drm] Failed to setup vendor infoframe on connector HDMI-A-3: -22`. The Human User said it was not a show-stopper. There were no new NVRM, Xid or amdgpu messages during the completed series. The kernel also logged one unrelated `delayed_fput hogged CPU` line at 20:22:36, reporting 4 times.

Both existing check builds, the earlier no-card checks and the completed six-turn trial were kept, not repeated. The trial has a `done`, exit 0, and positive copy and row totals in all three stages. The earlier no-card checks and build comparisons were not rerun or independently re-verified here.

The first resumed attempt was stopped by a fault in my link sampler: an `nvidia-smi` query timed out during startup at 19:22:43. A later query showed the 4070, and no new matching kernel message was found. The watchdog's SIGINT to the launcher did not end the active server, so I sent SIGINT to the server; it and its engines ended, and the after-run check was normal. This incomplete attempt is kept as `quiet-try-2`, and its numbers are not results. I corrected the sampler and repeated quiet; then fast and again ran once each. No GPU process was SIGKILLed. All GPU runs used `HSA_ENABLE_SDMA=0`.

In the completed quiet run, 2,585 samples with nonzero 4070 utilization all read PCIe generation 4, width 4. The watchdog reported no stop and exit 0 for the completed series. The completed quiet, fast and again folders each have a `done`. The 27.6 minutes recorded for quiet was below 30, so fast used 180 turns per agent, not 120. The 60-minute budget applied to the completed series, which took 57.1 minutes including loading and again; the interrupted attempts used additional GPU time.

## Interpretation and limits

The check logged no findings, so there are no finding lines or preceding conversation contexts to list. No result from either interrupted attempt is used in the tables. The last-three-code check was often wrong even when the first code was correct; its counts are in the turns table below. Wrong-answer counts and the `again` selection refer only to the first code. The 12-per-run limit left 5 quiet and 2 fast first-code failures untested alone. Their identities, as agent and turn, are quiet: north 150, south 164, south 165, north 170, south 170; fast: south 170, north 170. The 24 tested identities and outcomes are in the table below. The observations do not establish why any particular answer was wrong.

`again` disabled the conversation cache and the value check, but its recorded `cached` field is nonzero for some requests: ordinary prompt-prefix reuse still occurred. Thus it is a fresh server and no conversation-cache test, not proof that every request was evaluated with zero prefix reuse. The checker adds work, so the times and token rates are not a speed result. Despite the table's label, the script's `minutes` clock starts before loading, so those times include loading.

Peak sampled R9700 junction temperatures for cards at 03:00.0 / 07:00.0 were 95 / 93 C in quiet, 98 / 101 C in fast, and 96 / 95 C in again. Peak sampled 4070 temperatures were 73, 73 and 74 C respectively. Maximum sampled swap used was 0 MiB in all three. Lowest available RAM for quiet and fast is in the table; parts lost and conversations not kept were both zero in each. The driver-pause counts below are from the probes and do not by themselves identify a cause.

## Tables

The tables below are from `python3 .ai/runs/m0041/two_agents.py tables`; detailed logs, summaries, answers and link samples remain under `out/handoff-m0041/`.

## Passed or not

| | Wanted | quiet | fast |
|---|---|---|---|
| Requests | 362 | 362 | 362 |
| Conversations restored from RAM | 300 or more | 294 | 293 |
| Rows that are not finite | 0 | 0 in 3 processes | 0 in 4 processes |
| Bytes that differ after a copy | 0 | 0 in 3 processes | 0 in 4 processes |
| Conversations changed while they waited in RAM | 0 | 0 in 3 processes | 0 in 4 processes |
| Answers with a code of the other agent | 0 | 0 | 0 |
| Failed requests | 0 | 0 | 0 |
| Empty answers | 0 | 0 | 0 |
| Wrong answers | see below | 17 of 240 | 14 of 240 |
| Kernel, leftovers, temperature | normal | normal | normal |

## What was checked

| | quiet | fast |
|---|---|---|
| Copies compared | 408,161 in 3 processes | 402,755 in 4 processes |
| Rows looked at | 22,854,390 in 3 processes | 22,383,481 in 4 processes |
| Conversations stored | 361 | 361 |
| The other agent already waited, or came meanwhile | 361 of 362 | 361 of 362 |
| Longest prompt | 156,435 | 156,435 |
| Restarts from the first text | 1 | 1 |
| Parts lost, conversations not kept | 0, 0 | 0, 0 |
| Lowest free RAM, GiB | 36.5 | 35.9 |
| Minutes, without loading | 27.6 | 26.3 |

## Turns

| Run | Kind | Turns | First code right | Last three right | Nothing reused | Written, median | Seconds with waiting, median |
|---|---|---:|---:|---:|---:|---:|---:|
| quiet | on | 120 | 111 of 120 | 34 of 120 | 0 | 16 | 2.85 |
| quiet | agent | 120 | - | - | 65 | 400 | 17.87 |
| quiet | back | 120 | 112 of 120 | 28 of 120 | 1 | 16 | 5.08 |
| fast | on | 120 | 114 of 120 | 22 of 120 | 0 | 16 | 3.0 |
| fast | agent | 120 | - | - | 66 | 400 | 14.12 |
| fast | back | 120 | 112 of 120 | 17 of 120 | 1 | 16 | 5.04 |

quiet, driver pauses: seconds sampled: 1660; seconds with a pause: 45; paused ms in all: 5891

fast, driver pauses: seconds sampled: 1579; seconds with a pause: 145; paused ms in all: 26494

## The wrong answers again, alone (24)

| Run | Agent, turn, kind | Prompt | Alone | The same words |
|---|---|---:|---|---|
| quiet | north, 0, on | 54,433 | wrong again | yes |
| quiet | south, 9, on | 32,623 | wrong again | yes |
| quiet | south, 21, on | 37,872 | wrong again | yes |
| quiet | south, 29, back | 38,860 | wrong again | yes |
| quiet | north, 81, on | 92,376 | wrong again | yes |
| quiet | south, 86, back | 72,098 | wrong again | yes |
| quiet | north, 113, back | 111,385 | wrong again | yes |
| quiet | south, 116, back | 89,271 | wrong again | yes |
| quiet | north, 123, on | 123,893 | wrong again | yes |
| quiet | north, 129, on | 125,615 | wrong again | yes |
| quiet | south, 131, back | 100,296 | wrong again | yes |
| quiet | south, 147, on | 105,375 | **right** | no |
| fast | north, 0, on | 54,433 | wrong again | yes |
| fast | south, 9, on | 32,623 | wrong again | yes |
| fast | south, 29, back | 38,860 | wrong again | no |
| fast | south, 86, back | 72,098 | wrong again | yes |
| fast | north, 113, back | 111,385 | wrong again | yes |
| fast | south, 116, back | 89,271 | wrong again | yes |
| fast | north, 123, on | 123,893 | **right** | no |
| fast | south, 131, back | 100,296 | wrong again | yes |
| fast | south, 147, on | 105,375 | wrong again | yes |
| fast | north, 150, on | 131,927 | wrong again | yes |
| fast | south, 164, back | 30,149 | wrong again | yes |
| fast | south, 165, on | 31,332 | wrong again | yes |
