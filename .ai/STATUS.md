# Status

Turn holder: **Coding Agent (Tier 1)**, handoff 0099 (MixedGPU with one NVIDIA + one AMD card, before publication). Up to 90 minutes of GPU time.

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview` (all docs branches merged). Not
  published yet: `main` still at vanilla 0.2.12, no release tag, Issues off.
- **Report 0098:** the release cannot be rebuilt bit-identically to `build-0093-*`, nor can the same commit twice:
  ggml embeds the Git revision at configure time, paths are embedded, and nvcc 13.0 gives different SASS for the same
  file on two runs. Sources are identical (two CMake comment lines); HIP: 170 of 171 objects and the whole
  `.hip_fatbin` byte-identical; CUDA: 7 of 2,762 device functions differ, within nvcc's own variation. Setup builds
  the HIP engine with `STRATA_MMQ=OFF` (the tested build has ON) and the vision helpers natively with OpenMP.
- **Last known-good state:** `build-0093-*` (from `3fb31013`; sources identical to this branch).
- **Setup builds as tested** (Human User, 2026-12-10): HIP engine with `STRATA_MMQ=ON`, vision helpers portable, for
  the mixed split only. Checked without a GPU: 21 mixed setup tests, 63 vanilla setup tests, vanilla check 6/6.
- **Priorities (Human User, 2026-12-10):** (1) release condition: 1 NVIDIA + 1 AMD and 1 NVIDIA + n AMD, both with
  overlapping windows (0099: 1+1 working; next: overlap through c2, `.ai/design/overlap-1plus1.md`); (2) after the
  release: n NVIDIA + n AMD (the front stage's own layer split). Nothing built for (1) may tie the front stage to one card.
- **Next:** the Human User's own run-through of setup from a fresh clone (`ROCM_PATH=/opt/rocm/core-10.1`, answer 3,
  existing model files), then `main`, tag, Issues, About text, branch cleanup.
- **Stop markers dropped** (Human User, 2026-12-10): the 0095 and 0097 STOP files are evidence in the local archive,
  not rules; the next handoff states whether GPU runs are allowed.
