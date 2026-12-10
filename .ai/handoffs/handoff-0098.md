# Handoff 0098

## Tier

2. Builds and file comparisons with existing tools; no design work.

## Objective

Before publication, the Human User wants proof that the binaries of the configuration they have run for two weeks
are exactly what the release produces:

1. Rebuild the release commit with the **same options** as `build-0093-hip` / `build-0093-cuda` and show whether the
   binaries are bit-identical to `build-0093-*`.
2. List every difference between the build options of `build-0093-*` and those **setup** uses for a tester
   (`./setup.sh --setup --backend mixed_split`), since a tester gets setup's builds.

**No GPU runs in this turn** (builds only). The 0097 stop marker stays where it is.

## Context

- The Human User's config runs `build-0093-hip/strata` (host) and `build-0093-cuda/strata` (front stage), plus
  `build-0093-vision-hip` / `build-0093-vision-cpu`. `build-0093-*` was built from commit `3fb31013` (development
  history; the Human User's private repository has it).
- Chat AI checked the sources: between `3fb31013` and the release branch, `CMakeLists.txt`, `cmake/`, `src/`,
  `include/`, `third_party/` and `mixed_split/{src,include,CMakeLists.txt}` differ only in two comment lines in
  `cmake/backends/cpu.cmake` and `cmake/strata_gpu_engine.cmake`. No commit hash, date or time is embedded in the engine.
- Chat AI found that `build-0093-hip` was configured with `-DSTRATA_PREFILL_MMQ=ON -DSTRATA_MMQ=ON`, while setup's
  HIP build passes `-DSTRATA_MMQ=OFF`. Confirm or correct this from the CMake caches.

## Tasks

1. **Record the tested binaries:** sha256 and size of `build-0093-hip/strata`, `build-0093-cuda/strata`, the vision
   helpers and any shared library next to them (for example the KQ library). Check that the files have not been
   rebuilt since 0093 (timestamps against the 0093 report, `CMakeCache.txt`).
2. **Rebuild the release commit** (`release/mixed-split-preview`, the commit of this handoff) in the working directory
   into new build folders `build-0098-hip`, `build-0098-cuda` (and the vision folders), configured with exactly the
   options from the `build-0093-*` CMake caches (same compilers, same flags, same build type). Compare sha256.
3. **If they differ:** find out why. Rebuild `3fb31013` the same way into `build-0098ctl-*` (a worktree for that commit
   is allowed, removed at the end) and compare control against release:
   - control = release, but both ≠ `build-0093`: the code builds identically; the difference comes from the build
     environment (toolchain update, paths). Name it (compiler versions now against the 0093 caches; `strings` / `cmp
     -l` / section-level diffs of the stripped binaries).
   - control ≠ release: the compilers are not reproducible, or the code differs after all. Compare stripped binaries
     and per-object files to locate it.
4. **Setup's options:** from `setup.py` (`build_engine_hip`, `build_front_engine`, `engine_defs`, `ggml_defs`, …)
   and, if needed, a setup run in a temporary clone with `--no-start`, list every CMake option and environment
   variable setup's mixed-split builds use, side by side with the `build-0093-*` caches. Mark each difference that can
   change the generated code (kernel selection such as `STRATA_MMQ`, architectures, ISA floor, build type).

## Constraints

- No GPU process. No changes to engine code, `setup.py` or the Human User's run files.
- You may add a small comparison script under `mixed_split/tools/` if it helps.
- Commit with the author `civcode <civcode@users.noreply.github.com>`
  (`git -c user.name=civcode -c user.email=civcode@users.noreply.github.com commit ...`); never with the machine's
  own git identity, which contains a personal email address.
- Push to `release/mixed-split-preview` only. Committed results: hashes, tables and option lists, no home paths.
- Remove temporary clones and worktrees before the turn ends; keep the `build-0098*` folders.

## Completion Criteria

- The sha256 table: `build-0093-*` against the release rebuild (and the control rebuild if one was needed), with a
  clear verdict: bit-identical, or identical except for named, explained differences.
- The option comparison between `build-0093-*` and setup's builds, with the differences that affect generated code
  marked.

## Reporting

- The two tables and the verdicts.
- Compiler and toolchain versions recorded in the 0093 caches against those installed now.
- Anything that suggests the Human User's binaries are not from `3fb31013`.
