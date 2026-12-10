# Handoff 0097

## Tier

2. The code and documents exist; what remains is following the documentation on the real machine, fixing what does
not match, and measuring.

## Objective

The work of handoff 0096, which stopped before any GPU run (report 0096): the safety rule then treated a boot-time
display-engine line as a stop signal. `.ai/PROJECT.md` now counts stop signals only after the turn's baseline and
records display-engine `REG_WAIT` timeouts (Human User, 2026-12-10: GPU runs resume). The Human User has cleared the
0095 stop marker; if a marker from 0095 is still found, record it and continue. The CPU checks of 0096 passed on the
same code; repeat them only on a commit that changes code.

Before the preview goes public: show that a tester can install and run the mixed split from a fresh clone of
`release/mixed-split-preview` by following `docs/MIXED_SPLIT.md` alone, and replace the doc's performance table with a
same-workload comparison of HIP-only and the mixed split.

First rule (`.ai/PROJECT.md`): `HSA_ENABLE_SDMA=0` in every GPU process.

## Context

- `release/mixed-split-preview` is a clean history on vanilla 0.2.15: the carried patch (commit
  `5481f5cfb`), the mixed split, the `.ai/` record, the setup option and the user docs. Its engine
  sources equal tag `mixed-split-0.2.15-stable-1` (known good, `build-0093-*`).
- Written by Chat AI and checked only without a GPU (unverified on the machine):
  - `setup.py`, the `MIXED_SPLIT` block: the mixed split is now recognised from `--front-exe` in the run config's
    `"args"` (no `"mixed_split"` key); setup writes `"env": {"HSA_ENABLE_SDMA": "0"}` and adds `--mmap-experts`.
    `mixed_split/tests/test_setup_mixed_split.py` (16) and vanilla's `tools/test_setup_*.py` (63) pass.
  - `docs/MIXED_SPLIT.md`: never followed on a real machine.
  - `serve_session.py` and `run_engine.py` now expand `~` in their default paths.
- The recorded agent session for replays: `~/workspace/strata-local-archive/recordings/session-20261123T170506Z.jsonl`
  (`mixed_split/tools/replay_session.py`, `--limit 106`, greedy, pauses kept).

## Tasks

1. **Baseline** as in `.ai/PROJECT.md` (Safety). The boot-time `optc31_disable_crtc` REG_WAIT timeout of 2026-12-10
   15:01 is a record signal.
2. **Clean install.** Clone the branch from GitHub into a temporary folder (allowed for this turn, removed at the end;
   say where in the report). Follow `docs/MIXED_SPLIT.md` step by step with
   `./setup.sh --setup --backend mixed_split --front-layers 15 --yes`, using the IQ3_XXS model files already on the
   machine (setup's own options for existing files; no new download of the model). Expected:
   - both engines build (`engine/` with the option, `engine-front/`);
   - `strata-<model>.json` has `--front-exe`, `--front-layers 15`, `--mmap-experts`, `"HSA_ENABLE_SDMA": "0"`, no
     `"mixed_split"` key, `"parallel": 1`; `mixed_split/tools/check_launch.py` accepts it;
   - `./setup.sh` starts it, the start line names the mixed split, one short chat request answers, Ctrl-C stops it
     cleanly (no leftover process).
   - Then `./setup.sh --setup --backend hip --yes` (switch off): the front options and the SDMA entry are gone, and
     the HIP engine is rebuilt without the option. Re-run with `--backend mixed_split` once more to see that it
     comes back.
3. **Fix what does not match**: wrong or missing steps in `docs/MIXED_SPLIT.md`, defects in setup's `MIXED_SPLIT`
   block or its tests. Re-run the affected checks.
4. **Same-workload comparison** (in the working directory's builds or the clean install, same commit): replays of the
   recording, untraced, on fresh servers, in the order mixed, HIP-only, mixed, HIP-only.
   - Mixed: copies of the Human User's IQ3_XXS mixed config with `--spec 4 --mtp-max-t 2 --mtp-window 16384
     --pipeline-windows 2 --front-layers 15 --front-arg --vram-reserve-mib --front-arg 450`, `layer_split` auto.
   - HIP-only: the same options without the front ones, on a HIP build without the option.
   - Record per run: decode tok/s (engine and `phase_tps`), TTFT, draft acceptance, the effective options from the
     start-up log, and the front stage's expert-cache slots line.

## Constraints

- Files you may change: `docs/MIXED_SPLIT.md`, `setup.py` inside the `MIXED_SPLIT` block and its marked hooks,
  `mixed_split/tests/test_setup_mixed_split.py`, `mixed_split/tools/`. Anything else: report it.
- Work on copies of the Human User's run files. The vanilla checkout stays read-only.
- Do not push `main`, create tags or releases, or delete branches. Push to `release/mixed-split-preview` only.
- Committed results: summaries and tables only, with no home paths, host name, boot IDs or other system details
  (`.ai/PROJECT.md`, local archive). Raw logs stay in the local archive.

## Hardware Test Budget

Up to **90 minutes** of GPU time: about 10 for the clean-install runs, about 70 for the four replays (16 to 18 minutes
each). If the budget runs short, keep the install test and at least one replay of each setup.

## Completion Criteria

- The CPU checks pass on the final commit (if this turn changed code).
- A fresh clone installs, starts, answers, stops, switches off and back on following `docs/MIXED_SPLIT.md`, with any
  corrections committed.
- The four replays ran (or as many as the budget allowed), and `docs/MIXED_SPLIT.md`'s Performance table shows the
  comparison with its runs and spread; the earlier rows may go.
- The temporary clone is removed; no process of the turn is left running.

## Reporting

- Each deviation between the doc and reality, and how it was fixed.
- The comparison table, the effective options of both setups, the front stage's expert slots.
- Safety records as in `.ai/PROJECT.md`, and any signal seen.
