# Handoff 0172

## Tier
1

## Objective
Three agents at once on one server (the Human User, 2026-12-23: "replaying three recording[s] at the same time to simulate multi client
workload"): how much work each setup gets done, how long a client waits, and whether three long conversations are kept and restored.

**First rule: `HSA_ENABLE_SDMA=0` in every GPU run.**

**Ready; starts on the Human User's word.** Report 0171 gave what it needs: the builds, the configs, and a clean parking check on 1+2. The read ahead past
checkpoints stays off (`STRATA_MIXED_CKPT_AHEAD=0` is in report 0171's replay configs; the build has it on by default, so check that it is there in `12` and `11`).

## Context
- `"parallel": 1`: the server answers one request at a time, so the three clients queue and nearly every request switches the conversation. The engine then
  parks the one that leaves (GPU to RAM) and restores the one that comes. Without a parked copy it reads the prompt again from the last checkpoint
  or from the start: 150K tokens or more.
- **RAM decides who can keep them:** a conversation takes about 14 KB per token (`docs/DETAILS.md`), so about 2 GB at 150K tokens. Without an option the engine gives the
  cache 40% of the free RAM above a 2.5 GB floor, up to 4 conversations. 1+2 and two R9700s have 45 to 50 GB free, 1+1 and the 4070 alone 4 to 7 GB.
- **The tool:** `mixed_split/tools/replay_clients.py` (tested against a stand-in server only). Three recordings of one task (`.ai/DATA.md`): `session-0156a` from request 45,
  `-0156b` from 110, `-0156c` from 70, with the agents' own pauses, greedy. First each client's conversation is read once, untimed; then all three run for **10
  minutes**, and what is open at the end is cut. Fixed time, not fixed work: totals compare between setups, single requests do not (the order differs).
- **Known risk:** invalid values ("non-finite logits") after a restore, 3 of 271 and 0 of 270 in report 0131, cause never found. The engine catches them and
  reads the prompt again. Two stalls so far came while a long prompt was read (reports 0168, 0169).
- **Fixed plan:** one run each, back to back, no cool-downs.

## Tasks
1. **Without the GPUs:** `python3 -m pytest mixed_split/tests/test_replay_clients.py`. From the three recordings: prompt tokens at the clients' first requests, and whether each has at
   least 60 requests left from there.
2. **Configs:** `.ai/runs/0172-configs.py` (report 0171's builds). It prints the conversation-cache options; from each start log: the cache's size in MiB.
3. **Four runs** with `.ai/runs/0172-runner.py NAME`, in this order: `12` (`c3df14-32`), `2x`, `11` (1+1 at 16 GB), `nv` (the 4070 alone).
   - Errors of single requests: go on, report them. A client that runs out of requests: the tool says when; report it.
   - **`12-long` only if the Human User adds it:** the whole recordings from their first request, up to 40 minutes, several hundred switches on 1+2.
4. `replay_clients.py compare 12=OUT:ENGINE_LOG ...`; `system_probe.py report`; `pause_probe.py report`.

## Hardware Test Budget
70 minutes of GPU runs (about 13 to 15 per run); 45 more if `12-long` is added.

## Completion Criteria
- The four runs; or where it stopped and why.

## Reporting
- **One table, all setups** (`compare`): steps completed, tokens written per second over all clients, time to first token and waiting for a turn (median, 90%), prompt tokens read and
  read again, decode and prompt tok/s while working, conversations parked, skipped with the reason, restored, evicted, time per restore. Beside it RAM (MemAvailable
  minimum, swap), CPU %, power, busy % and fans per card, J per written token.
- **Is the load shared fairly?** Steps per client.
- **How many conversations does each setup keep?** What a switch costs with a parked copy, and without.
- **What fast prompts are worth with several clients:** `12` against `2x` (both keep the conversations), and both against `11` and `nv`.
- Non-finite events with their position and what came before, failed requests, engine restarts, pauses, stalls.
- What to change for 1+1 and the 4070 alone, if they cannot keep three conversations (settings that exist, with their cost in RAM).
