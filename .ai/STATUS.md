# Status

Turn holder: **Coding Agent (Tier 2)**, handoff 0098 (are the Human User's `build-0093-*` binaries bit-identical to a release rebuild; build options against setup's). Builds only, no GPU runs.

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview` (docs from `chat/readme` merged).
  Not published yet: `main` still at vanilla 0.2.12, no release tag, Issues off.
- **Report 0097:** the clean install from a fresh clone works after three setup/launch-check fixes (setup writes
  `"parallel": 1`; switching to HIP removes the SDMA entry; `check_launch.py` accepts setup-installed builds). First
  side-by-side replay, one run each, `--spec 4`: mixed 129.7, HIP-only 123.5 tok/s (+5%). Stopped (safety): the second
  mixed replay hit non-finite logits right after restoring the 106,783-token checkpoint (request 89), the same point
  as the 0095 sweep's stop. 2 of 8 mixed replays fail there; 6 pass; one HIP-only replay passed. Stop marker in the
  local archive (`runs/0097/STOP`), to be cleared by the Human User.
- **Last known-good state:** engine sources of the release branch = those of `build-0093` (two CMake comment lines
  differ). No engine code changed since.
- **Open decisions for the Human User:**
  - publish now with the non-finite logits as a known issue, or investigate the reproducible restore point first;
  - clearing the 0097 stop marker; GPU runs resume only after that;
  - the announcement text (draft reviewed 2026-12-10), after publication.
- **Next:** depending on the decision, a Tier 1 handoff to reproduce and locate the non-finite logits at the 106,783-
  token restore (mixed against HIP-only, front stage's checkpoint part), or the publication steps.
