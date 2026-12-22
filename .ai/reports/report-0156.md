# Report 0156

**Status: Paused for Human User analysis; incomplete.** The Human User authorized the otherwise read-only archive for this turn: “i authorize you to use the path and write”. The User then directed that the second recording not start until they had analyzed the first.

The first usable attempt stalled during pi's `bash` tool call `call_fcb22006fe7d43cbbdd51b54`: it launched four background GitHub dependency clones with individual 120–240 second timeouts, then ran a bare `wait`. At inspection, no clone was visible, but the sandbox wrapper's two background `socat` proxy processes were still alive in the same shell; the bare `wait` is therefore the likely cause of the indefinite wait. The call had no completion event in pi's log. The 4070 was idle while the tool was pending. At the User's direction the run was stopped cooperatively after 14.9 minutes; the after-run check was normal, and no started GPU process remained. This is not a valid 30-minute benchmark. Evidence: `out/handoff-0156/pi-a3/` and its private recording in the archive; no recording is entered as a benchmark asset.

Two earlier startup attempts failed: a missing results directory and the transient service's missing pi executable on PATH. The results directory bug is corrected in `bench_set.py`; unexpected exceptions now also flow through its after-run check. The interrupted startup's check was completed manually and was normal. The service now receives PATH. All `pi-agent` copies from this turn were deleted.

No second recording, slices, or replay has been started. Handoff 0155 remains waiting. The model's shell command or sandbox interaction needs attention before another recording can be useful; the precise cause is inferred from the live process tree, not reproduced independently.

The Human User stated that `pi-sandbox` and `pi-ssh-remote-autocomplete-fix` cannot be loaded together and directed: “disable pi-ssh-remote-autocomplete-fix”. The 0156 runner removes that package from each freshly copied agent's settings, retaining `pi-sandbox` and leaving the Human User's settings unchanged.

## First retry, awaiting User review

The retry completed its 30-minute session (31.5 minutes including startup and shutdown); after-run check normal, no GPU processes left, `pi-agent` copy deleted. No second recording or replay was started. It remained active: 115 requests, 155 tool calls (63 write, 48 bash, 36 edit, 4 read, 2 web search, 1 fetch content, 1 get search content); 59 distinct write/edit paths and 7 build/test-related bash calls. The agent read `architecture.md`. These counts do not establish that the build or tests succeeded.

**It fails the handoff's prompt criterion:** the actual system prompt contains this repository's path in the copied global `AGENTS.md` and skill paths, because the copied `pi-agent` itself was placed under `out/` within the repository. This is the global agent instructions, not evidence that the repository's own `AGENTS.md` was loaded. The session-specific path also threatens identical system-prompt hashes across runs. Therefore this is not accepted as a benchmark recording and has not been added to the data manifest; it remains in the authorized archive for inspection. Its file is 59,752,744 bytes, SHA-256 `7ae55183031ff98bd7641298b8cdd67d8f1b0e9ba8c65e2bafe4233b24b19539`. The system prompt SHA-256 is `c2afbe05c0bacd6cc9da3843a67301b5dc4d6dcea61aabb708e3ea1df71f9651`.

The 114 completed requests recorded 82,167 new and 14,883,886 cached prompt tokens, 176,936 generated tokens, median/max prompt context 130,146/238,913 tokens, and server decode 108.5 tok/s. Thinking was medium, budget 8,192; 13 tools were offered. Phase samples: 58,688 thinking tokens, 112,213 tool-call tokens and no meaningful answer phase. Average 4070 power/utilisation over the whole run was 188.5 W/95.4%; peak swap 529 MiB. No non-finite, GPU pause or hogged-CPU lines were found in the engine log. The early/middle/late provisional slices (`--start`, `--limit`) are (0,38), (38,33), (76,31), respectively 9.5, 10.0, 9.6 recorded minutes.

