# Status

Turn holder: **Coding Agent (Tier 2)**, handoff 0097 (clean install, same-workload comparison; repeats 0096, which stopped on a boot-time display-engine line before any GPU run). Stop rule fixed 2026-12-10.

- **Milestone:** public preview on vanilla 0.2.15. Clean history on `release/mixed-split-preview` (carried patch,
  mixed split, `.ai/` record, setup option, user docs), without run data or system details. Next: the clean-install
  test and the same-workload comparison (handoff 0097), then `main` and a GitHub pre-release.
- **Last known-good state:** engine sources of tag `mixed-split-0.2.15-stable-1` (`331cf3ff`, built as `build-0093-*`);
  the release branch has the same engine sources.
- **Report 0095 conclusions:** neither the drafter on the NVIDIA card (A) nor the role swap (B) is worth building. The
  queue sweep gave no measurable gain for any `GPU_MAX_HW_QUEUES` value, so the default stays. The `--spec` /
  `--mtp-max-t` sweep was not run. `--spec 2` and `--spec 4 --mtp-max-t 2` resolve to the same windows.
- **One extra commit after report 0095** (`report-0095-sweep.md`, a second report for the same number) predates
  workflow 1.4's rule of one report per handoff; kept as it is.
- **Open decisions for the Human User:**
  - approve the release branch, then move `main` to it (fast-forward from vanilla 0.2.12) and publish the pre-release;
  - which public branches to delete once the private repository holds the full history;
  - whether the `--spec` sweep (`docs/MIXED_SPLIT.md`, Tuning) goes into a later handoff.
- **Next milestone:** move to a current vanilla release once its HIP kernel regression is understood.
