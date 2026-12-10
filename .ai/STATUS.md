# Status

Turn holder: **Chat AI** (report 0098 reviewed 2026-12-10; no open handoff).

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview` (all docs branches merged). Not
  published yet: `main` still at vanilla 0.2.12, no release tag, Issues off.
- **Report 0098:** the release cannot be rebuilt bit-identically to `build-0093-*`, nor can the same commit twice:
  ggml embeds the Git revision at configure time, paths are embedded, and nvcc 13.0 gives different SASS for the same
  file on two runs. Sources are identical (two CMake comment lines); HIP: 170 of 171 objects and the whole
  `.hip_fatbin` byte-identical; CUDA: 7 of 2,762 device functions differ, within nvcc's own variation. Setup builds
  the HIP engine with `STRATA_MMQ=OFF` (the tested build has ON) and the vision helpers natively with OpenMP.
- **Last known-good state:** `build-0093-*` (from `3fb31013`; sources identical to this branch).
- **Open decisions for the Human User:**
  - should setup build the mixed split's HIP engine with `STRATA_MMQ=ON`, as tested;
  - then: the Human User's own run-through of setup from a fresh clone, then `main`, tag, Issues, About text.
- **Pending:** the 0097 stop marker in the local archive (`runs/0097/STOP`) blocks GPU runs until cleared.