Compared with session-0151: the same first user-message hash and medium thinking, but 13 versus 4 offered tools, 115 versus 49 requests, and a 14,450 versus 11,337 character system prompt; durations differ (30 versus 10 minutes), so raw counts are not directly comparable. Summaries and probes: `out/handoff-0156/settings.txt`, `phases.md`, `system.md`, and `pi-a4/`. Before another attempt, the copied agent path needs to be outside the repository and stable across fresh runs; the User asked to review this recording before a second one.

## Continuation (Human User: merge `chat/pi-stable-paths`, continue from task 0)

**Setup.** Fast-forward merge of `chat/pi-stable-paths` (`6a29d6a4f`) done. No leftovers at the fixed paths (the old `results-*-work` folders under `~/tmp/strata-pi-work` are untouched; they are not at `work` or `pi-agent`). The first retry's recording (`session-20261222T112247Z`) stays set aside and is not in `.ai/DATA.md`.

**Packages.** `pi list` on the filtered copy showed exactly the 11 expected sources, all from real folders (10 npm packages plus `~/workspace/pi-context-prune`); `pi-ssh-remote-autocomplete-fix` absent. The copy was deleted.

**Pre-check (2 min, recorded to a temporary folder, deleted).** 16 requests, no `pi.err` output, 14 tools offered (`read, bash, edit, write, web_search, source_check, fetch_content, get_search_content, doc_to_md, fetch, context_tree_query, markdown_to_pdf, codex_search, codemode`). System-prompt paths: only `~/tmp/strata-pi-work/work`, `~/tmp/strata-pi-work/pi-agent/{AGENTS.md,skills/...}`, `~/.agents/skills/hf-cli`, and pi's installation docs; **none under this repository**. The prompt does carry the Human User's own global `AGENTS.md` (expected). The tool list has `context_tree_query` now (14 vs 13 in the set-aside retry): the local `pi-context-prune` path resolves since the merge.

