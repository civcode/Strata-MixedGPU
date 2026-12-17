# Handoff 0114

## Tier
2

## Objective
Does the current code still need `HSA_ENABLE_SDMA=0`? Five unattended park-and-restore rounds under swap pressure on
NVIDIA + 2x R9700: a control with SDMA off, **three rounds with SDMA on**, and a second control with SDMA off. They run
overnight as one detached process; this turn starts it, watches it and reports.

**First rule: `HSA_ENABLE_SDMA=0` in every run, with one exception the Human User made (`.ai/PROJECT.md`):** the
three `--sdma on` rounds of `.ai/runs/park-0114.json`. Every other process, test and tool keeps it.

## Context
- **Handoff 0113 again.** Report 0113 stopped before the start: `.ai/PROJECT.md` forbade `nohup` and background
  GPU jobs. It now names `park_rounds.py` as the one detached GPU job allowed, and the first rule's box points to the
  recorded exception. Report 0113's pre-run check was normal and the 12 stub tests passed.
- Handoffs 0111 and 0112 are closed. What they showed: with a 3 GiB conversation cache nothing was parked (0111);
  with 12 GiB, 120 of 120 switches restored at 150-220K tokens, SDMA off, no symptoms (0112's first round); a long
  round with SDMA on ran with 2.6 GiB swapped and no symptoms until conversation A reached the 262K context and the
  server rejected it (HTTP 400). That round was then ended by the agent's command timeout, not cooperatively.
- Fixed since (`6d0c5f98b` and this commit):
  - `park_stress.py` cuts a conversation back to its target size before it passes 240K tokens; three failed
    requests in a row end a round as a tool error.
  - `mixed_split/tools/park_rounds.py` runs all rounds of a plan as **one detached process**: no command timeout can
    end a round. It stops all rounds on a safety stop (exit 1) or a tool error (exit 2), goes on after a clean round
    or non-finite logits (a finding), and writes `rounds-status.json`.
- The plan: `.ai/runs/park-0114.json` (config and builds of report 0109; 200K and 150K token conversations, 12 GiB
  conversation cache, 3 GiB left available, up to 60 minutes of switches per round).
- The machine's journal is persistent (checked by the Human User). If it crashes overnight, nobody restarts it
  before morning.

## Tasks
1. Before any GPU run, check the machine with `python3 mixed_split/tools/after_run.py begin --state
   out/handoff-0114/pre.state` and `... end --state out/handoff-0114/pre.state`: normal means no leftovers and no
   device or kernel problem. Run `python3 mixed_split/tests/test_park_rounds.py` and `test_park_stress.py`.
2. Start the set once, detached, from the working directory, and do not run it as a foreground command:

   ```sh
   setsid nohup python3 mixed_split/tools/park_rounds.py --plan .ai/runs/park-0114.json --out out/handoff-0114 \
     > out/handoff-0114/rounds.out 2>&1 < /dev/null &
   ```

3. Watch `out/handoff-0114/rounds-status.json` (and each round's `rows.jsonl`) at intervals until `finished` is set.
   Do not stop it unless the Human User says so; to stop it, send SIGINT to the `park_rounds.py` process only and
   wait for `finished`.
4. If you cannot keep watching until the set ends (your session ends first), say so in the report with the state at
   that moment; the set finishes on its own and the Human User reads `rounds-status.json`.

## Constraints
- No source changes except ordinary fixes to `park_stress.py` or `park_rounds.py` **before** the set starts. Nothing
  else on the GPUs while it runs. Outputs in `out/handoff-0114/`.

## Hardware Test Budget
360 minutes (five rounds of up to about 70 minutes each).

## Completion Criteria
- `rounds-status.json` with `finished` set, and each round's `summary.md`; or the report states where the set stood.

## Reporting
- One table from the five `summary.md` rows: SDMA, requests, restores seen against switches, trims, errors,
  non-finite logits, GPU pauses (count, max ms), swap peak, minimum available memory, outcome, after-run check.
- Kernel lines in scope and `workqueue ... hogged CPU` warnings per round, with times.
