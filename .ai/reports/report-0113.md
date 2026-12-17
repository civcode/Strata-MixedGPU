# Report 0113

**Blocked before the GPU rounds: conflicting process rules.** Handoff 0113 requires starting the set detached with `setsid nohup ... &` and prohibits running it in the foreground. `.ai/PROJECT.md` requires GPU jobs in the foreground and says never to use `nohup` or `&`. Its SDMA exception for 0113 does not provide an exception to the process rule. The workflow says the project file takes precedence over a conflicting handoff. No round was started, and no `rounds-status.json` or round summaries were created. An explicit Human User instruction resolving the conflict is needed to run the requested detached set.

## Completed

- Fast-forwarded `release/mixed-split-preview` to the requested `32d4c9a6e`. An untracked report 0112 blocked the fast-forward; its original content was preserved at `out/handoff-0113/report-0112-untracked.md`, then added below the cancellation paragraph in the tracked report. Committed and pushed as `f34deb603`.
- The prescribed pre-run `after_run.py begin` and `end` check returned **normal**. This is not a GPU stress run.
- With `HSA_ENABLE_SDMA=0`, `test_park_rounds.py`: 4 passed; `test_park_stress.py`: 8 passed. The latter emitted unclosed-socket ResourceWarnings; its printed simulated fault and non-finite results are stub-test scenarios, not observed hardware failures.

## Not run

All five SDMA-off/on stress rounds. No per-round kernel or workqueue observations exist, and these checks do not answer whether SDMA-on is safe. The SDMA-on exception itself acknowledges the risk of driver corruption and a host crash.
