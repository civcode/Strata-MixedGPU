# Status

Turn holder: **the Human User. Handoff 0188 is on hold (his word, 2026-12-26);** it is ready on `release/mixed-split-preview` otherwise. Reports 0189 to 0191 are merged there. **The prompt plan (`STRATA_MIXED_PF_PLAN=700`) is the default setup writes for 1+2 and 1+1 with a 32 GB card** (agreed by him, 2026-12-26), not for 16 GB, where it is slower; handoff 0188 measures with it, and after its round 1 he decides whether it stays. His daily work moves to them with `.ai/runs/daily-new-engines.py` (his word, 2026-12-27): it writes `strata-iq3_xxs-c3df14-32-new.json` with a log of its own. **Never delete `out/handoff-0190/cuda` and `out/handoff-0191/hip` (the engines it uses), nor `out/handoff-0176/clone` (his configuration before).**
- **The fork's environment variables are renamed on branch `chat/setting-names` (2027-01-01, the Human User's word): 13 names, no old ones kept,** and the engine warns about unknown `STRATA_MIXED_` variables. Old and new names: [`SETTING_NAMES.md`](SETTING_NAMES.md); entries below this one keep the old names. Checked without a GPU, not built.
  Proposed: merge it after the fresh installation test, which builds both engines from this branch.
- **To do next, agreed with the Human User on 2027-01-02: a layer split sweep on 1+2 against the first R9700's load.** Model Q2_0 (his word), 256K context, splits 14/18/16 (today), 15/17/16, 15/16/17, 15/15/18 (4070 / first / second R9700). Measured: power, temperature, fan and clock per card, time per step per stage, thinking / tool calls / prompts separately. After it quiet mode with the best split; power limits only on his word. He sees the plan before anything runs.
  Known: first R9700 197 W and 81% busy, second 133 W and 52% (report 0203, Q2_0; IQ3_XXS the same); with 14/16/18 the first is still the busier one (75 against 60%, report 0160), so the number of layers is not the whole reason. The second runs at about 2,300 MHz while busy, the first at 3,100.
- **Report 0204 (completed 2027-01-02): the cause of the non-finite output is found and fixed; merged into `main` and the release branch.** The direct copy of a parked conversation from ordinary memory to an R9700 damaged the K/V: 30 damaged card parts in two runs with 695 restores on two cards (2 in `old-1`, 28 in `old-2`), on both R9700s. Each of the 5 events followed a restore with values that are not finite, and the K/V in VRAM held them at the same tokens. The 21 differences at a park all repeat the damage of the restore before, so the copy to RAM and the copy in RAM were right.
  **22 of these 30 had only finite wrong values, which no guard sees.** The path does not depend on the quant, so every 1+2 and 1+1 engine before this one is exposed when conversations are swapped.
  **The new copy through page-locked buffers, four runs: no event in 1,432 restores, no difference in 2,876 checks per card (two runs with the check), no failed request.** Its cost: 160 and 162 ms per 100,000 tokens without the check, against 159 with the direct copy (report 0203).
  **The page faults of `old-2` came in the middle of a restore with the direct copy:** the first card's part was done and right, then the HIP runtime reported a memory fault, before the second card's part. The two failed requests (400, 503) are that engine failure; the engine started again by itself. So the direct copy can also end the engine; not seen with the new one. SDMA was off, so upstream's reason for the same fix (#10402, a fault with SDMA) is not the only way to it.
  The wrong answers are not from the copy: 21 of 478 with the old one, 44 of 960 with the new one.
  The Human User's own configurations move to the new engine with `.ai/runs/daily-swap-fix.py` (writes `NAME-fixed.json`). **It needs `out/handoff-0204/hip` and `out/handoff-0198/clone`: never delete them.** The entry under "Known issues" in `docs/MIXED_SPLIT.md` is rewritten (his word, 2027-01-02).
- **Report 0203 (completed 2027-01-02; the Human User's word): the non-finite output is reproduced. Q2_0 on 1+2, two agents at once on one slot: 3 events in 362 requests with 349 restores; none in the chat (5 requests) and the replay with one agent (54), which swap no conversations.** Each request recovered by reading its prompt again. Speed, one replay: thinking 112.7, tool calls 166.7, prompts 2,279 tok/s (+9 / +3, undecided / +4% against IQ3_XXS).
  **What the engine's check shows (Chat AI's reading):** the 4070's rows were finite each time; the bad values begin on an R9700 (local stage 1, 0, 1) in the first layer after an attention layer (44, 24, 40; the attention layers are every fourth), and everything before it is finite. In that first bad layer one or two of the last three rows are still finite, if its state ends with three rows of 10,240 values: so single rows went bad, not all at once. That fits damaged cells in the K/V cache, which only the rows that select them read. In event 2 the restored checkpoint itself (without K/V) was finite.
  **Main suspect, not proven:** the copy of a parked conversation's K/V from ordinary memory to an R9700 (`conversation_kv_restore` -> `copy_nonblocking`, HIP). `.ai/HARDENING.md` named it as not covered by our patch of 19 November, which stages only the other direction. Upstream stages both directions through a pinned buffer since 0.2.37 (`642d27b6a`, #10402; its stated reason is a fault with SDMA, which is off here). The path does not depend on the quant, so IQ3_XXS would be exposed too. Other suspect: the attention kernel on the R9700 (`STRATA_HIP_WMMA`).
  The 11 wrong answers of 240: regenerated offline, every code named stands in the agent's own text, mostly at a wrong entry; none came from the other agent. Whether the model or unnoticed damage is the reason is open.
  Proposed, not decided: stage the copy to the card too, let the check also look at the K/V cells in VRAM, then the two-agent test with the old and the new engine.
- **Report 0202 (completed 2027-01-02; the Human User's word): UD-IQ4_XS on 1+2 keeps every expert and the whole 256K KV cache in VRAM the whole time.** Placement `f9-s28-2k`: 9 / 19 / 20 layers, `--prefill 2048`. Checked at the start, after the chat and a picture, after a prompt of 226,800 tokens (36.8 s, right answer) and after the replay: never an expert missing before a step, the CPU never looked for one, no expert lent for a prompt. VRAM free after loading 823 / 3,778 / 1,928 MiB, RAM 45.7 GiB free at the lowest, ready in 48 s.
  One replay: thinking 95.7, tool calls 146.4, prompts 2,485 tok/s: -7 / -10 / +14% against IQ3_XXS (0198), +20 / +18 / +77% against UD-Q4_K_XL with seven layers (0200). Why prompts are faster than with IQ3_XXS is not known: the chunk of 2,048 or the driver's pauses; not tested.
  With a chunk of 8,192 one R9700 lends expert slots; with 4,096 the 4070 has 213 MiB free (LOW). `--prefill auto:N` with N below 8,192 selects 8,192 in this engine; an explicit N is needed. Two faults of the script (log folder, `auto:N`) were fixed by the agent; the failed tries are kept.
  Unsloth's version of 2026-11-04: 56.24 GiB of experts, layers of different size. `0202-runner.py daily` writes the Human User's own configuration. **Open: the quality of this file is not measured.**
  For reading quality figures: the 88.9% in `docs/QUANTS.md` are the September version's; the November version stores 345 tensors in other types and is not measured.
  **simd-bench (read 2027-01-02, his repository): UD-Q4_K_XL's lower result there is no evidence of a fault.** One task, 8 attempts each: correct 7 of 8 (IQ3_XXS) and 5 of 8, points of the correct ones 84.0 and 78.0, both within chance (57% and 11%); 15 minutes per attempt favour the faster model (22% fewer tokens written). Chinese in UD-Q4_K_XL's thinking: six correct, fitting sentences in one session, none in about 1 million characters of the benchmark; IQ3_XXS did it too in earlier sessions.
- **Report 0201 (completed 2027-01-02): no fault found in how the split computes UD-Q4_K_XL.** Against the ordinary path on the two R9700s, token by token: 94.9% the same top token (94.4% after 240,000 tokens read, 18,000 written and 10,014 swaps), mean KL 0.033 (0.030); IQ3_XXS as the control 95.0%, 0.026. All twelve points normal. Perplexity on the split 4.06 for UD-Q4_K_XL and 4.17 for IQ3_XXS, lower for UD-Q4_K_XL in all five texts. One small difference: of 3,000 tokens the fresh UD-Q4_K_XL split wrote, 0.43% were clearly not the most likely one when read again (limit 1%; 0.0% after the work, 0.0% with IQ3_XXS); experts moving between CPU and GPU would explain it, not examined. Not covered: the server (chat template, tools) and the Human User's tasks. His benchmark difference is unexplained; chance is likely with few runs, and a time limit would favor the faster model.
  In his work he uses `strata-ud-q4_k_xl-7-layers.json` (seven layers).
- **Report 0200 (stopped after 2 of 7 runs, 2027-01-01): UD-Q4_K_XL with a seventh layer on the 4070.** It fits (303 MiB free after loading, no `LOW`), one run: thinking 80.0, tool calls 123.9, prompts 1,406 tok/s against 79.7 / 120.2 / 1,372 with six: at most 3%, undecided. **`STRATA_RESIDENT_PIN=0` (the RAM copy in ordinary memory) failed: non-finite output from request 44 on, in every later request too; do not use it on the split.** Cause unknown. **Chat AI's guess about the driver pauses is refuted:** the same page-locked copy gave 41.2 s in one run and 0.0 s in the other, and the ordinary copy 21.6 s. They vary from run to run.
  The Human User's own configuration for this model: `.ai/runs/daily-ud-q4.py` (six layers, page-locked copy; three clean replays of this kind of copy). **It needs `out/handoff-0198/clone` and `out/handoff-0199/pack`: never delete them.** Chat AI proposes to leave the five remaining runs.
- **Report 0199 (completed 2027-01-01): UD-Q4_K_XL runs on 1+2** with 256K and the picture reader on a card. One replay each against report 0198's IQ3_XXS: overlapped thinking 79.7 tok/s (-23%), tool calls 120.2 (-26%), prompts 1,372 (-37%); serial slower in all three (69.9 / 104.9 / 1,104). 84% of the experts in VRAM, the other 16% (11.3 GiB) all in RAM, 99.1% hits in decode: the missing experts are not the main cost. RAM free at the lowest 22 GiB.
  Open, not decided: (1) 41 s of driver pauses in the overlapped replay (IQ3_XXS: 2 to 15 s); cause and place in the run unknown. (2) The 4070 was 27% busy with about 1.9 GiB free after loading: a seventh layer (1.46 GiB) should fit and would relieve the R9700 that limits the overlap. (3) The report's "9.4 GiB in the file tier" are the 4070's own layers: `count_gpu_held` and the prompt plan in `generate.cpp` count all 48 layers on the host, so on 1+2 the host never sees "every expert is in the GPU caches" and vanilla's file-tier defaults stay on, with IQ3_XXS too. Probably harmless (the plan keeps its chunk; the look-ahead should not start, because the front layers' routers are missing); to be checked in a log, then fixed or left.