**Recording `session-0156a`** (`out/handoff-0156/pi-b/`; archive file listed in `.ai/DATA.md`). 31.4 min total, after-run check normal, nothing left running, no GPU pauses, non-finite or hogged-CPU lines, empty kernel excerpt.
- Same system prompt as the pre-check (SHA-256 `f2aef3d9468be025...`, 14,586 characters, no repository path, project folder `~/tmp/strata-pi-work/work`); first user message hash `718b31a3b998` (same as `session-0151`). Thinking: medium, budget 8,192; settings otherwise as `session-0151`.
- 108 requests (107 with usage): new prompt tokens 94,975, cached 15,241,338, generated 163,355. Context per request: median 153,087, largest 229,239. Decode while recording 103.5 tok/s. Chunks: reasoning 69,369, content 205, tool calls 70,646. Sampled phases: thinking 87.7 tok/s, tool-call writing 120.4 tok/s.
- Tool calls (133): write 48, bash 40, edit 36, read 8, fetch_content 2, get_search_content 2, codex_search 1, web_search 1. 45 distinct files written or edited; 9 bash calls with build/test commands (outcome not checked); tool errors: 9 bash, 5 edit. The agent worked on the project, no stall.
- 4070 average 183.2 W, 92.3% utilisation; GPU energy 390.7 kJ; swap peak 313 MiB. The 2 R9700s idle.
- Versus the set-aside retry: 14 vs 13 tools, system prompt 14,586 vs 14,450 characters (that one carried this repository's paths), 108 vs 115 requests, decode 103.5 vs 108.5 tok/s. Versus `session-0151` (10 min, 4 tools, no extensions): longer, more tools, larger prompt.

**Slices** (request index `--start`, `--limit`): early 0 / 27 (9.6 min), middle 35 / 30 (9.9 min), late 66 / 42 (7.9 min, to the end; the recording has no later 10 minutes).

**Not done, awaiting the Human User's review of the first recording (as asked earlier):** recordings `-b` and `-c`, their slices, and the check replay (task 4). Phase and system summaries: `out/handoff-0156/phases-b.md`, `system-b.md`. Runner: `.ai/runs/0156-runner.py` (`PI_MINUTES`/`PI_RECORD` for the pre-check).

## Second and third recordings, check replay (Human User: continue with the second and third recordings, their slices and task 4)

**Budget override:** the handoff's 115 GPU minutes were mostly used before these runs (about 81 minutes: the stalled 14.9, retry 31.5, pre-check 3.4, `session-0156a` 31.4). On the Human User's explicit instruction the remaining runs went ahead: two recordings of 31.4 min each and a 7.4-min replay. Total GPU time of the turn is about 160 minutes.

All three accepted recordings (`session-0156a/b/c`) pass task 2: same 14 tools, same system prompt (SHA-256 `f2aef3d9468be025...`, 14,586 characters, byte-identical, so no date line differs), no repository path, project folder `~/tmp/strata-pi-work/work`, same first user message (`718b31a3b998`), medium thinking, budget 8,192. Each: after-run check normal, empty kernel excerpt, no GPU pauses, non-finite or hogged-CPU lines, nothing left running, `pi-agent` copy deleted by the tool.

| | `0156a` | `0156b` | `0156c` |
|---|---:|---:|---:|
| Requests | 108 | 183 | 133 |
| New prompt tokens | 94,975 | 109,157 | 81,684 |
| Cached prompt tokens | 15,241,338 | 25,891,256 | 19,078,411 |
| Generated tokens | 163,355 | 170,861 | 175,376 |
| Chunks reasoning / content / tool calls | 69,369 / 205 / 70,646 | 48,665 / 161 / 98,873 | 61,065 / 13 / 83,083 |
| Context median / largest | 153,087 / 229,239 | 145,953 / 241,180 | 153,328 / 238,591 |
| Decode while recording (tok/s) | 103.5 | 107.8 | 107.7 |
| Sampled thinking / tool-call tok/s | 87.7 / 120.4 | 86.8 / 120.4 | 89.8 / 121.2 |
| Tool calls: write / edit / bash / read / other | 48 / 36 / 40 / 8 / 6 | 65 / 42 / 71 / 4 / 0 | 59 / 63 / 44 / 6 / 0 |
| Distinct files written or edited | 45 | 64 | 56 |
| Build/test bash calls (outcome unchecked) | 9 | 17 | 8 |
| Tool errors | 14 | 10 | 15 |
| 4070 avg W / utilisation % | 183.2 / 92.3 | 186.7 / 96.1 | 189.9 / 96.3 |
| Swap peak MiB | 313 | 309 | 295 |

How they differ: all do the same task; request counts range 108-183 (tool-call mix and answer length vary with the sampling), generated tokens are within 7%, decode rates within 4%. `0156a` ran 4-5% slower in decode and used web tools (fetch, search: 6 calls); the other two used none. Versus `session-0151` (10 min, 4 tools, `--no-extensions`): 10-15x the cached tokens and 14 tools, with the same task and thinking setting. Summaries in `out/handoff-0156/{phases,system}-{b,c,d}.md` (run folders `pi-b`, `pi-c`, `pi-d`; the letters are the runs, not the sessions).

**Slices** (request index `--start`, `--limit`, recorded minutes): `0156a` 0/27 (9.6), 35/30 (9.9), 66/42 (7.9, to the end); `0156b` 0/54 (9.9), 60/59 (9.9), 110/73 (9.9, to the end); `0156c` 0/41 (9.8), 45/34 (9.8), 75/56 (10.0). The late slices overlap the middle ones by 4-9 requests. `0156c`'s late slice stops 2 requests before the end, since the last 10 minutes would start inside the slice before.

**Check replay** (early slice of `0156a`, `--limit 27`, on `nv`, 4070 alone, MTP): 27 of 27 requests replayed, 0 errors, **0 prompt mismatches**; decode 113.66 tok/s (engine), prompt 788.9 tok/s (92,512 new tokens in 117.3 s), draft acceptance 78.2%, 418 s wall; 4070 144.3 W average / 80.3% utilisation; no pauses or non-finite events; swap peak 291 MiB. One run, a check only.

Criteria met: three recordings that pass task 2, slices in `.ai/DATA.md`, check replay done.
