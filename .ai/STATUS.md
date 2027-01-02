# Status: Mistral split

**Report m0041 (two agents at once, 180 turns each): no damage found.** Quiet and `--fast` together: 587 restores, about 811,000 copies compared, no byte different, no row that is not finite, no conversation changed in RAM, none mixed up, no failed request.
- **The criterion of 300 restores per run was missed, 294 and 293, because of the test itself:** the thinking level stands at the start of Mistral's prompt, and the test switched it every turn. 66 and 67 turns therefore found nothing to reuse and read their whole prompt.
- **Wrong first codes, 17 and 14 of 240:** all 14 of `fast` are also among the 17 of `quiet`, and 22 of 24 were wrong again alone. That points to the model. The other two (south 147, north 123) were wrong in both runs and alone once right, once wrong.
- **Quiet and `--fast` answer equally well** (`.ai/runs/m0041/compare.py`, 218 questions with the same text): first code right 201 and 204 times, all three last codes named 187 and 189 times. The table's 62 against 39 counted the order, which the question did not ask for: mostly the model named them backwards.
- 41 of the 218 answers differ. The likely reason, not proven for the single case: quiet has 14 layers on the 4070 and `--fast` 13, so one layer is computed by CUDA in one and by HIP in the other, and they round differently. "Identical answers" holds for the same layers only.
- The runner's change on the test machine (fast with 120 turns if quiet takes more than 30 minutes, as the handoff says) had no effect: quiet took 27.6 minutes. It can be dropped.

**2027-01-02:** the start script `nano` is called `mistral5-nano`; `./nano` is a link to it, so open handoffs work unchanged. `README.md` is the one on `main`, changed only where it would be wrong here; Strata's is `README.upstream.md`. `docs/MIXED_SPLIT.md` has the steps by hand, untried on a fresh system (the config step ran with the stand-in engine only).