- **Report 0198 (completed 2027-01-01, second try): the fresh installation works on 1+2 and 1+1, every point of the fixed rule holds.** Setup with both builds 4 min 33 s; every stop clean, also in the middle of an answer (engines after 1.4 to 2.7 s, then the server). Replays: 1+2 thinking 103.4, tool calls 162.3, prompts 2,183 tok/s; 1+1 at 32 GB 96.9 / 134.9 / 1,939. Merged into `main` and the release branch with one more fix (setup called a fresh engine outdated at every start). Three wording changes in README and guide followed (his word, 2027-01-01). **Preview 2 is not tagged: "don't tag yet" (the Human User, 2027-01-01);** the tag waits for his word. The download of the model was not tested.
- **Handoff 0198 (2027-01-01, the Human User's word): the fresh installation test** from the public address, on branch `chat/setting-names`, 1+2 and 1+1, setup's questions answered as a person would, and one replay each. If it passes: merge this branch into `main` and the release branch, then preview 2 on his word. Found while preparing it: setup run again for other cards left the earlier cards' settings in the configuration (without effect there); fixed on this branch.
  **First try (2027-01-01): the installation of 1+2 works** (4 min 32 s with both builds, chat, long prompt, picture and configuration as expected), **the stop did not:** with `./setup.sh` the server was killed 0.25 s after Ctrl+C by setup's `subprocess.call`, and the engines ended without it. Not seen before because every test and the Human User's daily start run the server directly. Fixed (`run_server` in `setup.py`), confirmed by the second try. Vanilla Strata 0.2.15 has the same lines: a candidate for upstream, its current version not checked.
- **Report 0196 (2027-01-01): the second R9700 kept awake helps 1+2 a little.** Same request on one server, off and on in turn: windows 2.4 / 2.2 / 2.0% shorter (thinking, code, 186,000 tokens of context), 30 of 30 rounds, identical answers; 14 W more, energy per token the same within 1%. All four points of the rule hold, so it is recommended as the default for 1+2;
  **the Human User's word (2027-01-01): setup writes `STRATA_MIXED_KEEP_AWAKE_MS=1` for two or more AMD cards with overlapped windows;** `"0"` turns it off, existing configs are not changed. The replays' +4.7% in tool calls is not a reliable size: report 0197's runs with the same configuration (option off) reached 152.3 / 160.0 / 159.4 tok/s, against 152.7 / 151.8 / 151.6 off and 158.4 / 160.2 / 159.1 on in 0196; over all six runs without it: tool calls +3.0%, thinking +2.0%, ranges overlap. Two R9700s without the 4070: 0.5 to 1.5%, not enough for the fixed limit; not offered to upstream.
- **Stopping (report 0196):** Ctrl+C twice and a closed terminal in the middle of an answer, 1+2 and 1+1: the engine ended by itself after 1.3 to 1.9 s, the server never wanted to kill it. Not tested: a stop during a long driver pause (the server still kills after about 25 s).
- **Report 0197 (2027-01-01): `--spec 8` is not recommended, 5 stays.** Printing a file again is 14 to 19% faster with it (Python, C++; JSON and new code unchanged), but the replays show nothing: tool calls -1.1%, thinking +0.1%, J/tok +2.7% (that difference also occurs between runs of the same configuration).
- **What this project is (the Human User, 2027-01-02): more a tech demo than a product for the masses.** Few PCs have cards of both makes, and it runs one model, on Linux, from a source build. So: keep it public and honest, fix real bugs, use it for the Human User's own work, and carry what it teaches to other models and to upstream. Promotion and comfort for strangers come last; a comparison with llama.cpp would be interesting but would not change this.
- **Merging into upstream Strata is no longer a dedicated goal (the Human User, 2026-12-31).** The Qwen3.8-Flash-Next split will most likely not be merged; for later engines it is a possibility, not a promise. The README no longer mentions it, nor how close the engine stays to vanilla: a design decision, not a benefit for the reader (the Human User). The rules in `PROJECT.md` stay: they keep backports, the comparison with vanilla and the shared `mixed_split/` library easy.
- **`main` is updated without a tag (2026-12-30, the Human User's word):** `main` equals `release/mixed-split-preview`, so that visitors see the current README. Not preview 2 yet: that needs a passed test of a fresh installation from the new address on 1+1 and 1+2 (the last ones: reports 0175 and 0176, 2026-12-24). The last released version is the tag `mixed-split-0.2.15-preview-1`. The long benchmarks (handoff 0188) follow later.
- **Two models, one README (2026-12-30, the Human User's decision, merged):** README section "Models" (Qwen3.8-Flash-Next: preview; Mistral 5 Nano: in development, with a link to its branch), the model as the first column of the hardware table. `mixed_info.py --hardware` prints the model in its report; it no longer prints a row for the README, which we write from the report. Mistral gets a row of its own once others can install it.
- **New project name (2026-12-30, the Human User's decision): Strata-CrossBackendSplit, until then Strata-MixedGPU.** Changed: the documents, the setup menu and messages ("Cross-backend split"), the reports of `mixed_info.py` and the benchmark, the web addresses, the picture files (`docs/media/cross-backend-*`). Unchanged on purpose: "mixed split" as the technical term, `mixed_split/`, `STRATA_MIXED_*`, `--backend mixed_split`, the tags, the JSON keys `mixedgpu` and `mixedgpu_section` (older reports are read by them), and older records in `.ai/`. The Human User renamed the repository on GitHub on 2026-12-30, before the benchmarks, so that handoff 0188's fresh installation uses the final address; the old address is redirected.
- **README pictures and ARCHITECTURE.md redrawn (2026-12-30, reviewed and accepted by the Human User, merged):** simple pictures for light and dark pages; the exact data paths as a mermaid diagram.
- **No benchmark results in the user-facing documents for now (2026-12-28, the Human User's word):** README, MIXED_SPLIT.md and TEST_SETUP.md name no measured speeds, percentages or power until the official results exist (handoff 0188, on hold); recommendations keep their reason in words and the link to the report. New figures go under "Performance" in the README and in MIXED_SPLIT.md. The earlier figures are in the reports and in git before this change. `main` still shows them until the merge.
- **Hardware table (2026-12-28, the Human User's concept and word):** README "Hardware compatibility" (NVIDIA, AMD, OS, CUDA, ROCm, status; "Wanted" rows as examples); `mixed_info.py --hardware` prints a PC's report with a ready row (checked with its output from the test machine, which corrected the NVIDIA card's PCIe line); the text of the pinned issue and the statuses are in `.ai/release/hardware-issue.md`. **To do with preview 2:** the Human User opens and pins the issue once `main` has the script.
- **Mistral 5 Nano is planned in a second worktree and chat (2026-12-28, the Human User's word):** this branch is not rebased or merged onto 0.2.44; changes to `mixed_split/` get their own commits; a change of the FrontLink protocol (8) or the shared memory layout is announced to him first; GPU benchmarks only after asking him, because both projects use the same cards.
- **Report 0195 (completed, 2026-12-28; the C++ agent session `session-0156b` from its start with 8 CPU cores, one replay each):** 4070 alone thinking 85.6 / tool calls 116.2 tok/s, prompts, average of all, 785 (reading 73.0 s); one R9700 87.8 / 121.5, 1,734 (33.1 s); 1+1 at 16 GB (simulated) 90.7 / 124.6, 1,496 (38.3 s). **1+1 at 16 GB with 8 cores is as fast as its four runs with 16** (reports 0192, 0193; thinking +0.6%, tool calls +0.1%, both inside their range; reading 0.5 s longer), with 24 W less for the CPU (78 against 102 W) and 3.74 against 4.00 J/tok. The 4070 alone shows no loss either: with 16 cores report 0180's corrected replay had 85.6 / 115.5 on a later part of the same session, and report 0174 27.4 ms per window against 26.9 ms per step here. (Report 0157's 91.9 / 124.3 came from the uncorrected replay, with more drafts accepted.) No run of the 4070 with 16 cores on exactly this slice and method exists. Not tested: a CPU with slower cores or slower RAM; 8 cores of the 9950X are not a weak CPU.
- **Report 0194 (cancelled by the Human User after three of eight runs, 2026-12-28; quick benchmark up to 256K, one test per length):** 16 against 8 CPU cores on the 4070 alone: the same prompt speed at every length (at most 0.1% apart; 2,226 tok/s at 64K, 2,047 at 256K), because the graphics card computes the experts while a prompt is read. One R9700 with 8 cores: 3,116 at 16K, 3,218 at 64K, 2,928 at 256K, 40 to 45% faster than the 4070 from 16K on; 15,594 of 24,576 experts in VRAM (first figure for this setup). The longest prompt had 254,441 tokens. Not measured: both 1+1 setups and the R9700 with 16 cores. Whether the cores matter for writing is open (report 0137: 4 workers instead of 15). Idea of the Human User for the presentation: two groups, a medium PC (8 cores) and a high-end PC (16 cores), or every setup with both; not decided.
- **Report 0193 (completed, 2026-12-27; eight replays of `session-0156b` from its start): the main threads of the two engine processes on two physical cores (CPU 0 and 15) against the two threads of core 0 (CPU 0 and 16):** every speed undecided. 1+2 (`c3df14-32`): thinking -1.2%, tool calls -1.4%, prompts -0.9%; CPU 51.5 against 44.5 W, the cards alike, J/tok 4.21 against 4.10. `11-16`: thinking +0.4%, tool calls -1.0%, prompts -0.6%; the time per writing step 2.2% shorter in both runs, but no speed followed it. Cores 0 and 15 have separate L3 caches. Placement as planned in every run. Nothing changed: Chat AI recommends keeping today's placement; the Human User decides. The engine priority (`nice +5`, vanilla's rule for PCs with built-in Radeon graphics; both engine processes have it) stays as it is, the Human User's word.
- **Report 0192 (completed, 2026-12-27; four replays of `session-0156b` from its start on `11-16`, 1+1 with the R9700 limited to 16 GB, simulated):** a context of 128K against 256K: 776 more experts on the R9700 (5,796 against 5,020), tool calls 128.9 against 123.5 tok/s (+4.4%), prompts, average of all, 1,568 against 1,514 tok/s (+3.6%; reading 36.6 against 37.9 s), thinking undecided (+1.4%, the two 128K runs 4.5% apart). W and J/tok alike. In both 128K runs 17 answer limits were shortened to the room left; with prompts below about 108K that leaves more than 20,000 tokens, far above pi's thinking budget of 8,192, so it should not have changed the work (whether an answer reached its limit: to be checked in the runs' files). Nothing changed in setup: Chat AI recommends 256K as the default and 128K as a documented option for 16 GB cards; the Human User decides.
- **His own sessions (2026-12-26):** the pauses after every turn came from pi's extension `pi-context-prune`: its note on the number of unpruned tool calls sits in the last tool result of one request only, so the state saved at the prompt's end never matched the next one. With `remindUnprunedCount` off, 33 of 33 follow-up requests go on where the last one ended (before: 20 of 25 read again, a median of 6,340 tokens). For the documentation: a tip for users of this extension. With it off few of his reads are long enough for the prompt plan.
- **For the documentation after the benchmarks:** the non-finite event as rare and unexplained, the tip above.
- **Report 0191** (completed). No non-finite event in 1,200 timed reads of the pattern on 1+2 (400 as today, 800 cut), nor in the 1,200 short requests before them; the check found nothing bad in a healthy state. So report 0190's one event stays unexplained: the cut read alone does not bring it back (0 of 800; fewer than about 1 in 270). The test wrote one token per request and parked nothing, so long answers before the read were not in it. Reading the last tokens batched as well costs what the cut gains (0.721 s against 0.656 s cut and 0.724 s as today, 1,593 new tokens).
- **What the switch is worth in the Human User's own work** (his engine logs, 2026-12-26; reading and writing time only): 5.3% of it in reads of 1,000 to 8,000 new tokens with `c3df14-32` (2.5 hours), 9.0% with the older daily configuration (28.4 hours). With report 0190's savings by size about 1.6% and 2.6%, not the 0.4% of the C++ replay. More time than that goes into reads of more than 8,000 tokens. In the `c3df14-32` log 522 of 596 requests go back in the same conversation: they read a median of 7,432 tokens again for 1,517 new ones, 19% of the working time (about 15% could be saved, Chat AI's estimate). The state saved at the end of each prompt is almost never usable, so something before it changes with nearly every request. The benchmark sessions do not show it. Next: a short recording of his normal pi session and `.ai/runs/what-changed.py` (his word, 2026-12-26).

- **Report 0190** (completed, with a correctness warning; merged 2026-12-26). `STRATA_MIXED_PF_PLAN=700`: 1+2 reads 2,000 to 8,000 new tokens 23 to 41% faster, 1+1 at 32 GB 4,000 to 13,000 9 to 20%, 1+1 at 16 GB slower (off there). In the replay, over the 51 requests read alike, reading on 1+2 fell from 27.5 to 24.7 s; the reads of 1,000 tokens and more drew 385 W off and 463 W on at the same 145 J per 1,000 new tokens (1+1 at 32 GB: 344 / 413 W, 148 / 160 J). **One non-finite event in the 1+2 replay with the switch on:** a checkpoint restore at 32,420, then 1,548 tokens in chunks of 1,024 and 524, non-finite in the first prompt window at 33,968. The retry read the same tokens from 0, the last 1,548 again in 1,024-token chunks, without an error: so not the tokens or the chunk sizes alone. Cause open. All 36 events after a checkpoint restore in report 0132's list, most of them HIP-only and vanilla, were detected at the same place (5 tokens before the prompt's end), so it may be older than the switch: `.ai/reports/report-0190-nonfinite.md`, for a review by Claude Fable 5.2 (the Human User). 

**Handoff 0188:** a fresh installation, the quick benchmark up to 256K, the recordings of the new documents and web tasks, and three rounds of four agent tasks on five setups. Then the documentation once, the preview candidate, `main` and the tag on his word.

- **Code review by Claude Fable 5.2 (2026-12-26, at `92cd7e5`), built and measured in reports 0189 and 0190, merged:** one fault that can end the engine (the front stage
  drops a checkpoint part the host still holds under `--prompt-cache-spread` or with a pinned prefix), two smaller ones (`--pipeline-windows 1` beside the front drafter does
  not start; a `Drop` made the link forget a chunk read ahead), and three costs not in the record (the session book hashed the whole conversation once per part at every
  checkpoint; the drafter's prompt rows are copied for chunks its window never reads; a prompt of one chunk never overlaps the cards, and `--prefill-pipe` does nothing beside
  one AMD card). Found while writing it, from the code only: on 1+1 the host can borrow a prefix from a
  parked conversation (`selected_prefix`) without the front stage restoring its K/V cells for it, so its layers would read another conversation's cells (handoff 0189, item 6).
  All of it but the chunk planner is written there now, the engine's part by Chat AI (Opus 5.6) on 2026-12-26 (`.ai/DIVERGENCE.md`, last entry); type-checked, no engine built. Handoff 0189 builds and measures it.
  The chunk planner is handoff 0190, a draft until report 0189.
- **Report 0189 (2026-12-26), 28 starts, all after-run checks normal.** Old engines: report 0176's.
  - **Cheaper checkpoints (item 2) are the only speed gain:** 10.2 instead of 19.2 ms per call. Prompts, average of all, old / new / old: 1+2 1,050 / 1,089 / 1,046 tok/s (25.5 / 24.6 / 25.6 s), 1+1 at 32 GB 754 / 776 / 750 (35.5 / 34.5 / 35.7 s): about one second in a slice of 73 requests. Thinking and tool calls: undecided, as expected.
  - **Checkpoints (item 1):** 446 lists on 1+2, the front stage held exactly the listed parts every time, none missing.
  - **Borrowed prefix (item 6): the old engines borrowed 27,014 tokens and still answered correctly,** the same 154 tokens as a fresh server; log probabilities off by at most 0.020 (new engines 0.005). No wrong answer was shown. The code reading stands (the front stage gets the checkpoint, not the K/V cells of its attention layers, 3 of the model's 12), but its effect
    was small here. The test was a mild one: both conversations were lists of the same form, 76% of the words equal at the same place. The new engines restore the whole conversation.
  - **Prompt rows (item 5): no gain, removed again** (the Human User, 2026-12-26; no part of handoff 0190 needs it). 64K 7,069 against 7,084 tok/s, 128K 7,551 against 7,542. The estimate of 2 to 5% was wrong. Drafts accepted in the quick benchmark were a little lower without the rows (1+2 73.0-76.8 against 75.0-78.8%, 1+1 63.7 against 68.2%, one start), in the replays not; within the scatter.
  - **`--pipeline-windows 1` on 1+1 (item 3)** starts and answers.
  - **The shared arena asked for again:** never needed in these runs, so not shown to work. Every start succeeded, also `d11-skip` right after 1+2 with the file cache kept.
- **The refused connections in the Human User's extreme documents run (2026-12-26)** were his own stop of Strata, not a crash.
- **Milestone:** preview 1 published (tag `mixed-split-0.2.15-preview-1`); work continues on `release/mixed-split-preview`,
  merged to `main` on the Human User's request. Workflow 1.6 adopted 2026-12-17 (`.ai/PROJECT.md`: storage, the
  after-run check).
- **Last known-good:** tag `mixed-split-0.2.15-preview-1`; the release engines on the test machine (2026-12-17
  benchmarks, commit `d9a00194`).
- **2026-12-17 benchmarks (Human User, `tools/strata_bench.py --long`, thinking off, medians):** 2x R9700 32K prompt
  5,497 tok/s, agent decode 78; NVIDIA + 2x R9700 4,333 / 107; NVIDIA + 1 R9700 with `--pipeline-windows 0`
  2,825 / 103 (with 2: 1,753); one R9700 3,490 / 96. The second R9700's slot runs at PCIe gen4 x8 (trained down from
  gen5; no AER errors); the Human User investigates.
- **Reports 0102-0103:** 1+2 reads prompts fastest with `auto` (8K chunks); larger chunks are slower. 1+1 had a
  bug in the release: a prompt longer than one chunk failed at its first checkpoint (the front stage read ahead).
  Fixed (`pf_snapshot_due` for one AMD card, built and checked in 0103). With lent 8K chunks (`auto:8192`, setup's
  1+1 default since 0103) 1+1 reads 32K prompts at 3,527 tok/s (bare `auto` 2,763; same-session HIP-only 3,085),
  decode unchanged.
- **Report 0104:** the build and the checkpoint fix do not change decode (ranges overlap at each context); the
  context does: NVIDIA + 2x R9700 chat decode 97.8 at 64K, 82.9 at 262K, on the installed engines too. Not a
  regression of this branch. Report 0105: the cause is the front stage's expert cache (7,513 of its 7,680 experts at
  262K with a 450 MiB reserve); a 300 MiB reserve fills it and brings chat decode back (98). Setup now writes 300 on
  an NVIDIA card without a display. (0105's handoff assumed `--kv-resident 32768` in the source config; it had none.)
- **Report 0106 (same session, same HIP engine, 262K, front reserve 300):** NVIDIA + 2x R9700 against the two
  R9700s at vanilla's own default (`v-auto`: pipelined, drafter on the first card): chat decode 99.5 vs 92.3 (+8%),
  agent decode 103.4 vs 95.5 (ranges overlap with `v-serial`'s 103.8: no measurable gain), prompt 4K/16K/32K
  2,535/3,867/4,282 vs 2,734/3,937/4,474 (-7/-2/-4%). The earlier "+37% agent decode, -20% prompt" came from a weaker
  baseline (78 tok/s; config not recorded; the Human User's HIP-only config puts the drafter on the last card).
  `--front-layers 12`: prompt +2-4%, decode -2-5%; a CUDA front stage with MMQ (with or without MMQ_DIRECT): no gain.
  The trace marks chunk starts only, so per-stage durations stay unmeasured.
- **Report 0107 (2x R9700, HIP-only, 262K, setup's `--kv-resident 32768`, MTP, three fresh starts):**
  - **The drafter explains the 5,497:** the server's Auto picks DFlash2 on a layer split (vanilla's rule,
    `strata_control/drafting.py`), as in the Human User's run (its engine info: `drafting: dflash2`, spec 8). The
    first, unintended DFlash2 sweep read 32K at 5,507 (MMQ off) / 5,518 (MMQ on); with MTP the same engines read
    4,583. DFlash2: about +20% prompt, but the Human User's agent decode was 78 against about 96 with MTP. Reports
    0102-0106 ran MTP on both sides; the earlier "+37% agent decode, -20% prompt" compared MixedGPU's MTP with
    vanilla's DFlash2.
  - **MMQ on HIP (0.2.15):** building with MMQ changes nothing (`h-mmq` 4,583 vs `h-nommq` 4,583 at 32K, ranges
    overlap); the prompt's experts run on Strata's fused int8 kernels either way. Turning those off is slower
    (`STRATA_PF_FUSED=0`: 4,135 with MMQ built, 3,533 without; the kernels that ran then are unconfirmed). Within
    0.2.15, Strata's own kernels are the faster path; the later releases' slowdown is not explained by this.
  - **K/V residency:** with all of the K/V in VRAM each R9700 still holds all 12,288 expert slots; prompt about 2%
    slower at 32K (4,489 vs 4,583), agent decode not measurably different. So 0102-0106's source config (no
    `--kv-resident`) cost little; Chat AI's earlier claim that it explained the gap was wrong.
  - `--adapt-*` (calibrated on the NVIDIA card alone): no measurable effect on 2x R9700.
  - Stopped (safety) during optional profiling: the after-run process check matched the checking shell's own command
    line; an independent check found nothing left. No kernel trace. The check should exclude its own process tree.
- **Report 0108:** blocked before any run: setup's MTP check writes a `verified.json` stamp into `Strata-data`, which
  the handoff forbade; the agent then declined the Human User's direct instruction because the project file ranked
  higher. Fixed in `.ai/PROJECT.md`: the Human User's word overrides it; setup's bookkeeping files are allowed in the
  large-input location; setup in an agent clone uses `STRATA_SETTINGS_FILE`.
- **Report 0109:** configs and builds made (`out/handoff-0109/`), then stopped: the SDMA key missing from a config's
  `env` (the variable was exported), and the after-run check's own `journalctl` call failed. Now built into tools:
  `bench_set.py` (SDMA and MTP in each config copy, checks around each run) and `after_run.py` (exit 2 = tool
  error, not a symptom); `strata_bench.py` stops its server cooperatively.
- **Report 0110 (setup's configs, MTP, 262K, `--runs 5 --long 64k,128k`, one server start each), prompt tok/s
  4K/16K/32K/64K/128K, chat / agent decode:**
  - 2x R9700: 2,934 / 4,079 / 4,587 / 5,513 / 5,910; 92.4 / 97.9
  - NVIDIA + 2x R9700: 2,565 / 3,863 / 4,354 / 4,912 / 4,884; 98.8 / 104.4 (prompt -13/-5/-5/-11/-17%, ranges
    apart; decode ranges overlap)
  - one R9700: 2,006 / 3,068 / 3,059 / 3,144 / 3,081; 95.8 / 98.2
  - NVIDIA + one R9700: 2,108 / 3,273 / 3,276 / 3,508 / 3,391; 100.7 / 105.5 (prompt +7 to +12% from 16K, ranges
    apart; 4K and decode overlap)
  - NVIDIA alone: 657 / 2,187 / 2,207 / 2,205 / 2,150; 90.4 / 106.3
  - MixedGPU HIP engine without MMQ: all requests completed, no non-finite logits. HIP-only READMEs of 0109/0110 name
    the NVIDIA card (fixed since; `bench_rerender.py`).
- **Handoff 0131:** three upstream checkpoint fixes backported (#5848, #5847, #6011; unbuilt), tested with three pi
  agents at once against the maxperf config (parks and restores), 30 min, old against new engines, twice each. The
  rebase waits (the Human User): a target with a concrete gain (Qwen4: 0.2.26+), measured no slower. The tier 1 log
  analysis only if the issue comes back after the fixes.
- **Other agent tasks (the Human User, 2026-12-25: Python, web development, "something that is not software programming directly"):** all recordings so far are one C++ task, and how much is drafted right depends on the text. Ready: `.ai/runs/pi-documents`,
  18 invented documents (6,800 words) with 28 hidden contradictions, 11 deliverables, no internet, and a key.
  Also `.ai/runs/pi-python` (evaluate a week of cold store measurements with 18 traps; `reference.py` gives the right figures) and `.ai/runs/pi-web` (app of a tool library; the first version had 102 bookings, ten of them wrong). Both prompts
  hold more than fits into 10 minutes. Chosen with `PI_TASK=pi-python` or `pi-web`.
  **Report 0186 (one live session on 1+2, beside report 0183's three C++ sessions):** the task works, but fills only 10 minutes: all 11 items written by minute 8, pi ended by itself at 10.4. Thinking 118.8 tok/s (C++ 103.8 to 111.0),
  tool calls 129.0 (154.5 to 161.7), drafts accepted 76.3% (81.6 to 82.4%), J/tok 4.11 (3.90 to 4.00). 26 of 28 contradictions found. One run: a first look. The recording is in `out/handoff-0186/recordings/documents/`.
  10 minutes per task (the Human User, 2026-12-25).
  **Report 0187 (one live session each on 1+2, `c3df14-32`):** both tasks fill the time, pi was stopped in the middle. Thinking / tool calls in tok/s: Python 102.8 / 155.8, web 106.7 / 157.8, as C++ (103.8 to 111.0 / 154.5 to 161.7); only
  documents differs (118.8 / 129.0). J/tok 4.04 and 4.01. The report says the other differences between `c3df14-32` and `12-live` (reserve, `HIP_FORCE_DEV_KERNARG`, two logging and wait variables) were not measured: report 0176's `t12` against `s12-kv0`
  had all of them together, thinking -0.5%, tool calls -0.3%, prompts +0.2%; the expert profiles are identical (report 0175). Recordings for all four tasks are there.
- **Agreed on 2026-12-25 for handoff 0188:** the quick benchmark is shown in full, with a note that its decode speed comes from very short answers; how to present it is decided later. One R9700 gets both expert-swap improvements and keeps setup's K/V window of 32K. 1+2 stays
  `c3df14-32` without them: it swaps nothing, and `STRATA_MIXED_RES_PATCH` switches itself off with more than one AMD card.
- **`pi-documents` replaced (2026-12-26):** the Human User found the first version too small ("a toy dataset") and made larger variants. His medium one was reviewed: 18 good new contradictions, but 90% of the added words were repeated filler. The new version has 31,000 words without it,
  72 contradictions and 14 traps; `check_key.py` checks the key. Recorded in handoff 0188 before round 1. Report 0186's figures belong to the first version.
- **`pi-web` replaced (2026-12-26):** by the Human User's "pi-web small": three branches, 1,000 bookings, ten specifications with 69 numbered requirements, 74 worked scenarios. Reviewed by Chat AI: his key agrees with a second calculation written from the specifications alone. Changed: the page
  and the catalogue come before the difficult rules, and a specification is read with the step that needs it (his run: 74% of the tokens were thinking, no page after 15 minutes); real products, work for the counter today, longer queues. Recorded in handoff 0188. Report 0187's web figures belong to the first version.
- **Handoffs 0189 and 0190** (the Human User, 2026-12-26, from a code review by Claude Fable 5.2): 0189 is done and merged. 0190 is written by Chat AI (Opus 5.6) on `feat/front-prompt-plan`: prompts of one chunk read in smaller ones beside a front stage, off by default; not built yet.
- **The Human User's own live runs (2026-12-26, 15 minutes each, his sampler, one run each; the configuration is not noted),** thinking / answering / tool calls in tok/s: documents 115.0 / 95.0 / 120.1 (this repository's version), 123.3 / 92.7 / 130.4 (his medium), 118.4 / 96.1 / 125.5
  (his extreme); Python 109.2 / 93.9 / 153.6 (one week of data), 102.0 / - / 154.5 (his medium, 90 days); web 112.6 / 93.6 / 155.1 (his version). The documents task of this repository: all 14 results done, pi was checking them when the
  15 minutes were over.
- **To do after the benchmarks:** (1) documentation: per-phase figures instead of the overall decode value in README and `docs/MIXED_SPLIT.md`, quiet mode's energy row by the J/tok rule, the known issue about restores (report 0172: 307 without an error), what daily use
  `c3df14-32` has, a checklist and release text for preview 2; (2) setup writes `STRATA_HIP_ADAPT_KERNEL_COPY` for 1+2 where the cards do not hold every expert, after a test with a larger model; (3) old branches on GitHub: only the Human User can delete them.
- **The Human User's own live run with `c3df14-32` (2026-12-25, 30 minutes, his phase script; the task is not noted):** first / second 15 minutes, tok/s: thinking 108.5 / 104.4, tool calls 158.2 / 152.6, answering 98.3 / 96.0 (3,061 and 4,558 tokens).
  Over the 30 minutes (tokens / seconds): 106.4, 155.6, 96.9. Thinking and tool calls as in report 0183's three live sessions.
- **For the Human User's daily work:** `.ai/runs/c3df14-32-daily.py` writes `strata-iq3_xxs-c3df14-32.json` (the tested options, his port and picture reader). It uses the engines in `out/handoff-0176/clone`: never delete them in a cleanup. Since 2027-01-01 `.ai/runs/daily-keep-awake.py` writes a third file, `...-awake.json`, with the second R9700 kept awake; it uses `out/handoff-0196/hip` and `out/handoff-0190/cuda`: never delete these either.
- **`c3df14-32` is the default of 1+2 (the Human User, 2026-12-25).** Reports 0180 to 0186 ran with `12-live`, what setup wrote with `"layer_split": "auto"` (31): equally fast (reports 0160, 0176), but it had crept in without him knowing. Setup now writes
  32 for the tested cards; the documentation shows the configuration by name, and a test keeps both in step.
- **The path from the engine to our tok/s checked (Chat AI, 2026-12-25, on the Human User's request):** code read, and Strata's server run with a stand-in engine of known speed (`.ai/runs/verify-speed.py`, no GPU).
  Nothing counts more time than the engine spent writing. The engine's figures: +0.1%. The phases come out slightly too fast: tool calls +0.8 to +1.5%, thinking +2.8 to +3.5%, with the Human User's own script, `phase_tps.py` and
  `phase_probe.py` alike, because the opening of a tool call still counts as thinking and stalls without a new token are left out. In the test that opening is about four times as long as with the real tokenizer (estimate), so the real
  error in thinking is smaller. The engine's own clock was only read in the code; the receiver's clock in report 0185's runs can confirm it.
- **Report 0185 (1+2, report 0183's three live sessions replayed with `--as-live --length own --sampling recorded`): the replay behaves like the live session.**
  - Thinking tok/s live / replay: 103.8 / 104.3, 111.0 / 112.2, 106.8 / 104.3. Tool calls: 156.3 / 155.4, 161.7 / 161.2, 154.5 / 155.7. New tokens equal, reading +1 to +3%. The share of thinking scatters (+13 / -6 / -1 points).
  - **The speed belongs to the work:** session 2 is the fastest live and in its replay, in both phases. The Human User's own session (115.6 / 162.8) lies above all six; nothing in the environment, his configuration or the replay method explains it, so its
    text remains the likely reason (not proven).
  - J/tok, median: live 3.98, replays 3.95 (base 15.8 W subtracted). Sound: median 44 to 46 dB(A), L90 40 to 43.
- **Found 2026-12-25 (Chat AI, after the Human User's doubts): our replays shorten the thinking.** `replay_session.py` set `max_tokens` to the recorded answer's length; the server then keeps a quarter to a half of that for
  the answer and closes the thinking early (`serve/server.py`, #984). Counted the same way from the stream, the agent-session slice has 27.7% thinking in the recording and 15.2 to 17.9% in report 0184's replays. All replays before
  this date have it, for every setup alike: comparisons between setups on one slice stand, overall decode speeds are too high, and part of what report 0183 put down to greedy sampling may come from it.
  `--length own` keeps the agent's own limit (not run on an engine yet).
- **Report 0184 (agent-session slice, greedy, `--as-live`, two runs each):**
  - **Our benchmark environment does not slow the engine down:** decode without THP switch and system probe against with them -0.4% (setup's 1+2) and -0.2% (the Human User's configuration). Not tested on the 4070 alone and 1+1, where the
    old memory reading took 0.28 and 0.38 s of every second; it is once a minute now.
  - **Setup's 1+2 and the Human User's configuration (15 layers, drafter on the second R9700, `build-0093`) write equally fast:** 149.3 against 150.2 tok/s. Setup's reads in 26.5 s against 31.1 (-15%) and is much quieter: second R9700
    140 W, fan 37%, 97 C hottest against 215 W, 56%, 105 C; median 44.1 dB(A) (one run) against 53.1 and 53.2. The cards draw about 440 against 491 W: more power, no more speed.
  - **His live 146.2 tok/s is not explained by the environment or by his configuration.** Left: the text of that session, or how pi was started.
- **Report 0183 (1+2: three live pi sessions of 10 minutes, the three early slices and the three live sessions replayed with `--as-live`):**
  - **Live sessions repeat well:** reading and writing per 1,000 written tokens 7.64 / 7.49 / 7.68 s, decode 136.8 / 140.1 / 136.1 tok/s.
  - **Early slices against live, to 50,000 written tokens:** 7.63 against 7.78 s per 1,000 (-1.9%, the same). Thinking is not: 119.7 against 106.8 tok/s.
  - **Each live session against its own replay:** new tokens equal (-0.1%), reading +2 to +9% (0.5 to 2.4 s), total -5.8 to -7.4% (limit 5%). Two causes (Chat AI): decode +4 / +7 / +7% in the greedy replay; and up to 20 s of the
    live total were the request cut off at the end, which `recorded` counted as a pause (fixed). Without the rest: -3.4 / -6.2 / -6.0%.
  - **Live against live (Chat AI, corrected):** about 1.3x for 1+2 against the 4070 alone in the first 10 minutes (1.28 to 1.43), an estimate for equal shares of thinking. The 1.4x first stated here compared sessions with 45 to 76% thinking (4070) against 30 to 36%.
  - **The Human User's own session (146.2 tok/s, 15 minutes, 1+2, his configuration) is faster than all eight comparable live sessions in our benchmark** (0128, 0133, 0183), in thinking and in tool calls. The share of thinking explains
    2 to 5 of the 7 to 11 tok/s. Open: a good run, or something in our benchmark environment (THP off, probes, the recorder). Handoff 0184.
  - Sound (daytime, other noises in the room): median 44 to 46 dB(A), L90 40 to 43 in the live sessions; the meter's distance is not noted.
- **Report 0182:** 130 unused builds deleted on the Human User's OK, 62.7 GB. Left: the four `build-0093-*` of his config, `out/handoff-0176/clone` (engines of the current runs), two picture readers, and the single engine
  files of reports 0145 to 0173.
- **Sound level in every sampled run (the Human User, 2026-12-24):** `system_probe.py` stores the reading of the SLM-441 meter beside fan, power and temperature when `slm` is installed
  (https://github.com/civcode/slm-441), and its report shows average (Leq), median, L90 and loudest. Without the program or the meter the runs are as before. Works with the real meter (report 0181).
  - **Report 0181 (1+2, 25 requests, 2 minutes; one meter position, distance not noted):** one reading a second, no gaps. Idle median 33.4 dB(A), L90 32.5; steady load 38.4; loudest 51.2, in the
    warm-up prompt, with the 4070's fan at 90 to 100% for 8 s. The level follows the fans (correlation 0.92), 10 to 40 s behind the load.
  - **For reports:** the timed part only (the warm-up adds about 2.5 dB to the whole run's average); median and L90 beside the average; the meter's distance; levels from different positions are not compared.
    `slm serve` runs as the transient user service `slm-serve`; after a restart of the machine it must be started again.
- **Report 0180: the corrected replay (`replay_session.py run --as-live`) reproduces the live session** (the 4070 alone, agent-session slice, one run): new tokens 26,758 against 26,872 live (-0.4%), reading 92.7 s
  against 91.4 (+1.4%), total for the recorded tokens 587.6 s against 594.1 (-1.1%). The pinned state works beside a front stage too (69 of 69), nothing was parked.
  - **1+2 on this slice: 1.46x the 4070 alone** (402.7 s; reading 27.0 s, decode 146.9 tok/s). Whole sessions, estimated from it: 1.35x to 1.4x. 1+1 and the whole R9700 are not measured this way yet.
  - **The live sessions:** 90 minutes on the 4070 are 86% writing, 10% reading, 4% pauses. Even instant prompt reading makes them only 1.11 times as fast; the rest of a speedup is decode.
  - Prompt averages of corrected and uncorrected replays cannot be compared (289 against 389 tok/s on the same card): what is left to read is mostly short prompts with a fixed cost each.
- **Found 2026-12-24 (Chat AI, from reports 0156, 0157, 0174): replays read 2.2 to 2.8 times the new tokens of the recorded sessions** (678K against 286K over the nine slices). The likely cause: the model writes other
  words than in the recording, so the next request's history is not in the cache from that reply on. On the 4070 the replays read for about 1,312 s; the 90 recorded minutes leave at most 609 s for reading and pauses. Decode figures and
  comparisons of prompt speed stand; wall times, session times and speedups overstate the gain of a live session. Estimate for the live 90 minutes: 1+1 at 16 GB about 1.1x, at 32 GB 1.2x, 1+2 1.4x
  (one slice of the replay: 1.29x, 1.45x, 1.66x). The time column is out of the documentation.
- **Report 0179 (1+1, the picture reader on the CPU and on demand, vanilla's `"elastic": true`; one run each):**
  - **The loader works:** starts with the first picture (2.0 s in all), 1.0 s for the next, stops after 120 s, starts again; three drawn pictures read right. 0.9 GB of RAM while it runs. Not tested: small text, large photos.
  - **The freed VRAM (about 780 experts on the R9700) is worth little:** 32 GB prompts -1.0%, decode +0.5%, CPU 38 against 41%; 16 GB (simulated) prompts +5.2%, decode +2.1%, one run. About 0.5 GB more RAM free.
  - **16 GB with what `chat/setup-1plus1-reader` writes: prompts 954, decode 117.7 tok/s,** against report 0178's `16a` (setup's settings today) +14% and equal, 2.8 GB more RAM free. Merged on the Human User's word (2026-12-24).
- **Report 0178 (1+1, agent-session slice, one run each):**
  - **32 GB, setup's own config: prompts 1,413, decode 126.3 tok/s, CPU 41%; merged (`adadef797`).** Against the settings before (`32a`): prompts +32%, decode +2% (undecided). The fixed cache on the 4070 took CPU load
    from 57 to 37%; the rest above 24% is most likely the R9700's missing experts (about 3,000; 4,000 with the picture reader and the 700 MiB reserve).
  - **16 GB (simulated) with a real card's K/V window: decode 118.1, prompts 838,** 6% and 2.2 times the 4070 alone (another session). The 4,096-cell window of the earlier runs had changed little (decode +3.5%, prompts
    -2.5% now). **The whole K/V in VRAM with 14 layers: prompts +15% (967), decode equal (118.9), 2 GB more RAM free.** Not in setup yet: no run with the picture reader and setup's reserve (about 4,240 of 17,408 slots
    left on the R9700).
- **Report 0177 (1+1, agent-session slice, one run each):**
  - **32 GB: 14 layers and the whole K/V in VRAM on both cards: prompts 1,408 / 1,072 tok/s (+31%; +25% against report 0174's run),** decode 122.6 / 123.7 (undecided), wall time -4.9%. The
    R9700's streaming costs about 11% of the prompt speed, the 4070's another 18%. It costs the R9700 1,181 expert slots, and CPU load goes from 24 to 57% (the 4070 is 38 experts short: `--expert-cache 7168`
    should fit, not tested).
  - **The simulated 16 GB runs were not what their configs say:** the server's check (`fit_start`) took the 4070's 16 GB and the R9700's 16,550 MiB reserve and lowered the K/V window to 4,096
    cells. The runs checked, 0150 to 0174, have it, report 0174's 16 GB figures included. All 1+1 comparisons among themselves stand; against the 4070 alone (32,768) and for a real 16 GB card
    they must be repeated. Fixed: the check is left out beside a front stage. A real 8 GB NVIDIA card was affected too (calculated).
- **Report 0176 (agent-session slice, three replays):** `--kv-resident 32768` was what slowed setup's 1+2: with 0 setup's config reads 1,518 tok/s (tested 1,515), with 32768 the tested one 1,128. It
  costs 0.2 to 0.35 s a prompt and 13 to 15% on a 171K prompt; decode undecided. 0 needs 650 to 880 MiB more on each R9700 and 700 on the 4070 and saves 3.4 GB of RAM. Merged (`ed88818cb`): setup leaves
  the option out where the cards hold every expert; its message follows now (not run by the agent yet). The automatic conversation cache came out at 11,520 MiB on 1+2, as the rule
  gives; not filled under load.
  - **Open: 1+1 still streams the K/V.** With 15 layers the 4070 has 679 MiB free, too little for all of it; with 14 1,443 MiB, at the same decode (report 0174: -0.5%). On the R9700 it would cost expert slots
    (report 0175: 1,009 fewer cost no speed at 32 GB).
- **Report 0175 (fresh setup of the merged branch, agent-session slice, one run each):**
  - **1+1 (32 GB): setup's config equals the tested one** (decode 125.4 / 125.5, prompts 1,115 / 1,116 tok/s). The merged engine reproduces report 0174.
  - **1+2: decode 146.5 / 149.6 (undecided), prompts 1,114 / 1,515 (-26%), solved by report 0176.** About 0.2 s more per prompt, 17 s of a 363 s session. First suspect: `--kv-resident 32768` (tested: 0), which buys
    nothing where the cards hold every expert. Not excluded: split 31 against 32, the reserve, `HIP_FORCE_DEV_KERNARG`. The documentation's 1+2 prompt figures are the tested config's.
  - **Three agents at once with a 12 GB conversation cache: a draw,** 1+2 60 steps / 117 tok/s, two R9700s 63 / 114. **This replaces report 0172's 52 against 26,** which came from the 8 GB limit.
    1+2 is quieter (hottest fan 42% against 72% on average) and lost 38 s to driver pauses against 8 s.
  - Proposals: automatic cache maximum 8 -> 16 GB with the 4070's part counted (12 GB tested, 16 calculated); no "needs ~70 GB of RAM" warning where setup writes `--mmap-experts`.
- **`feat/pipelined-1plus1` (`9de4dd5f5`) merged into the release branch, and setup writes the settings of report 0174 (the Human User, 2026-12-24); built and run in report 0175.** The drafter goes
  on the NVIDIA card when MixedGPU is chosen, with the tested draft options and variables; 15 layers beside one AMD card, 14 beside two, one fewer with a display.
  An earlier config stays as it is until MixedGPU is chosen again. On 1+2 with 64 GB on the AMD cards setup writes `--mmap-experts` again: the cards hold every expert, the
  shared arena would take 41 GB of RAM for nothing (report 0172 needs that RAM for conversations) and had more driver pauses (reports 0120, 0130).
- **Report 0174 (the night run, 50 runs, `8477530fd` with the read ahead on; the nine slices, median difference to the 4070 alone of the same night):**
  - **1+1 at 16 GB: decode +1.2% (-1.1 to +4.5), prompts +127%: on par in decode** (report 0157: -6.8%); sessions 23% sooner. **1+1 at 32 GB: decode +10.8% (+7.9 to
    +16.4), prompts +198%, ahead on all nine slices,** the least energy per token (3.76 J). **1+2: +28.7% / +278%.** Medians, decode tok/s: 111.4 / 113.1 / 124.6 / 143.5.
  - **Agent-session slice,** decode / prompt tok/s: 111.3 / 389, 112.7 / 853, 122.4 / 1,125, 150.0 / 1,542.
  - **Layers stay:** 14 on 1+2 (13: long prompts 3-5% faster, decode the same), 15 on 1+1 at 16 GB (from 16 on the 4070 cannot hold its experts: CPU 71%, windows 9-14% longer).
  - **1+2 reads 192K at 7,042 and 256K (254,481 tokens, 35.9 s) at 7,111 tok/s.**
  - Not in this run: one whole R9700 (32 GB) on the same engine, the other single card 1+1 at 32 GB has to beat (last: report 0162, `g4-32` +24.3% decode, -1.8% prompts, but `r1` with two drafts at most).
- **Report 0172 (three agents at once, 10 minutes; steps completed):** 1+2 52, two R9700s 26, 1+1 at 16 GB 14, the 4070 alone 6. 1+2 kept all three conversations (228 switches in
  40 minutes, each from a parked copy, about 1.2 s; none failed). **Two R9700s against 1+2 is not a fair result:** the automatic cache stops at 8 GB and evicted 12 conversations with 45 GB of RAM free.
  The 4070's part of a parked conversation is not counted in the budget. 1+1 and the 4070 alone cannot keep three conversations of 140-170K tokens in 62 GB. 307 restores, no non-finite event.
- **Report 0173 (the read ahead past checkpoints):** correct: the 4070's prompt chunks are the same bits with and without it (70 of 70), and report 0171's wrong code comes back with it **off**. Prompts on 1+2
  +16 / +28 / +37% at 32K / 64K / 128K, on 1+1 0 / +11 / +18%; decode unchanged. On by default since 2026-12-24 (the Human User's word).
- **Report 0171 (`9e16af05e`: the read ahead past checkpoints, parking on 1+2, the agent-session slice):**
  - **Agent-session slice** (`session-0156b` late; the read ahead off; decode / prompt tok/s): the 4070 alone 111.2 / 387, one R9700 at 16 GB 99.6 / 766,
    1+1 at 16 GB 113.2 / 857, `c3df14-32` 146.0 / 1,531. **1+1 at 16 GB is on par with the 4070 alone in decode (+1.8%, undecided) with prompts 2.2 times
    as fast, the slice 18% sooner;** against one R9700 at 16 GB +13.7% / +11.8%.
  - **Parking on 1+2 works:** 4 parked, 2 restored, none skipped per check; a return reuses all but 96 of 59,700 tokens.
  - **Finding, settled by report 0173 (a slip of the model):** with the read ahead on 1+1, one of 58 codes was wrong (the code of the line above), without it none. So it was not benchmarked. Hints from the
    checks: 60K prompt +28% on 1+2, +14% on 1+1. Chat AI's reading: chunks end at about 14.9K, 29.7K and 44.6K tokens, and the first
    checkpoint is at 29.7K, so the change acts only after it; the wrong entry stands at about 26.6K and was read the same way in both runs. That points to a
    chance slip (part of the experts is computed on the CPU, so results differ slightly between runs), but does not prove it. The change is off by default since
    2026-12-23 on the feature branch (not built yet), with one small fix (a reset forgets a part saved ahead; it did not play a role here).
- **Report 0170 (1+2: prompt reading traced, the serial loop, driver-managed host memory):**
  - **Long prompts wait for the checkpoint rule, not for a slow card.** After a chunk that ends at a checkpoint (every 16,384
    tokens, so every second 8K chunk) the 4070 does not read ahead; the first R9700 waits for it 7.6 of 23.2 s at 128K. Calculated gain
    of reading ahead past checkpoints: +16% at 32K, +28% at 64K, +35% at 128K (the model matches the measured times within
    1-4%). `--prompt-cache-every 32768` instead: +16-18%, calculated. Fewer 4070 layers: 2-6%.
    Chat AI's code reading: the front stage's state is exactly at the checkpoint when its chunk is done, so it can save its part then,
    before the next chunk starts; the host then skips its later request. 1+1 has the same rule and 16K chunks, so there **every**
    chunk ends at a checkpoint and none is read ahead.
  - **Serial on 1+2:** 112.8 against 137.7 tok/s (-18%), 32% less card power. The pipeline stays.
  - **`HSA_USERPTR_FOR_PAGED_MEM=0` (with `HSA_SVM_FOR_PAGED_MEM=0`) acted but did not reduce the pauses.** 87-95% of the paused time falls in seconds with
    background compaction (`vm.compaction_proactiveness` is 20), 46 GB of RAM available. A test with 0 is a system setting; the Human User does not want it at the moment (2026-12-23).
  - **1+2 with the drafter on the 4070 parks no conversation** (12 of 12 skipped, "invalid or overflowing K/V byte estimate"). Chat AI's code
    reading: the last stage saves the drafter's K/V with its part, and with the drafter in the front process that state is empty here (`use_mtp`
    where the first stage's branch already asks `mtp_kv`). Fixed on the feature branch 2026-12-23, not built or tested yet.
- **Report 0169 (the residency-table patch and the prompt kernel copy, `4dede2df3`; `session-0156a` late):**
  **`STRATA_MIXED_RES_PATCH=1` is the setting for serial 1+1.** The table was the fixed part of the swap wait: 4.9-5.6 ms a round,
  0.03-0.05 with the patch; 0 mismatches in both table checks. Decode 108.0 and 110.0 tok/s against 101.4-103.0 in three
  references (+6.4%; about 5% of it direct). Against the 4070 alone (105.3, one run) +4.5%, about +1.5% at an equal mix of
  thinking and tool calls: **on par, prompts 2.3 times as fast: the target for 1+1 at 16 GB (`.ai/PROJECT.md`) is met on the development
  slice.**
  **`STRATA_MIXED_PROMPT_KERNEL_COPY` stays off:** the first replay with it stalled for about 170 s while reading the warm-up
  prompt (R9700 100% busy at 85 W, the engine aborted itself; found by the new stall check); two short starts with it were clean and
  hint at 1-3% on 1+1, nothing on one R9700. Cause unknown; the change is not ruled out. Second stall in two sessions
  (0168: SDMA on, this switch off), both while the 175K-token warm-up was read, with a driver restore worker warning nearby.
  Not run: both switches together, one R9700 with the patch, the quick benches.
- **Report 0168 (faster expert-swap copies into the R9700; twelve replays, `session-0156a` late, one each, reference twice
  and 0.3% apart):** `STRATA_HIP_ADAPT_KERNEL_COPY=1` with SDMA off is the setting to take: serial 1+1 99.8 -> 104.1
  tok/s (+4.4%, about 3% of it shorter waiting), `nv` 106.4, so -2.2% (undecided; -3.2% against report 0166's `nv`
  mean), prompts +130%. With overlap on top 105.7 (undecided). Overlap alone and 48 swaps: no clear gain. 16 GB like
  for like, both with the kernel copy: 1+1 +18% decode, +12% prompts over one R9700.
  **SDMA on** (three runs, a one-time exception, now ended): decode as with the kernel copy, prompts +12% on 1+1 and +24% on one R9700; but
  `sdma-ov` stood still for 32 s in its warm-up (R9700 100% busy at 87 W), unexplained, not caught by the after-run
  check. **SDMA stays off.** Correction to 0167: slow copies are only part of the wait; 1.1-1.7 ms per window remain
  with every copy method. Chat AI's code reading: after each swap round the whole residency table goes up with a
  synchronous copy on the default stream; vanilla's own comment gives about 4 ms for that beside swaps, and it has a
  kernel patch of the changed entries (`res_patch`) that this mode does not use. The experts streamed while reading prompts
  take the ordinary copy at every site in `src/prefill/prefill.cpp`, never the kernel copy. Neither change is made or
  measured.
- **Report 0167 (where serial 1+1 loses its 2 ms per window; four traced starts, 15 requests each):** one cause, the
  expert-swap copies into the R9700. They hold up serial 1+1 by about 2.6 ms per window against 0.5 ms on the 4070
  alone (which copies while the next window runs; the engine turns that mode on by itself only in CUDA builds). The
  drafter is as fast as on the 4070 alone (2.78 against 2.80 ms per round); the extra "drafting" is the row copy off the
  R9700 waiting 1.2 ms behind the swap copies (0.05 ms alone). Link 0.03 ms; the 4070's clock 5% lower without a
  throttle reason. Swap copies: an estimated 10 GB/s on a link measured at 28.8; one R9700 alone the same (9.5). Why:
  not proven (single 1.7 MiB copies by the shaders with SDMA off; also to check: whether the whole RAM copy is
  page-locked for the R9700). `--adapt-async 1`: accepted, only moves the cost (-1% per token, undecided). Not measured
  yet: `STRATA_HIP_ADAPT_KERNEL_COPY=1`, `STRATA_ADAPT_OVERLAP=1`, `--adapt-swaps 48`; upper limit 2.0-2.5 of 29.1 ms.
- **Report 0166 (the front drafter's context fix `49c8d50c2`, built and measured; `0156a` late, one replay each, `nv`
  two, 0.3% apart):** cause proven: three drafts, MTP only, 81.0% accepted (before 76.7%, `nv` 81.7%). Normal
  operation: `g4` 100.1 -> 99.4 tok/s (acceptance 71.2 -> 74.0%), `c3df14-32` 133.6 -> 136.4 (82.4 -> 86.0%), both
  undecided. 1+1 against `nv` (107.6): -7.7% decode, prompt x2.3. **1+1's pipeline gains nothing** (`--pipeline-windows
  0`: 99.0 tok/s, J per token 5.10 against 5.49, CPU 40% against 58%). **16 GB like for like, 1+1 against one R9700:**
  decode +15.8%, prompt +14.0% (964 against 845); quick bench prompts +22 / -1 / +15 / +18 / +16% (4K to 128K).
  **Where the serial gap is:** 28.4 ms per window against 27.2: verify 23.3 against 24.1, drafting 3.7-3.8 against 2.7,
  expert-swap wait 1.2-1.3 against 0.4. The drafter's 1.0 ms is unexplained; Chat AI's code reading found the same
  graphs and window kernel, and the engine has timers for it (`STRATA_DRAFT_TIMING`, `STRATA_MTP_PROFILE`,
  `STRATA_SPLIT_TIMING`). RAM: 4.7 GB available in 1+1 (3.7 in its quick bench), one 13.7 s driver pause there.
- **Report 0165 (controlled MTP acceptance: MTP the only draft source, no guessed windows, serial loop; `0156a`
  late):** one draft per window: `nv` 91.1 / 91.3%, `r1` 91.3%, `2x` 90.7%, `c3r` 91.9%, **`g4` 89.2%**; three: `nv`
  81.7%, `g4` 76.7%. A split as such costs nothing; the drafter on the 4070 does, also on identical text (first draft
  wrong 22 times against 5). Suspected cause: the front stage's drafter lost its context at every checkpoint restore
  (41 of 42 turns). About half of report 0164's gap (5 of 11 points); the rest is what lookup and guessed windows
  took. `g4-a3` serial 100.3 tok/s, as the pipelined `g4` in report 0164 (98.7 / 100.3, another session): a hint that
  1+1's pipeline gains nothing here. **Fix on `feat/pipelined-1plus1`** (`Restore` keeps the drafter's cells, as
  vanilla does): CPU tests and `check_off_is_vanilla.py` pass; engines not built, effect not measured.
- **Report 0164 (1+1 decode, fair single-card baselines; `0156a` late, one replay each):** `--mtp-max-t M` counts
  the window's tokens (`2` = one MTP draft, `4` = three; report 0163's "2 drafts" is one). No setting closes the 1+1
  gap: `g4` as it is stays best (mean 99.5 tok/s, -8.6% against `nv` 108.8; thinking -15.8%, tool calls -1.3%;
  prompt +129%). `g4-m2` (one MTP draft) -4.4%, theta 0.2 the same, front priority off -1.4% (undecided), no guessed
  windows (theta 1.1 turns B off altogether) -8.7% against `g4-m2`: the overlap pays. `c3r-m2` (drafter on the
  R9700) -4.8% against `g4-m2`. Single cards: `nv` best at window 4 (2: -13.4%, 3: -5.3%), `r1` best at 4 (+12.0%,
  100.9 tok/s, on par with `g4`; still rising: longer not tested). **Where the gap is:** `g4` and `nv` have the same
  window size (3.4) and time per window (27 ms); `g4` accepts 71% of MTP drafts against 82%, so 2.67 against 2.92
  tokens per window. Guess held: 33% of windows, 22.2 ms, 3.0 tokens; fresh: 29.6 ms, 2.53. Lower MTP acceptance
  also without guessed windows (one draft: `nv-m2` 88.5%, `g4-m2-noB` 84.8%, `g4-m2` 81.4%, `c3r-m2` 83.5%; report
  0162: `2x` 84.8% against `r1` 87.4%): partly unexplained. Traces: drafting for B lengthens the 4070's 2-token
  windows by about 0.6 ms (11%), about 1% of decode time. Memory: the two 1+1 processes share one RAM copy of the
  experts (31,243 MiB Shared_Dirty in both); all processes 50.9 GB PSS against `nv`'s 48.7.
- **Report 0157 (the replay test, 40 replays: `nv`, `g4`, `2x`, `c3df14-32` on all nine slices):** no errors, no
  prompt mismatches; two runs of a config within 1.8% in decode. All nine slices agree in sign. Medians: 1+1 `g4`
  against `nv` decode -6.8% (slices -2.7 to -10.9%), prompt +126%; 1+2 `c3df14-32` against `2x` decode +7.4% (+4.4 to
  +9.8%), prompt +12.7%. Conclusive by 0162's rule: the development slice is **`session-0156a` late** (`--start 66
  --limit 42`). `0156c` middle (reports 0158-0163) flatters 1+1 decode by about 4 points.
- **Report 0162 (the settled configurations on `0156a` late, one replay each, 0155's builds):** decode / prompt tok/s:
  `nv` 108.3 / 421, `r1` (one R9700, experts in RAM, 2 MTP drafts) 88.9 / 1,280, `g4` 101.6 / 974, `g4-32` 110.5 /
  1,257, `2x` 127.5 / 1,436, `c3-34` 138.1 / 1,588, `c3df14-32` 135.3 / 1,613. `g4` against `nv` -6.0% / +131%;
  `g4-32` against `nv` +2.2% / +198%, against `r1` +24% / -1.8%; `c3-34` against `2x` +8.3% / +10.6%; `c3df14-32`
  against `2x` +6.2% / +12.4%, against `c3-34` -2.0% / +1.6% (undecided) at 4.50 against 4.94 J per token and
  `07:00.0` 120 W / 33% fan against 181 W / 50%. RAM: `nv`, `r1`, `g4`, `g4-32` use 49-56 GB (experts in RAM;
  MemAvailable down to 4.6-7.1 GB), the 1+2 configs 15 GB, `2x` 11 GB. CPU: `nv` 39%, `g4` 57%, `g4-32` 49%, 1+2
  5.5%. Drafts accepted: `nv` 81%, `g4` / `g4-32` 71%, 1+2 81-85%. `r1` kept `2x`'s 2 MTP drafts (its decode may be
  understated); no R9700 alone limited to 16 GB was run.
- **Report 0163 (MTP draft settings for `c3df14-32`, stage 1; `session-0156c` middle, one replay each):** the
  reference's own settings are the best overall: `--spec 5 --mtp-max-t 2 --spec-min-p 0.5`, drafter window 16K (the
  three reference runs span 1.8%; `p05` equalled the reference). `--spec N --mtp-max-t N`: N = 3 -2.0%, 4 -2.7%
  (undecided), 5 -7.1%, 6 -12.3%; `--mtp-window 32768` -0.4%. Per phase: tool calls fastest at 4 MTP drafts (+3.1%,
  at the band's edge), thinking at the reference's 2 (3: -4%, 4: -10%, 6: -16%): a length per phase is a lead, not a
  finding (one run each). Longer drafts lower both R9700s' busy share and power; the 4070 stays 45-50% busy; 3.95-4.11
  J per token. `--mtp-max-t 1` not run.
- **Report 0161 (the R9700s reversed in `c3df14`; traces; long-prompt quick bench):** the last stage's low clock
  (2,300-2,440 MHz while busy) follows the position, and costs nothing: its window time is about 7 ms in both
  orders. The louder fan follows the card: `07:00.0` runs 4-5 points higher on average, 6-8 at peak, at about the
  same power. tok/s does not depend on the order (every split within 1.8% of its reference pair, 4.0-4.15 J per
  token). Quietest: the usual order, split 32 (fan peak 46.7-51%); most even power: reversed, split 30. Quick bench
  `c3df14-32` against `c3`: prompts +15.4% (4K) to +7.8% (64K) and +4.1% (128K, ranges overlap): report 0155's
  long-prompt loss of the drafter on the 4070 is gone with 14 front layers and all experts; decode undecided (chat
  -6%, agent -4%, overlapping). GPU pauses 7-16 per run reversed against 2-7 (the KFD eviction counter: GPU queues
  suspended while the kernel moves host pages the GPU maps; AMD cards only, summed over the cards).
  Probe data 0158-0161 (the Human User's run): at equal power `07:00.0` runs 8-10 °C cooler at the edge but a
  hotspot gap (junction minus edge) of 28-41 °C above 200 W against `03:00.0`'s 16-27 °C; its fan follows the
  hotspot. Likely the die-to-cooler contact (paste or mount) on `07:00.0`, not airflow: a hardware matter for the
  Human User.
- **Report 0160 (`c3df14` with layer split 32, 31, 30; `session-0156c` middle, one replay each, back to back):**
  against the split-32 mean (the two runs 2.5% apart in decode): split 31 -0.6% / -1.3%, split 30 -0.8% / +1.1%
  (undecided); energy 4.07-4.10 J per token for every split. #2 minus #1 power -62 W (32), -37 W (31), -25 W (30). The
  loudest fan peak: split 32 51.0% (#1), splits 31 and 30 55.7% (#2): #2 (`07:00.0`) is the louder card at equal power
  (report 0158), so the most even power is not the quietest. With the drafter on the 4070, #2 runs at about
  2,300-2,400 MHz while busy against #1's 3,000-3,130 (reports 0158-0160). GPU pauses 2-7 per run, 4-6 s in total.
- **Report 0159 (VRAM on the 4070 with the drafter there, `session-0156c` middle, one replay each, back to back):**
  against the `c3df-32` mean: `c3df-32-w8` (drafter window 8K; `c3df-32` already ran 16K) +0.3% / +4.7% (one run),
  163 MiB free (+3 MiB), still LOW, 10 GPU pauses; **`c3df14-32`** (4070 0-13 with all 7,168 experts, R9700 #1 14-31,
  #2 32-47) -0.3% decode / **+7.4% prompt**, 477 MiB free, no LOW, 2 pauses (1.2 s longest) against 7 (3.7-3.9 s);
  fans 51% or below. Against report 0158's `c3` (another session): `c3df14-32` -4.1% decode, +3.5% prompt. `c3` had
  2 pauses per run in report 0158 too: pauses are not only the 4070's VRAM. The layout for the MTP sweep:
  `c3df14-32`.
- **Report 0158 (1+2 layers moved to the first R9700, `session-0156c` middle, one replay each, back to back; 0155's
  builds; context 262,144 in every config):** against the `c3` mean (147.11 decode, 1,864.6 prompt; the two runs
  -0.1% / -2.1%): `c3-33` -0.1% / +0.8%, **`c3-34` -0.4% / +1.4%** (undecided), `c3df` -4.9% / -4.6% (LOW VRAM on the
  4070, 11 GPU pauses), `c3df-32` -1.9% / -4.4%. R9700 #2 (`07:00.0`, last stage) minus #1 (`03:00.0`) power: `c3`
  +67 to +74 W, `c3-33` +21 W, `c3-34` +2.8 W; #2's fan peak 77.6-80.0% (`c3`), 74.9%, 68.6%; with the drafter on the
  4070 every fan 51% or below. At equal power (`c3-34`, 209 / 211 W) #2's fan runs about 8 points above #1's: the card
  or its place is louder. Between runs the junctions fall within seconds, but edge and memory stay at 55-76 °C
  (34 °C at the first start); `c3`'s second run had #2's fan 6 points higher on average than its first.
- **Report 0155 (the 1+2 long-prompt fix, `feat/pipelined-1plus1` `aea8877ab`):** both engines built, CPU tests 2/2
  per backend (with the two-thread link test), `check_off_is_vanilla.py` 13/13. Quick bench (`--long 64k,128k
  --think`, one start each): `c3d` (drafter on the 4070) read every length to 128K with no link error, restart or
  failed request; drafts accepted 86-91%, as `c3`. Long prompts: `c3d` 4,732 / 4,782 against `c3` 5,197 / 5,304
  tok/s at 64K / 128K (-9% / -10%, ranges apart); agent decode -14% in the one start. Firmware 0ubuntu3.5 in place
  (DMUB 0x0A000800 on both R9700s): the topic is closed (the Human User, 2026-12-22).
- **Report 0156 (three benchmark recordings, 4070 alone, the Human User's full pi setup):** `session-0156a/b/c`, 30
  minutes each; byte-identical system prompt without a repository path, 14 tools, medium thinking, same first user
  message. Requests 108 / 183 / 133, generated 163K / 171K / 175K, context median 146-153K and largest 229-241K,
  decode while recording 103.5 / 107.8 / 107.7 tok/s. Nine slices of about 10 minutes in `.ai/DATA.md` (middle and late
  overlap by 4-9 requests in b and c). Check replay (0156a early, 4070 alone): 27 requests, no prompt mismatch, 113.7
  decode, 788.9 prompt tok/s. Merged after it: `chat/pi-stable-paths` (fixed pi paths outside the repository, absolute
  local package paths), `chat/handoff-0155-trim`, `chat/replay-warm` (a slice with `--start` sends request M-1
  untimed, one token, first; `--cold` as before).
- **Report 0154 (1+2 with the drafter on the 4070, one replay of `session-0151` each, `c3` first and last; 0152's
  builds):** against `c3` (mean 144.46 decode, 1,719.7 prompt): `c3df` (all 7,680 experts on the 4070, 159 MiB free,
  1,024-token front chunk) -3.7% / -3.2%; `c3d14` (14 front layers, auto cache 6,905 of 7,168: still 263 short, front
  pool 73-75%) -7.9% / +2.6% (two runs); `c3dn` (`STRATA_POOL_SPIN_US=0`) -7.3% / -9.3% (prompt one run). The CPU
  experts cost about half of `c3d`'s loss; the rest comes with the drafter on the 4070 (4070 50-54% busy against
  37-38%, drafts accepted 77.5-78.1% against 81.3-82.2%; not separated). The spin costs no tok/s: without it CPU 48% ->
  8.7%, package 102 -> 64 W. **By tok/s the drafter stays on the last R9700 (`c3`); the Human User keeps the drafter on the 4070 open for a more even load and a quieter fan (2026-12-22).** Report 0153's long-prompt bug
  with the drafter on the 4070: fixed on `chat/front-link-long-prompt` (`aea8877ab`, link lock and slot 8; link tests
  pass; engine not built yet).
- **Report 0153 (1+2 `c3` with the drafter on the 4070, `c3d`, and as `c3d` with layer 31 on the first R9700,
  `c3ds`; `2b29d2187`; `session-0151` replayed whole, two each):** engine decode `c3` 143.9, `c3d` 133.3 (-7.4%),
  `c3ds` 136.2 (-5.4%) tok/s; prompts 1,685 / 1,575 / 1,593 (-6.5% / -5.5%); ranges apart. Moving the drafter
  relieved the second R9700 (82% -> 54% busy, 250 -> 130 W; speculative window -0.4-0.5 ms) but the 4070 became the
  limit (38% -> 54% busy), the last stage's launch spacing stayed 9.1-9.2 ms, and fewer guesses held (77.5-78.6%
  against 80.8-82.1%). The drafter's 1,272 MiB leave the 4070 6,881 of its 7,680 experts: the missing 799 go to the
  front process's CPU pool, whose 15 workers then spin through the whole decode (whole machine 48% against 5-6.5%,
  CPU package 102 W against 49 W); with all 7,680 on the 4070 the pool is idle. Quick bench: in `c3d` and `c3ds`
  every prompt of 32K or more failed (`front link: a reply out of order` after the front's drafter prompt K/V, then
  an engine restart); 4K/16K worked (+7% at 16K against `c3`). Not seen in 1+1 `g4` (0149's long suite). `c3` 64K /
  128K 5,146 / 5,177 tok/s. Tokens: first differences at the first output token, before any chain; one or two probes
  over against `c3` (none in the control): the replays are provisional by count. Proposed tests (no engine change):
  `c3d` with all 7,680 experts on the 4070 (`--front-arg --expert-cache 7680`, 159 MiB free), and
  `STRATA_POOL_SPIN_US=0`. The CPU-expert count per window is not counted in pipelined decode.
- **Report 0152 (1+2 with the 4070 as a decode stage of its own, `STRATA_MIXED_C3=1`; `2b29d2187`; `session-0151`
  replayed whole, two each):** engine decode `2x` (two R9700s) 133.0, `m` (1+2 as before) 143.1 (spread 3.9%), `c3`
  145.8, `c3g` (gate, theta 0.4) 137.0 tok/s; prompts 1,512 / 1,695 / 1,716 / 1,730. 1+2 against `2x`: decode
  +7.6% (`m`) / +9.6% (`c3`), prompts +12-13% (small new prompts). `c3` against `m`: +1.9% decode, +1.3% prompts,
  inside `m`'s spread. `c3g` -6.1% against `c3`: with MTP 2 about 70% of guesses hold, and theta 0.4 drops good ones
  (gate and theta not separated). Long prompts (one quick start each): 64K / 128K `2x` 5,477 / 5,792, `m` 5,199 /
  5,362, `c3` 5,169 / 5,366 tok/s: 1+2 still 5-8% behind `2x` on long prompts. The trace shows real overlap in `c3`
  (488 of 1,167 front submissions while another window ran on the first R9700; none in `m`), but the last stage's
  launch spacing barely moved (8.94 -> 8.81 ms): the second R9700 (layers 31-47, head, drafter) limits decode; its
  window is 7.0-7.3 ms. Utilisation while decoding: 4070 37-38%, first R9700 91% (`m`) / 81% (`c3`), second R9700
  83-84%. Tokens: over-tolerance cases also between `m` and `m` (first-output logprobs differ before any undo, also at
  theta 1.1 with no guesses): a numerical variation not specific to `c3`, cause open. Task 0: the 1+2 quick-suite
  decode rates of reports 0106, 0119 and 0133's quick checks were serial (penalty fallback); the pi results (0128,
  0131, 0133) were pipelined. Replays ran before the token question was settled (a deviation, recorded).
- **Note on report 0152's `c32` run (the Human User, 2026-12-21):** run `replay-c32` (the second replay of
  `c3`: 1+2 with the 4070 as a pipeline stage of its own, `STRATA_MIXED_C3=1`, drafter on the last R9700) of
  `session-0151` reached, by `phase_tps.py`: overall 145.41 tok/s (23,585 tokens in 162.2 s), thinking 123.92 (8,369 in
  67.5 s), tool calls 160.77 (15,177 in 94.4 s). The Human User: very close to his best manual recording, a live
  15-minute pi session on 1+2 (`--spec 5`, `--mtp-max-t 2`, `--mtp-window 16k`, `--layer-split auto`;
  `HSA_ENABLE_SDMA=0`, `HIP_FORCE_DEV_KERNARG=0`, `GPU_MAX_HW_QUEUES=4`): 63 requests, engine decode 146.18 tok/s
  (94,066 tokens in 643.5 s, drafts accepted 83.6%); phases overall 146.03, thinking 115.58 (24,040 in 208.0 s),
  answering 98.44 (618), tool calls 162.77 (64,482 in 396.1 s). The replay against it: overall -0.4%, thinking +7.2%,
  tool calls -1.2% (other work and sampling: live and sampled against a greedy replay of another session). One
  greedy replay; report 0152 puts it next to `2x`, `m` and `c3g` and the other `c3` run. For scale, the same
  recording in report 0151: 4070 alone 112-113 tok/s overall, 1+1 `g4` 106.
- **Report 0151 (the pi benchmark session recorded on the 4070 alone, `session-0151`, 49 requests; replayed whole, two
  each, alternating):** engine decode `nv` 112.3, `c3r` 102.0 (spread 6.1%), `g4` 107.2 tok/s; prompts 553 / 1,248 /
  1,265 tok/s. Against the 4070 alone: decode -9.2% (`c3r`) / -4.5% (`g4`), prompts +126% / +129%. Same contexts as
  0150's slice (median 51.5K against 48.9K) but little new prompt per request (69K new in all). The 4070 alone decodes
  112 here and 95 on `session-20261123`; 1+1 102-109 on both: the result depends on the work. While decoding the R9700
  is 91-98% busy, the 4070 27-45%. `replay_session.py` now caps a cancelled request by its recorded chunks.
- **Report 0150 (the same 36-request replay, two each, alternating; 0149's builds):** engine decode `nv` (4070 alone)
  94.9, `c3r` 109.2, `g4` 108.1 tok/s; prompts 1,652 / 2,807 / 2,874 tok/s. 1+1 against the 4070 alone: decode +15.0%
  (`c3r`) / +13.9% (`g4`), prompts +69.9% / +74.0%; `g4` against `c3r` -1.0% / +2.4%. Every difference is outside the
  two-run spreads (decode 0.1-1.1%, prompts under 0.2%). This replay disagrees with the live pi sessions (0133 against
  0146-0148: 1+1 16 GB 2-4% behind in decode), which were different nights, builds and work. `g4-np` not run.
  While decoding: 4070 alone 170 W / 100%; `c3r` R9700 284 W / 98%, 4070 84 W / 28%; `g4` R9700 217 W / 90%, 4070
  129 W / 47%.
- **Report 0149 (the guess gate, `13ec5348b`; 16 GB, 15 front layers; one 36-request replay each):** tokens gate on
  against off 7 exact, 2 near, 0 over. Engine decode: `c3r` 108.1, `c3n` 105.2, `g2` 107.4, `g4` 109.3, `g6` 107.7
  tok/s (gate +2.1 to +3.9% against `c3n`, -0.6 to +1.1% against `c3r`; repeat spread about ±2%). Prompts +4.0 to
  +5.3% with the 4070 drafter. The gate stopped 249 / 535 / 1,295 of 4,287 fresh chains at theta 0.2 / 0.4 / 0.6;
  rolled-back guesses 3,046 -> 1,101. Gate and front priority were tested together. While decoding the R9700 is at
  98% / 286 W with its own drafter and about 90% / 218 W with the 4070's at the same tok/s: it now waits about 10% of
  the time. The log label was corrected (`072388d3b`, every fresh chain).
- **Report 0148 (16 GB, 16 front layers, serial and c3 with and without `STRATA_SPEC_COST=1`; one start and one
  10-minute pi session each):** the cost-aware window gives no measurable gain (effective +2.7% serial, -2.9% c3).
  c3 against serial +4.1% (0147: +2.7%). Against the 4070 alone (0133): c3 -1.0%, ser-cost -2.3%, c3-cost -3.9%,
  ser -4.9%. The same configs as 0147 moved -5.6% / +5.0% in thinking between nights: live pi sessions follow different
  trajectories (thinking 73 to 326 s), so differences below about 6% in thinking and 2-3% in tool calls are not
  findings. While writing, the R9700 is 96-98% busy, the 4070 22-35%.
- **Report 0147 (16 front layers at 32 and 16 GB, serial and c3, R9700 drafter; one start and one 10-minute pi
  session each):** pi effective 35/65: 32 GB serial 118.7, c3 120.8; 16 GB serial 107.5, c3 110.4. c3 against serial
  +1.8% (32 GB) / +2.7% (16 GB), inside one session's spread, at +30-40 W on the R9700 and +30 W on the 4070 while
  writing. The 16th front layer: nothing measurable at 16 GB (-1.3% / +1.0% against 0146). 16 GB against 32 GB: -9%
  effective, prompts -31% (4K) / -12% (32K). Utilisation while writing: R9700 81-91%, 4070 21-32%. The 32 GB 15-layer
  pi session is unusable (pi probed the machine). Against the 4070 alone (report 0133, another night, effective
  112.4): 1+1 32 GB about +6-7%, 16 GB about -2 to -4%.
- **Report 0146 (1+1 at 16 GB, one quick start and one 10-minute pi session each, report 0145's build):** against
  serial, c3 with the R9700 drafter: pi thinking 0.0%, tool calls +0.5%, effective +0.4%, GPU energy per token +19.7%;
  c3 with the 4070 drafter: thinking -9.9%, tool calls -1.2%, effective -3.7%, energy +21.9%, 4K / 16K prompts +6.7 /
  +3.7%. Average power serial / c3r / c3n: R9700 229 / 263 / 199 W, 4070 69 / 87 / 140 W. The pipeline gives no gain
  on agent work at 16 GB; its wrong guesses cost energy.
- **Report 0145 (`feat/pipelined-1plus1`, `012602f81`, `8a1ee942a`):** tokens: with the host's slots pinned
  (`STRATA_MIXED_PIN_HOST_SLOTS=1`) and the expert residents frozen (`--adapt-swaps 0`) all 18 probes within tolerance
  (serial and c3, 4070 drafter against R9700 drafter); with normal adaptive swaps 3 over. The gaps come from the cache's
  swap history, not from the drafter or the pipeline. The chain's 5.8 ms on the 4070: after a wrong guess it runs
  beside the new real window (4.2 ms overlap), not the doomed guess; row transfer is small (0.06-0.12 ms). Ordering
  and shortening the chain: no per-token gain, not kept. Three untraced starts each against serial (R9700 drafter):
  c3 with the 4070 drafter MTP 4 prompts +6.0 / +3.0 / +1.0% (apart), chat +2.7%, agent -9.9% (overlap); MTP 2 chat
  -2.7% (apart), agent -10.2%. Traced ms per token: serial 10.12, c3 MTP 4 10.64, MTP 2 10.68 (report 0143's c3 with
  the R9700 drafter: 9.88). Guesses right: 35% (MTP 4), 58% (MTP 2), at fewer tokens per window.
- **Report 0144 (`feat/pipelined-1plus1`, `2cdc19d04`, link protocol 5):** the MTP drafter on the 4070
  (`STRATA_MTP_STAGE0=1`), serial and c3; its state is cleared on park, restore and checkpoints. 4070 +1,032 MiB; the
  R9700 gains about 570 expert slots and its c3 verify graph drops from 15.9 to 15.0 ms. Chain at default priority on
  the front (vanilla's highest priority there: 11.54 against 9.81 ms per token). c3, three untraced starts each, 4070
  drafter against R9700 drafter: prompts 4K / 16K / 32K +9.9 / +3.5 / +6.0% (apart), chat 0.0%, agent +1.3%
  (overlap). The chain takes about 5.8 ms on the 4070 beside the front window (4.3 -> 6.7 ms); the R9700 waits 5.1 ms
  instead of 3.1. Tokens: 7 of 9 within tolerance per mode, gaps up to 4.47 nat, all between different slot layouts;
  the host ignores an explicit `--expert-cache` count, so no same-layout control yet.
- **Report 0143 (`feat/pipelined-1plus1`, `ac241337c`):** the front's pipelined commit waited for the 4070's window
  (its last ~1 ms); now queued behind it on the same stream: commit call 0.78-0.97 -> 0.05 ms. Three untraced starts
  each against serial: c3 chat -2.1% / agent +8.2%, forced miss -2.1% / -0.9%, prompts within 1%; no range apart.
  Traced per token: serial 10.47 ms, c3 9.88, forced miss 10.22. The R9700's graph still 1.2-1.4 ms longer than serial
  (the MTP chain beside it): M1. Tokens within tolerance against the same layout; against `--pipeline-windows 0` up to
  1.54 nat with forced misses (different slot counts). Unchecked: a race between the front's worker thread and the
  queued commit on one verifier (read as separate fields).
- **Report 0142 (M2, partial; branch `feat/pipelined-1plus1`, `9dfb39579`, not merged):** c2a stopped at startup
  (dense loader, a compulsory-miss cache for the empty stage); **c3 built**: the pipelined loop sends stage 0 straight
  to the front worker, one HIP stage with two verifiers, prompt chunks stay 16,384. Trace: all guessed windows on the
  4070, none on the R9700 before its verdict. Tokens: within tolerance against the same layout forced serial; against
  `--pipeline-windows 0` some agent turns 1.2-1.8 nat apart (different HIP slot counts, 5,947 against 5,856). Traced
  per token 9.8 ms against 11.0 serial (22.3 ms / 2.28 against 24.1 / 2.19); one untraced start no gain. Forced
  misses: agent decode -8.5% (three untraced starts each). Costs seen: the commit link call 0.78-0.97 ms (serial 0.09),
  the HIP graph 15.7-16.3 ms (serial 14.65; the MTP chain shares the card).
- **Report 0141:** 1,000 MiB more host room in 1+1 at 16 GB: +559 expert slots (6,506), decode unchanged (two starts
  each). `strata-split` built for 2x R9700 but its rule refuses this model (experts IQ2_XS / IQ2_XXS, unreadable for
  it; too big for two cards). **Architecture chosen (the Human User):** `.ai/FASTER_1PLUS1.md`, the 4070 as pipeline
  stage 0 with the drafter, the R9700 as stage 1; the all-cards split dropped.
- **Concept rewritten (2026-12-20):** `.ai/FASTER_1PLUS1.md` replaces `PIPELINE_1PLUS1.md`. The layer pipeline with
  guessing is shelved for decode; the drafter on the 4070 is small (its value: about 1 GB for the R9700's experts);
  the candidate for real parallelism is an expert split (both cards on every layer, as vanilla's `strata-split` on
  one make). Next: B's cheap check, reading `strata-split`, a CUDA-HIP sync probe, `--split-engine on` on the two
  R9700s.
- **Report 0140 (as 0139 with `--mtp-max-t 2`):** wrong guesses 39-50% of speculative windows (0139: 68-73%), but
  1.6-1.8 tokens per window (2.1-2.3). Pipelined against serial: chat / agent -10.9 / -9.9% (15 workers), +1.6 /
  -2.6% (4 workers). Serial per token: MTP 4 about 10.1 / 10.7 ms, MTP 2 11.2 / 11.1 ms (chat / agent). Drafter 1.15
  ms (MTP 4: 2.5-2.8). The R9700's 33 layers take 12.4-14.9 ms against about 10 ms fully resident (report 0075):
  the CPU misses are the largest single cost of the 16 GB host.
- **Report 0139 (step 0 with `--think`, one traced quick run each, 0100's pipelined layout):** the pipeline decoded;
  68-73% of the speculative windows were wrong guesses (vanilla's guess: the whole window accepted; with `mtp_max 4`
  and about 2.2 tokens per window that rarely holds). Pipelined against serial: chat / agent decode -12.6 / -11.2%
  (15 workers), -4.4 / -19.5% (4 workers); 16K / 32K prompts -40 / -52% (768-token chunks). Serial window 22.8-23.4
  ms (front 4.1-4.4, R9700 14.2-14.9, drafter 2.5-2.7). The concept's upper bound (+35%, every guess right) is far
  off; at about 30% right guesses the 1+1 pipeline's decode gain is small even with cheap wrong guesses.
- **Report 0138 (step 0, quick bench, traced; incomplete):** the pipelined runs decoded serially: the quick suite
  runs with thinking off, and the model card's instruct sampling (`presence_penalty 1.5`, `serve/server.py`
  MODEL_CARD_SAMPLING) makes vanilla decode serially. So every quick-bench decode number of a pipelined config so far
  was serial decode. Serial 1+1 window (traced, ms): front GPU 4.4-4.7, R9700 15.8-16.1, drafter 2.6-2.8 (on the
  R9700), commit 0.1, rest 1.6-2.5, total 24-25, 2.3-2.4 tokens per window. 0100's layout without speculation: prompt
  chunk 768 (16K / 32K prompts -39 / -50%), slots 1,024 + 4,774, chat / agent decode -11 / -13% (stage 0 0.8 ms, commit
  0.5 ms). Pipelined front main thread landed on CPU 15 (0093's rule beside the moved pool): fixed (`f97076ead`, sibling
  in both modes, not built).
- **Report 0137 (one quick run each, 15 against 4 CPU pool workers):** 4070 alone chat / agent decode 72.4 / 97.2
  -> 56.5 / 90.7 (-22.0% / -6.7%); 1+1 at 16 GB 85.9 / 93.0 -> 85.1 / 89.3 (-0.9% / -4.0%); prompts unchanged in both
  (GPU work). The 4070 alone depends more on the CPU (quick-suite hit rate 74% against 89%). `--pool-workers` reaches
  the front stage too (host options are passed on). Build of `verify.cpp`'s guarded window limit fine;
  `check_off_is_vanilla.py` 11 of 11.
- **Report 0136 (build of `f676d1edf`, one quick run each):** the default placement works: the front stage's main
  thread on CPU 16 and its pool on 17-31, the host on 0 and 1-15, without options. Quick bench matches 0135's hand
  placement (fl17 chat / agent decode 81.8 / 91.3 against 0134's 70.1 / 82.3). `check_off_is_vanilla.py` failed on six
  files: five were the upstream backports, one `verify.cpp`'s window-limit constant. Fixed after the report
  (`7357a3a45`): the check's reference includes the cherry-picked backports, and each window-limit use has a guarded
  vanilla `#else`; 11 of 11. `verify.cpp` change not built yet.
- **Report 0135 (short check, one quick run and one 10-minute pi session each):** confirmed that in serial 1+1 both
  processes put their main thread on CPU 0 and their pool on CPUs 1-15. With the front stage on the SMT siblings
  (`--front-arg --host-core sibling`, `--front-arg --pool-cores 17-31`): fl17 pi effective 100.4 against 82.6
  (+21.5%, above 0134's range), fl15 105.8 against 103.8 (+1.9%, just above). One session each: a strong lead for
  fl17, not a benchmark. The 0093 placement fix covers only the pipelined mode's main thread. Development iterations
  now use the quick bench; agent runs only on the Human User's request (`PROJECT.md`, merged).
- **Report 0134 (1+1 at 16 GB, host reserve 16550 = the 4070's 300 MiB rule, 15 / 16 / 17 front layers, three pi
  sessions each):** the host kept 4,096 resident KV in all three; the ~450 MiB went to expert slots (5,947 against
  5,692). Front slots 7,680 / 8,192 / 8,489 (16 layers: all experts; 17: not all). pi effective: fl15 103.8, fl16
  102.6 (overlap), fl17 82.6 (-20%, apart); prompt 32K-128K fl17 +4 to +7%. Keep 15 (setup's value). CPU package
  about 95 W throughout (16 threads at 100%); GPU+CPU about 4.3-4.5 J/token. Merged: `.ai/PIPELINE_1PLUS1.md` (now `.ai/FASTER_1PLUS1.md`; concept:
  front stage as pipeline stage 0 with the drafter), the 16 GB reserve rule in the fair configs, the watchdog at 40% /
  10 s in `PROJECT.md`.
- **Report 0133 (partial; the memory-pressure watchdog stopped the third `nv-fair` start, PSI full 35.65%; third round
  and the 16 / 17 front-layer runs not run):** prompt bench, 1+1 at 16 GB against the 4070 alone with identical
  speculation: +139% at 4K, +21% at 16K, +44 to +45% at 32K-128K (ranges apart); chat / agent decode -4.6 / -7.1%
  (overlap). pi (two sessions each, one 1+1 session ended after 31 s): 1+1-16GB about -12% against `nv-fair`
  (112.4 effective); its resident KV falls to 4,096 against 32,768. maxperf lookup: lt0 140.7, lt8 137.2 (-2.5%),
  lt12 138.1 (-1.8%; the host clamps 12 to 8 on a layer split): no gain, keep maxperf without it. Energy (whole run,
  GPUs only): `nv-fair` 2.2 J/token, 1+1-16GB 3.6, maxperf 4.3-4.4. The second R9700 runs hotter (junction 87-91 C
  average, peaks 104-105, fan to 80%) and draws more power than the first; busy clock 1-2% lower on average, one dip to
  641 MHz. `system_probe.py report` found no generated tokens in this run's phase history (to fix); no CPU RAPL.
- **Report 0132 (log analysis, 0128-0131 plus the Human User's own logs, 14,584 restores, 50 non-finite events):**
  the daily maxperf event found (November 0093 build, checkpoint restore of 106,783, bad at 107,233); the same replay
  failed at the same position in two runs and finished in 14. 46 of the 50 events came from November builds, most of
  them HIP-only and vanilla (31 from one R9700 debug build); 10 had no restore in that request. Nothing in the logs
  (length, parked count, age, other conversations, pauses, K/V reuse, drops, evictions, front lines) separates the
  restores before an event from the clean ones. 44 of 47 prompt-window events were detected five tokens before the
  prompt end (probably the first window whose logits are checked; not verified in the code): a detection point, not a
  cause. Not specific to the
  mixed split's front stage; the logs cannot say more.
- **Report 0131 (maxperf, three pi agents served in turns, 30 min, old engines against the three checkpoint
  backports, `STRATA_WINDOW_WAIT_MS=120000`):** all 12 agents ran to the limit, no error or aborted reply. Non-finite
  events: old 0 of 270 restores, new 3 of 271, all in `new-1`, all after **live** restores (none after the 21
  checkpoint restores per version), two of them within two tokens of the restore point; each was recovered by the
  full-prompt retry. 0 against 3 is not a difference (Fisher p = 0.25): the backports neither fixed this class of event
  nor are shown to cause it. Three agents in turns reproduce it, as the Human User observed. `system_probe.py`
  (`--sysprobe`: CPU, RAM, process PSS, per-card power, utilisation, junction temperature, clocks, fan) merged.
- **Report 0130 (1+2-stage0, `STRATA_WINDOW_WAIT_MS=120000`, 4 pi sessions with the probe):** all four reached
  15 minutes, no window failure; arena-2 survived a 37.5 s pause (0129 failed after 34.2 s with the 20 s limit), but no
  log shows a window waiting over 20 s, so not a proof. KFD paused time arena 91 / 136 s against mmap 24 / 42 s,
  largest jump 12.6 / 37.3 against 6.0 / 3.0 s; tool-call rates equal, thinking arena 98 / 104 against mmap 92 / 97.
  The vision helper paused too (18 s per arena run). v0.2.34 has checkpoint fixes on the park/restore path, among them
  #5848 (per-stage checkpoints of a layer split keep their device tag) and #6075 (async staging buffer ownership); not
  shown to be the cause of the Human User's non-finite event. The Human User: non-finite errors came more often with
  two pi instances served in turns (park and restore).
- **Report 0129 (three 15-minute pi sessions each):** 2x R9700 serial against 0128's pipelined: thinking -3.0%, tool
  calls -13.3% (vanilla's pipelined default is right; report 0128 ran pipelined); maxperf with `GPU_MAX_HW_QUEUES=2`:
  +1.1%, no measurable difference in 15-minute sessions; setup's 1+2 with `STRATA_MTP_STAGE0=0`: thinking +6.0%
  (ranges apart), tool calls +1.4%, effective +3.4%. Two of four `1+2-stage0` sessions ended early with `verify: the
  window never finished` after driver pauses of 17.6 and 34.2 s (the host's window limit is 20 s); pi exited 0 both
  times.
- **Fair configs for the 4070 alone against 1+1 at 16 GB:** `.ai/runs/fair-4070-vs-1plus1-16gb.md` (vision helper
  placement still open).
- **Report 0128 (the night run, 21 pi sessions of 15 min, medians of 3):** thinking / tool-call tok/s: nv 90.5 / 121.2,
  r9700 88.1 / 122.5, 2xr9700 86.6 / 139.1, 1+1 94.2 / 132.6, 1+2 96.3 / 148.3, 1+1-16GB 85.0 / 117.6, maxperf 107.1 /
  157.0. 1+1 against r9700 +6.9% (ranges overlap) / +8.2% (apart); with a fixed 35/65 mix +7.7%: below the 10% bar.
  1+2 against 2xr9700 +8.7%, maxperf against setup's 1+2 +8.2% (speculation options and drafter placement together:
  setup's 1+2 ran without `STRATA_MTP_STAGE0=0`), maxperf against r9700 +25%. Effective spec: nv 12, other setup
  variants 6, maxperf 5. 16 GB: resident KV fell to 4,096. No read of 16K+ new tokens. THP off in all runs (the
  agent's precaution after an oomd kill at the start).
- **Setup writes `STRATA_MTP_STAGE0=0` for MixedGPU configs with two or more AMD cards pipelined** (report 0095).
- **Report 0127 (arena fix built: each process registers only its own layers, 15 / 33 ranges):** counted KFD pause,
  1+1, old engines against new: 32 GB 5.2 / 21.1 s and 56.1 / 28.1 s, simulated 16 GB 95.7 / 18.9 s; the largest
  single jump 3.3 / 4.0, 10.5 / 2.8 and 31.3 / 2.0 s. With report 0122 (whole arena 131 / 90 / 73 s, jumps up to
  54 s): the old registration ranges from 5 to 131 s, the new one stayed at 19-28 s with no jump above 4 s. Not a
  proof (few runs, large spread), pauses remain at about HIP-only's level. Speed the same within noise (16 GB 128K
  -1.3%). The holes outside a process's own layers are mlock'ed as vanilla's ByNeed path does, which fails at the
  7.6 GB memlock limit (`mlock failed (raise ulimit -l)` in the log).
- **pi-sysgpu prompt** (the Human User, 2026-12-18): after Phase A the agent continues with Phase B, the tests and
  the checklist until stopped, so every session runs its full time.
- **Report 0126 (pi agent test, 2x R9700, one session each):** 0.2.15 thinking 82.6 / tool calls 135.9 tok/s,
  v0.2.34 90.9 / 136.2 (+10.0% / +0.2%); different trajectories and draft heads (106,299 against 50,150 tokens), so
  not a controlled release-only effect. MTP accepted 70.9% / 64.3%. Both engines: `spec 6`, `mtp_max 4`. With report
  0125: v0.2.34 is nowhere slower than 0.2.15. For comparison, the Human User's own 1+2 config (`--spec 5
  --mtp-max-t 2`) wrote 113 / 167 in his session of 2026-11-25.
- **Report 0125 (vanilla v0.2.34 against 0.2.15, 2x R9700, one quick check each):** prompt 4K / 16K -1.2 / -1.3%
  (ranges overlap), 32K / 64K / 128K +7.5 / +4.1 / +3.1% (ranges apart); decode ranges overlap (chat +14%, agent
  +1.6% by median). 0.2.16's 15-20% prompt regression is not there in 0.2.34. Both MTP, but 0.2.34's draft head
  covers 50,150 tokens against 106,299, so decode is not fully comparable; 0.2.34 had no hipBLASLt tuning table for
  this ROCm. Setup chose the same chunks, split, arena and `--spec 4 --spec-min-p 0.5` for both. Open: whether to
  rebase (the Human User decides).
- **Handoff 0124 (cancelled by the Human User before it started; 0128 covers it):** the Human User's daily config (`iq3_xxs-mixed.example.json`, 1+2) wrote thinking 113 and tool
  calls 167 tok/s in his own session (2026-11-25), about 30% above report 0123's R9700 alone. Likely cause: its
  speculation options (`--spec 5 --mtp-max-t 2 --spec-min-p 0.5 --mtp-window 16384`), which setup's configs lack.
  Two pi sessions each of: his config, setup's 1+2, the R9700 and 1+1 with those options.
- **Report 0123 (three 15-minute pi sessions of the sysgpu task, R9700 alone):** decode per phase is repeatable:
  thinking 89.6 / 88.9 / 89.6 tok/s (0.8% apart), tool calls 120.1 / 123.2 / 120.7 (2.6% apart); within a run the
  segments' middle half spans about ±6%. MTP accepted 74-76% of drafts. No stalls in generating phases. Reading: no
  request read 16K or more new tokens (largest 11.6K; prompts reached 123-133K, the rest from the cache); most
  requests read under 1K new tokens at about 175 tok/s. So a live pi session per configuration is a usable agent
  benchmark for decode; it says little about long prompts (the quick bench's `--long` covers those). pi was started
  with `--provider strata --model qwen3.8-flash-next-iq3_xxs --no-extensions --no-session` (the copied settings
  name a cloud model). Next: 0124 (below); 0125 (vanilla v0.2.34); the front stage's arena registration fix.
- **Workflow 1.8 and a shorter `PROJECT.md`** (the Human User, 2026-12-18): restrictions removed rather than clauses
  added.
- **Report 0122 (pauses, targeted, no system setting):** the CUDA front pinning at most 1 GiB of the shared arena
  instead of all of it: counted KFD pause 130.9 / 90.1 / 72.8 s (whole arena pinned) against 7.9 / 6.0 / 27.4 s
  (capped), three alternating pairs, 1+1 at 32 GB; longest logged pause 15.1 s against 1.5 s. Prompt and decode
  medians the same within noise in every pair (4K-128K), so the front does not need the whole arena pinned at 32 GB.
  With the whole arena pinned by the front, the host's own whole-arena registration failed twice (48 slices). Failed
  migrations were also in 17 of 22 HIP-only pause intervals of report 0120 (Chat AI's guess that HIP-only pauses
  only on successful moves was wrong). Pauses remain at about HIP-only's level. **Fix candidate:** the front registers
  only its own layers' part of the arena (engine, `STRATA_MIXED_SPLIT`); to be measured at 16 and 32 GB, speed and
  pauses.
- **Report 0121 (agent-session trial, one start each):** the runner works end to end (server, session, cooperative stop,
  after-run check). `--scaled` (52 requests, one compaction): R9700 110.6 s, 1+1 104.9 s; median prompt 1,270 / 1,368
  tok/s, decode 99.3 / 106.9. Identical requests, but greedy replies differed in length on 45 of 52 requests, so wall
  time is no fair comparison: `agent_table.py` now adds "session time for the same work" (each request charged the
  mean generated length at its own decode rate). 1+1 capped at 40 requests at full context: last prompt 66,571
  tokens, 138.9 s, no compaction reached, so the length of a full cycle is still unknown. 1+1 paused 8.1 s and
  13.8 s during requests (the arena; see report 0120). Fixed since: `bench_set.py` saves the engine's `/metrics`
  record (`engine.json`, the drafter) and accepts `--bench "--scaled"`.
- **Overnight plan:** each config one full cycle (`--compactions 1`), bounded by the driver's 90-minute cycle guard,
  so four configs fit a night whatever a cycle's length; order alternated.
- **Report 0120 (GPU pauses, no fix yet):** page migration moved in 88% of the sampled seconds with a KFD eviction
  increase and in 2% of the others (`pgmigrate_*`; compaction scans 56% / 1%; swap-out 25% / 0.6%); THP counters never
  moved, and THP off per process did not help (145 s and 158 s of counted pause). Totals over all processes: 1+2 with
  the shared arena 17 s and 163 s, with `--mmap-experts` 1.2 s and 4.7 s, 2x R9700 HIP-only 28 s and 36 s (jumps of
  17-19 s). Lead: the kernel moves pages of the registered (not locked) arena, mostly in compaction; the arena's 41 GB
  on 60.5 GB of RAM raises the pressure. Candidates: `vm.compaction_proactiveness=0` (root, the Human User), arena on
  reserved huge pages, a locked arena with `vm.compact_unevictable_allowed=0`. Prompt and decode medians as before.
- **Main line's bar lowered to 10%** (Human User, after report 0119; `.ai/PROJECT.md`).
- **Report 0119 (server's shared arena in every mixed run; one start each):** 1+1 against the R9700 alone, prompt
  4K/16K/32K/64K/128K: 16 GB, 15 layers +10 / -6 / +13 / +13 / +11%, 18 layers +14 / -8 / +16 / +16 / +13%; 32 GB,
  15 layers +19 / -5 / +16 / +16 / +14%, 18 layers +22 / -8 / +19 / +17 / +14%. Decode: no measurable difference (18
  and 20 layers lower by median). 20 layers slower everywhere. 16K is the dip with 16K chunks (one chunk, no overlap);
  8K chunks there +11% at 32 GB. **Below the 20% threshold; the best values (15-19%) are the borderline the Human User
  decides.** 1+2 against 2x R9700: prompt -5 to -16%, decode +6 to +9% (overlapping). Driver pauses grew in the mixed
  runs (1+2: 5.8, 11.7, 17.0 s during requests; 32 GB 1+1: 5-8 s), with `restore_userptr_worker` CPU-hog warnings
  also in HIP-only runs; one engine registers the shared arena in 48 slices.
- **Report 0118 (one start each; quick check, MTP):**
  - **The shared expert arena (memfd) fixes 1+1 at 16 GB:** against `--mmap-experts` +17 to +45% prompt. With
    `--prefill auto` too, 1+1 against the R9700 alone at 16 GB: +15 / -5 / +15 / +14 / +12.5% (4K-128K), decode no
    measurable difference. At 32 GB (arena, `auto:8192`): +18 / +12 / +10 / +15 / +13%. 32 GB with `auto` not run.
  - **Vanilla's control at 16 GB:** two R9700s serial +23 to +45% over one, pipelined +7 to +41%: serial windows are
    as fast or faster; agent decode serial 88 against pipelined 82. Decode-window overlap is not where the two-card
    gain comes from here; memory (twice the expert slots, 32K resident K/V) and prompt-chunk pipelining are.
  - Setup today: MixedGPU gets `--mmap-experts` and, with one AMD card, `auto:8192`: both lose. Next on the main line:
    the server makes the shared memfd arena for a mixed config (as vanilla's `serve/replicas.py`), and `--prefill
    auto` for one AMD card; then 1+1 at 32 GB with `auto`, and front-layer tuning.
  - Stalls: the 16 GB R9700-alone run had a 27 s driver pause and an engine self-abort (60 s no-progress watchdog
    while parking; exit -6); `restore_userptr_worker` and other CPU-hog warnings. One 1+2 engine could not register
    the whole shared arena (48 slices pinned instead).
- **Report 0116 (one start per configuration):**
  - **16 GB simulation** (`--vram-reserve-mib 17000` on the AMD host; the server cut the resident K/V to 4,096):
    NVIDIA + R9700 is 17-27% *slower* at prompts than the R9700 alone (ranges apart), decode no measurable
    difference. At 32 GB (report 0110) it was 5-12% faster. Cause not measured.
  - **Standard protocol** (thinking on, temp 1): 1+2 against 2x R9700: prompt 4K/16K -11/-6%, short decode +10%
    (115.9 vs 105.1); 1+2 failed sanity T2 (no tool call; one sample at temp 1). 1+1 against 1x R9700: prompt +5%,
    decode about equal.
  - **The R9700-alone standard run:** a 120 s driver pause, then the server's silence watchdog SIGKILLed the engine
    (300 s without output) and the first restart failed (`... failed for output_hc_down.weight`); the second worked.
    Benchmark copies now set `"engine_silence_s": 0` (`bench_set.py`, `park_stress.py`): no force-kill by the server.
- **Report 0115: SDMA=0 costs about 1% of prompt speed** on 2x R9700 (4K-128K, -0.5 to -1.4%; ranges apart except
  16K), decode no measurable difference. Vanilla's comment (10-24%) does not hold here. **The first rule stays; the
  SDMA question is closed** (the Human User's criterion, 2026-12-18).
- **Report 0114 (the SDMA test, NVIDIA + 2x R9700, 2026-12-17/18 overnight):** five 60-minute rounds, about 2,400
  park/restore switches each at 150-240K tokens; three with SDMA on (about 7,100 restores), two controls. All after-run
  checks normal; no kernel errors, no non-finite logits, no GPU pauses; one `kfd_process_wq_release` CPU-hog warning
  (SDMA on, round 2). Swap peaked at 0.9-1.8 GiB, far below the crash's ~8 GiB, so the crash conditions were not
  reached: SDMA on is not shown safe; the first rule stays. 14-15 HTTP 400s per round (conversation A over 262K: the
  trim used a character estimate; fixed to use the server's count).
- **Handoffs 0111-0112** (closed): the SDMA test's first tries; 0112's first round: 120 of 120 switches restored at
  150-220K, SDMA off, no symptoms. **Handoff 0114** (0113 again; 0113 stopped on PROJECT's no-`nohup` rule, now with an exception): the set as one detached process (`park_rounds.py`). Earlier: does the current code still need `HSA_ENABLE_SDMA=0`? `park_stress.py`, a control and three
  SDMA-on rounds (one-time exception in `.ai/PROJECT.md`). Earlier: the five benchmarks with 0109's configs. Earlier: publishable benchmarks of five card combinations with setup's configs, all MTP, `bench.sh --runs 5
  --long 64k,128k`; the first runs of the MixedGPU HIP engine without MMQ (setup since `cfcbe1303`).
- **Open:** does the mixed split run with DFlash2? A fair comparison needs the drafter named on both sides
  (vanilla's Auto = DFlash2; MixedGPU so far MTP).
- `chunk_sweep.py` refuses 64K+ variants without `--kv-resident` (`--allow-resident-kv` to run them); `exe: PATH`
  per variant. `tools/strata_bench.py --long SIZES` (64k,128k,256k; the whole context = the largest prompt that fits).
- **Next (Human User, 2026-12-17):** (1) an R9700 limited to 16 GB (`--vram-reserve-mib` ~16,900) alone vs with the
  NVIDIA card: the case where the extra VRAM should matter; (2) one synthetic agent session
  (`agent_session.py --context 131072 --compactions 1`) to measure its duration before a MixedGPU-vs-vanilla comparison
  on long contexts; (3) a preview 2 with the checkpoint fix, `auto:8192` for one AMD card and the 300 MiB front reserve.
- **Preview 2 candidate:** the checkpoint fix (prompts longer than one chunk on one AMD card) and `auto:8192`.
- **Setup since the release:** one-AMD default `--pipeline-windows 0` set again when the AMD card count changes;
  answer 4 (NVIDIA + one AMD card); the benchmark report's layout summary and PCIe links.
- **Two agents on one slot (`parallel: 1`):** non-finite logits after conversation switches; the restore path is the
  suspect (`.ai/HARDENING.md`: host-to-GPU restore copies still read pageable memory). Found and fixed on 2027-01-02, report 0204.

## The second route (any order, any mix): see `.ai/PROJECT.md`. Waits for the main line's 1+1 results.

## Backlog: after the first release (Human User, 2026-12-10)

- **Offer our bug fixes to upstream Strata (the Human User, 2027-01-02: "let's not forget").** Nothing is posted without his word. Each as its own small issue or pull request, tested on upstream's current version first (0.2.49 on 2027-01-02; the code was read at 0.2.48 for 1 to 3 and at 0.2.44 for 4 and 5), after a search for duplicates:
  1. **One time limit for all GPU waits on AMD:** nine places in `verify.cpp` still give up after 20 seconds; the AMD driver can pause a card for longer (reports 0129, 0130; our `fb45a859a`).
  2. **The automatic conversation cache up to 16 GiB instead of 8:** three agents on two R9700s completed 63 steps instead of 26 with 12 GiB (reports 0172, 0175; our `22bdb5755`). It changes a default: ask in an issue first.
  3. **The first copy on AMD needs 148 MiB,** the check before it asks for 64 (reports 0070, 0071).
  4. **Ctrl+C during `setup.sh` kills the server after 0.25 s,** in the middle of its stop: `subprocess.call` in `setup.py` (report 0198; our `run_server`).
  5. **The swap copy (report 0204) is already fixed upstream** (#10402). One gap is left: if the page-locked buffer cannot be had, `copy_nonblocking` goes back to the direct copy, without a message. Worth telling them with our numbers: that copy damaged data without an error, also with SDMA off.
- **Compare with llama.cpp (the Human User, 2026-12-31).** It can split a model across CUDA and HIP cards too, and readers will ask. Not planned in detail yet. To settle first: does llama.cpp run Qwen3.8-Flash-Next at a comparable quantization; which of its backends (CUDA with HIP, or Vulkan for both); the same prompts, context and answer length; drafting on in both or off in both. The quick test without MTP proposed for handoff 0188 would be its counterpart.
1. **Overlapping decode for one NVIDIA + one AMD card that really pays** (`.ai/design/overlap-1plus1.md`):
   - **c3:** the front stage as a pipeline stage of its own, the AMD card one stage (no split on one card); a change to
     vanilla's pipelined loop, which needs the Human User's agreement to the contract change;
   - **option A** of report 0095 (`.ai/design/drafter-placement.md`): the MTP drafter on the NVIDIA card, about
     1,500-2,500 lines, link protocol 5, the drafter's state across processes. Vanilla's own rule: a two-stage pipeline
     pays off only with the drafter on the first stage's card.
2. **More than one NVIDIA card** (`.ai/design/cuda-side-split.md`), together with 1: the NVIDIA side becomes a real
   pipeline stage there too.

## Fresh-clone run-through (Human User, 2026-12-10, commit 33baffaec)

Setup from a fresh clone with the existing data folder and the model-folder question, then `./bench.sh`:
- **1 NVIDIA + 2 AMD:** config `"gpu": [0, 1]`, `layer_split auto`, `--pipeline-windows 2`; starts, serves, ends cleanly.
  Suite at setup's own options (`--spec 4`, not the tuned config): decode 99.2 short / 100.7 agent tok/s, prompt
  2,556 (4K) / 3,870 (16K) tok/s.
- **1 NVIDIA + 1 AMD (`--gpu 0`):** config `"gpu": 0`, no layer split, `--pipeline-windows 0`; one AMD stage, 32,768
  prompt rows; starts, serves, ends cleanly. Decode 98.7 short / 106.2 agent tok/s, prompt 2,256 / 2,791 tok/s.
- No GPU fault lines in the kernel log. Short-chat decode ranges are wide (one run of 32.8 tok/s in the 1+1 suite).
- Collector fixes from these reports: the newest server start only, hit rates summarised, the NVIDIA link at its
  maximum generation (an idle card reads gen1), the AMD link through the card's own switch (the slot's x8, not x16),
  the in-kernel amdgpu as the driver, kernel lines limited to faults and warnings, setup's installed vision helper
  accepted by the launch check.