Turn holder: **Chat AI.** No handoff is open. Handoff m0040 (Unsloth's UD-Q8_K_XL over three cards) is cancelled on his word, 2027-01-02; no card has run that model. **Report m0039, balance with UD-Q4_K_XL** (short: about 35 s of decode measured per run, fans not settled, one run each): `./nano --model ud-q4_k_xl` takes 9,15,16 with `--fast` and 10,16,14 in quiet when they fit. With 9,15,16 the two R9700s work 10.3 and 9.3 ms per thinking window (9,18,13: 11.7 and 8.1), draw 148 and 131 W (170 and 116), prefill is 14% faster. The agent's rule chose 9,16,15 by the window time; the Chat AI did not follow, because the work per card contradicts it and the span was too short for 3%. In quiet the cut hardly matters for decode (21.8 ms of work in all); 10,16,14 reads 9% faster. The second R9700 reached 104 C with 9,15,16. **Report m0038: Unsloth's UD-Q4_K_XL runs over three cards and is right** (drafting on and off, `--fast` and quiet identical; 20 of 20 facts), but slower than IQ3_XXS: quiet 86 / 144 tok/s for thinking / tool calls against 113 / 184, `--fast` 90 / 155 against 123 / 195, prefill a third slower, 17 to 18% more energy per token. `./nano --model ud-q4_k_xl` stays as an option, IQ3_XXS the default. The plan for `--fast` counted the drafter on the last card, so the first R9700 got too many layers (18 against 13; 160 W against 107): corrected, handoff m0039 measures. UD-Q8_K_XL not run, the Human User wants to try it later. `daily` is the build of `./nano`, the Human User's decision after report m0037. **Report m0037: the quiet setting is level with one R9700.** With cards that stay awake a quiet window at equal rows and 180,000 tokens is 0.75 to 0.83 ms shorter (4 to 5%), in every run, with identical answers; the cards rest again after an answer (15 to 16 W). Thinking / tool calls in tok/s: quiet 113 / 184 (3 runs; before 107 / 167 without the run that hit the thinking limit), one R9700 114 / 181 (2 runs), `--fast` 120 / 203 (2 runs). J/tok 2.50, 2.52 and 2.88. Fans of the R9700s in quiet 28% against 56% for one card alone. The drafter on the 4070 brings nothing in the quiet setting (114 / 178), it stays on the last card. Without cooling breaks the second R9700 reached 105 C with `--fast`. **Report m0036: keeping the R9700s awake works.** After 2 ms of rest an R9700 starts its next kernel 0.3 ms late, after 5 ms 0.45; an empty kernel every ms avoids it. With `--fast` a window at equal rows and 180,000 tokens is 0.46 to 1.32 ms shorter (4 to 8%), in every run, with identical answers. Thinking 114.9 to 120.2 tok/s (3 runs each), tool calls 212.6 and 210.7 (within the spread), 8 W more, the same energy per token within 2%. On by default with overlap on AMD. **Report m0035: the new key search is right and faster** (builds `keys3`): identical answers in every pair, 20 of 20 facts. At equal rows and 180,000 tokens a `--fast` window is 0.47 to 0.60 ms shorter with 2 rows and 0.93 to 1.57 ms with 4; every new run had shorter windows than every old one. Thinking 111 to 117 tok/s, 9% less energy per token. Tool calls 199 to 193 tok/s, because those answers had fewer tokens per window (2.42 against 2.64), not because of the search. One R9700 alone with it: 114 / 194 tok/s (2 runs), so `--fast` is level with one card (+3 / -1%) and the quiet setting 7 to 10% behind (1 run). The 166 tok/s of one R9700 in m0033 came from one long copied text and are no yardstick. **`./nano triple-256k --fast` is since 2026-12-31 the setting the Human User found best: layers 13,14,13, drafter on the 4070, one guess per window** (setup E of m0032; 110 / 182 tok/s, prefill 9,750, but prefill 4 dB(A) louder and the second R9700 up to 108 C). Without `--fast`: 14,14,12. **The night run (m0031, m0032):** (1) `triple-256k` stays at 14,14,12 with the drafter on the second R9700. 13,14,13 evens out the fans in prefill (81 instead of 98% for the loudest) and prefills 7% faster, but the room is 4 dB(A) louder: the fan percentage was the wrong measure for noise, the sound level decides from now on. Decode is close to the idle room with every layout (36 to 37 against 35 dB(A)). (2) **One guess per window, started early from 15%,** is the best overlap: means of 4 runs 113 / 186 tok/s (thinking / tool calls), against 102 / 158 without overlap (6 runs) and 109 / 166 on one R9700 alone (1 run). About 385 instead of 280 W, 3.17 instead of 2.61 J/tok, 39 instead of 36 dB(A). `./nano --fast` uses it with builds that know it (`win`). (3) Without overlap three cards are about 5% slower in decode than one R9700, at the same total power, with prefill 56% faster and fans near 30 instead of 61%. (4) The answers that changed below 128K in m0030 came from the 4070's second form of experts, as supposed: identical without it. **Report m0030: long prompts are read faster, 256K tokens in 30.5 s instead of 48.5, 128K in 14.0 instead of 17.0;** up to 64K nothing changes. 20 of 20 facts found in 196,000 tokens, all repeats identical. `./nano` sets it by itself for builds of Strata 0.2.47 (`v47`), together with `NCX_R4_EXPERTS=0`, so that a few MiB on the 4070 no longer decide how it rounds. **`v47` is the default build of `./nano` since 2026-12-30, 23:50 (the Human User); `--build draft` is the way back.** The second form of experts on the 4070 (`NCX_R4_EXPERTS`) stays off by default, on his word. **Report m0029, the profile:** the cards work 22 / 35 / 42% of the time during decode and wait for each other the rest (58% of a window); half the drafts are wrong while thinking; prefill over 64K does its key search twice on the R9700s (200,000 tokens in 32.8 s, 23.4 with `NCX_DSA_FILTER=0 NCX_IDX_TILE=64`, answers not yet checked). `--fast` brings tool calls 10% and thinking nothing. The Human User is trying `v47`. **His benchmark of 2026-12-30:** chat 165 to 171 tok/s, agent 143 to 151, prefill 9,730 tok/s at 64K and 5,420 at 256K. It asks at temperature 0, without thinking and with short conversations, so it leaves out what makes Nano slow in his sessions (thinking, about 1.75 tokens per window). **Reports m0025 to m0028, Strata 0.2.47 (`v47`): all correctness checks passed** after one correction: 0.2.47 made answers depend on drafting through a new kernel for the attention's key search; `draft` never had it. **Against `draft`:** decode the same (C++ replay 102.6 / 158.1 tok/s for thinking / tool calls, `draft` 103.4 / 160.5), prefill of 102,850 tokens 14% faster (one start each), about 3% less energy per MTP window, reprinting a file 13% faster through wide windows (m0027). J/tok in the replay: 2.99 over everything. The Coding Agent advises to keep `draft`; Chat AI advises a trial with `./nano NAME --build v47`. **0.2.47's second copy of the experts on the AMD cards (15.2 GiB):** per MTP window about 3.4% (+-1.0) less time and 4.6% (+-1.6) less energy, calculated from m0028's table at equal tokens per window and length; upstream's own kernel test gives 0.26 ms of about 16 for 4 rows. **Off by default since 2026-12-31 (the Human User): no card keeps a second copy of experts;** `./nano NAME --zero-skip on` brings it back. The layout `triple-256k-blender` is gone (Human User): `--layers 12,16,12 --zero-skip off` is the same. Answers are comparable only with the same `NCX_W2_COLSKIP` and the same number of layers with the copy. **Report m0024, the C++ session replayed (default / `--fast`): thinking 103 / 106 tok/s, tool calls 161 / 179.** Qwen on the same slice **with the same method** (report 0189 of the Qwen project, five untraced starts): 94 to 98 / 152 to 156, so Nano is about 8% faster while thinking and 3% in tool calls. (The 110 / 155 that stood here came from greedy replays with a shortened thinking, which the Qwen project gave up on 2026-12-25: thinking 9 to 15% too fast.) Nano is slower there than in our short tests (170): thinking gets about 1.75 tokens per window (calculated), tool calls 2.7. Long conversations add 15% to a window (15.2 ms at 1,000 tokens, 17.5 at 208,000), temperature 1.0 costs about 6%. Drafting was on throughout. **M9, Strata 0.2.47, is merged on `mistral/m9-strata-0.2.47`** and checked without a card (both compilers; option off equals upstream; stand-in suite). **The way to more speed is in `.ai/design/mistral-optimization.md`** (the Human User, 2026-12-30: the same route as for Qwen). **M7 and M8 are done and merged into all Mistral branches (reports m0016 to m0023); the `draft` builds are the daily ones, both options off by default.** `./nano NAME --fast` switches both on (MTP windows overlapped, drafter on the 4070). It keeps 14+14+12 layers (for some hours on 2026-12-30 it had 13+15+12, on a wrong assumption of Chat AI: a stage allocates its whole attention cache at the start, so nothing grows later; report m0024). Against the default in ten coding requests (m0022, m0023): 71 W more over the three cards, 53 of them on the 4070; fans of the first and second R9700 7% and 2% faster (1,556 and 1,419 RPM), the 4070's fan 27% instead of 8% on average. Speed in m0022: code 14%, German 8% faster. Ctrl+C ends everything in 0.7 s, also three in a row. **Option names of `nano` since 2026-12-30:** `--overlap-prefill` (was `--read-ahead`, then `--overlap-read`), `--overlap-mtp` (`--write-ahead`), `--vision-unload-after` (`--vision-idle`), `--conversation-cache-gib` (`--chats`), layout `dual-128k` (`two-128k`); the former names still work, and older reports use them. **M8 (reports m0020 to m0022): the drafter runs on every card with identical answers.** On the 4070, against the last card: coding 5% slower and German 1% faster with write-ahead off, 2% and 1% faster with it on; 8 W less on the second R9700, the fans the same. It stays on the last card by default. **Answers are only comparable with the same layers on the same cards, the same `NCX_R4_EXPERTS` (shown in m0022) and, since 0.2.47, the same `NCX_W2_COLSKIP` (m0027).** **M7 (reports m0016, m0018, m0019):** 6 to 8% faster writing with identical answers; in ten coding requests 6.7% faster, some 20 W more on each R9700, 14% more energy per token, fans 6 to 7% faster, the second one below the first. It stays off by default. **Drafting settings:** none is better than the default (depth 3, stop at 0.35). The SIGKILL of m0016 is plausibly a second interrupt of the test script; `nano` keeps such a one back now. M5 and M6 are done and merged (reports m0012, m0015). **the Human User** works with `triple` (his choice so far, 2026-12-28; also at 256K context) and finishes his own tasks on Nano
(gate 1).
**Settings renamed, decided by the Human User on 2026-12-31:** every environment variable of the split has the word of its `./nano` option, says what the value means, and ends with the unit. `mixed_split/tools/ncx_settings.py` has the list with the former names. Older builds read the former ones, `./nano` translates. An empty value counts as not set, `NCX_` settings of the shell are shown at the start, one guess from a chance of 15% is the engine's own default with overlap, `NCX_IDX_MMA_AMD` is gone. Handoffs and reports up to m0036 use the former names.
**Daily use:** `./nano NAME` starts a layout (`./nano` lists them) with configs and logs in `out/nano/`. It reads `out/handoff-m0001/nano-hip.json`
and the builds `build-ncx-hip-daily` and `build-ncx-cuda-daily`, both `0.1.99-bb198fed3f36` (Strata 0.2.47), with and without `--fast`. Way back: `--build win` (`0.1.99-c619d9fa071d`), for both. **These two are kept, all older builds go**; each can be built again from its commit. **Do not delete or rebuild `daily` and `win`.**

**Pictures, decided by the Human User on 2026-12-29:** encoded on the processor by default; `./nano NAME --vision 4070|r9700-1|r9700-2` uses a card. Everywhere loaded only when needed.
**Report m0009: passed.** The helper reads every picture right on the 4070 and the first R9700, frees the card after 60 s and gives way when it is full. Full page, first token: processor 38.8 s,
4070 4.0 s (58 dB(A) with twenty in a row), first R9700 6.5 s (98 C, 53 dB(A)). On the 4070 its stage goes without the R4 cache.
**Report m0010: tasks 1 to 5 done.** Loaded only when needed, the engine takes 3.9 GiB of RAM after the start instead of 5.7, with identical answers and speed. 
**Report m0011: passed.** Ctrl+C during a page on the processor ends everything in 0.93 s, a client that goes away stops the page, the cards and `--vision-unload-after -1` work.

**Report m0015 (2026-12-29): M6 passed.** Going back to a conversation takes 0.8 to 1.5 s to the first token instead of 3.7 (22,000 tokens) to 34.6 (200,000), with identical answers. RAM at rest is the same (9.3 GiB); 8 GiB
are the limit for all processes, on by default in `./nano` (`--conversation-cache-gib 0`: off). About 1.3 GiB for 100,000 tokens. **Not proven in long use:** some 50 conversations stored and 30 restored, no kernel message.

**Fault found on 2026-12-30:** 2 of 48 agent sessions of the overnight benchmark ended with "the two sessions are out of step". The host used a kept conversation after it was dropped (since M6). No wrong
answers: the workers refuse. Fixed in the `chats2` builds and checked in handoff m0017.

**Report m0012 (2026-12-29): M5 passed.** All cards read a long prompt at once; every answer is identical to reading card after card. `triple-256k`: 102,850 tokens in 15.8 s instead of 35.8,
21,249 in 3.4 instead of 7.4, 4,533 in 1.1 instead of 1.8; no change below 2,048. `dual-128k`: 1.55 times. Five long reads in a row: 51 instead of 42 dB(A), hotspot 93 instead of 86 C, 15% less energy.
On by default in `./nano`; `--overlap-prefill off` is the quieter way. 
**Rule of the Human User (2026-12-29) for the placement:** the second R9700 may work more, as long as its fan does not run much faster than the first one's.
**Report m0014 (2026-12-29): `triple-256k` is now 14+14+12.** It keeps that rule in every run: the second fan is 19 to 25% slower than the first while reading, 3 to 9% during work. 14+13+13 breaks it (up to 21% faster).
Identical answers, reading 4% faster than 14+15+11, writing the same, no clear difference in sound. Measurements before m0014 used 14+15+11: `--layers 14,15,11`.
**Report m0013 (2026-12-29):** 14+12+14 gives identical answers, reads 4% faster and writes at the same speed, with no difference in sound, but the second R9700 (weaker cooler) reaches
96 to 101 C instead of 86 to 88 C. The trial layout is gone from `nano`.
The coding request writes at about 170 tok/s with every build since `vision` (m0014). The 176 of the reports up to m0010 came from the machine's state, not from a build; cause unknown.

**The goal since 2026-12-28 (the Human User):** a quiet setup with an even load and little RAM, at about the speed of one R9700. Speed alone does
not justify the split (report m0003). **Order:** M7 beside the daily use. **Handoff m0004 is skipped on his word;** its session check is part of m0005.

**Report m0007 (2026-12-29): the encoder works on both R9700s and the 4070, all pictures read right.** On the second R9700, where `nano` had it, the
hotspot reached **108 C** and the sound 64 dB(A); on the first R9700 92 C and 41 dB(A), in a shorter run. A full page: 6 s instead of 38 s. Open: why
the same page took 5 or 16 s on the second card.

**Cooling of the two R9700s, measured by the Human User on 2026-12-29** (`mixed_split/tools/card_cooling.py`, one card after the other, 5 minutes each at 300 W, last minute):

| | `03:00.0` (first) | `07:00.0` (second) |
| --- | --- | --- |
| Hotspot / edge / memory, C | 96 / 65 / 80 | 104 to 105 / 57 / 73 |
| Hotspot minus edge | 31 | 47 to 48 |
| Fan, RPM | 3,400 | 4,390 |
| Power / clock | 300 W / 2,943 MHz | 300 W / 2,942 MHz |

This was with the case closed. With the case open: first 94 to 95 / 66 / 81 C at 3,210 RPM, second 103 to 104 / 56 / 72 C at 4,290 RPM, gap 29 and 47 C. The case costs 1 to 2 C and 100 to 190 RPM.

**Neither card is slowed down by heat:** same power, same clock. The second needs 1,000 RPM more and still has a hotspot 8 to 9 C higher at an edge 8 C cooler, which points to the
contact between chip and cooler, not to airflow; the Qwen project suspected the same. The driver's flag "temperature (hotspot)" was set on both cards all the time, on the first
at 88 C, too: the kernel sets it from 1% regulation on (`ThrottlingPercentage != 0`), so it proves no slowdown. The tool's first verdict took it for one; corrected.

**Report m0006 (2026-12-29): passed. Nano reads pictures in the split.** Two R9700s give the answers of one for 17 of 17 requests, all three cards read five test
pictures without a mistake, text is unchanged. The encoder runs on the processor: about 3 s for a small picture, **37 s for one of 1540 pixels.** After a picture
upstream switches drafting off for the rest of the conversation: 124 instead of 175 tok/s.

**Report m0005 (2026-12-28): passed; M3 and M4 are done.** CUDA and HIP run Nano together: the 4070 with one R9700 (`pair`) and with both
(`triple`). `ident2` 0 rows differ, two sessions identical, 125,000-token prompts complete, a lost middle stage ends cleanly. Sustained load,
one run each, without the first minute, IQ3_XXS at 128K:

| Layout | Layers | R9700 junction | R9700 fans, RPM | 4070 fan | Total W | Session tok/s | VRAM left (4070, A, B), GiB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `one` | 40 | 92 C | 3,016 | off | 334 | 161 | all, 0, all |
| `two` | 21+19 | 72 / 66 C | 1,897 / 1,973 | off | 335 | 155 | all, 12.3, 13.0 |
| `pair` | 13+27 | 88 C | 2,652 | 30% | 405 | 165 | 2.8, 4.3, all |
| `triple` | 15+15+10 | 70 / 57 C | 1,434 / 1,364 | 30% | 366 | 151 | 2.2, 15.9, 21.5 |

- The splits use about 10 GiB of RAM in all, `one` 38. No sound level was measured, and each load was short.
- **Time per layer and window:** 4070 0.26 ms, R9700 about 0.40, head and drafter about 2 ms on the host. The 4070 holds at most 15 layers at 128K.
- **The planner balances computing time** since 2026-12-28 (`ncx_mixed_setup.py`; before, free memory: 3+18+19). `--keep-gib` leaves room for other
  programs, `--measured LOG` takes the times from a run with `NCX_STAGE_TIMES=1`. Checked with report m0005's figures and with simulated cards,
  not yet on the test machine.

**Report m0001 (2026-12-28): passed.** IQ3_XXS and IQ3_S are intact. HIP and CUDA build without changes, with and without the split. On
one R9700, IQ3_XXS answers through the Strata server with drafting (127 to 137 tok/s, single runs), golden files repeat, and two sessions
with checkpoints are identical. The 4070 answers.

**Report m0002 (2026-12-28): passed, M1 is done.** The split on two R9700s gives the bytes of one process at cuts 19, 20 and 22, with IQ2_XS
and without drafting. Two processes need about 3.3 GiB of RAM. **Ceiling test:** with all experts on the card (IQ2_XS) one R9700 writes only 7 to 17%
faster than IQ3_XXS does with 83% of them there, and reads a long document more slowly. The roadmap calls this case "little gain from
full VRAM: reconsider at gate 1". That comparison also had different prompt chunk
sizes in it (report m0003).

**Report m0003 (2026-12-28): passed, M2 is done.** Drafting, the server and a lost worker work on two R9700s, and at equal settings every
answer is that of one card. **Two cards against one, same answers:** IQ3_XXS writes 5% and IQ3_S 4% faster, about the spread between runs;
both read a 21,240-token document 21 to 24% faster. The hand-off costs 0.05 ms per window: each card simply waits while the other
works (8.5 and 10.3 ms). The split frees about 30 GiB of RAM. IQ2_XS, which fits one card, writes about 10% slower in the split.

- **Comparing one card with a split needs equal settings on the one card:** `--tmax 2048 --kv bf16`, and `NCX_PP_CHUNK=0` when not all
  experts are on it. Otherwise long prompts are read in other chunks and the answers differ. This applies to m0004 and m0005, too.
- **More speed needs both cards working at once:** reading (M5) at most about 1.7 times as fast on two cards and 2.4 times on three, by the measured stage times; writing (M7) is uncertain.

**Gate 1** stays the Human User's: his own agent tasks on Nano and on Qwen, each on one R9700. Under way.

**The branches below are history:** on 2026-12-31 the Human User kept three for Mistral: `mistral/m9-strata-0.2.47` (work), `feat/mistral-split` (the last tested state) and `mistral/m9-pinned-0.2.47` (upstream for comparison). The others were removed from GitHub, list in `.ai/removed-branches.md`.

| Branch, each built on the one before | Content | Handoff |
| --- | --- | --- |
| `mistral/m0-pinned-checkpoints` | upstream 0.2.44 with pinned copies of saved state on AMD | m0001: model check, builds, first tests |
| `mistral/m1-exact-cut` | layer ranges, row hand-off, worker and host | m0002 |
| `mistral/m2-serving` | draft windows, server, failures, time records | m0003 |
| `mistral/m3-sessions` | checkpoints on every stage | m0004 skipped, checked in m0005 |
| `mistral/m4-mixed-cards` | planner, setup and comparison tools | m0005 |
| `mistral/vision` | pictures: encoded on the host, embedded by the first stage | m0006, m0009 to m0011 passed; merged on 2026-12-29 |
| `mistral/m5-overlap` | prompts read ahead on every stage | m0012 to m0014 passed; merged on 2026-12-29 |
| `mistral/m6-chat-cache` | conversations kept in RAM on every stage | m0015 passed; merged. |
| `mistral/m7-write-ahead` | windows started ahead | m0016, m0018, m0019: works, off by default |
| `mistral/m8-drafter-place` | the drafter on any card (`--drafter`) | works on every card, same answers (m0022, m0023); merged |
| `mistral/fix-chat-resume` | the host no longer uses a dropped conversation; `nano` passes on one stop signal only | m0017 passed; merged |

- **From m0006 on, work and handoffs are on `mistral/vision`;** from m0002 to m0005 they were on `mistral/m4-mixed-cards`, which contains the other branches and is already built. The milestones are still checked one after another. If a result is wrong, the branch of that milestone can be built alone to narrow it down.
- `mistral/m0-pinned-checkpoints` is in `feat/mistral-split`. `mistral/m4-mixed-cards` followed as a whole after report m0005, because that is the build that was tested.
- **Checked without a GPU:** the full CUDA build of M1 links; every branch compiles for sm_89 and type-checks for gfx1201 (HIP 5.7 headers); with a stand-in for the GPU runtime, two to four real processes give the results of one on a toy model (`mixed_split/tests/fake_gpu`).
- **Not tested yet:** sessions of hours, other cards than these three, contexts above 128K in a split.
- M7 is written and passes the stand-in checks, no card has run it.
- **RAM in a split:** a stage must hold all its experts on its card, and then `ncx` makes no copy of them in RAM. The 25 to 30 GiB pinned in m0001 belong to a card that holds only a part. Measured in m0002.
- **Last known-good on the hardware:** the split on two R9700s, 4070 + R9700 and all three, `c156e49c4` (report m0005); one process with server and drafting, `0b5104e45` (report m0001).
