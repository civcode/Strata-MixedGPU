# Report 0098

**Tier 2 — Partial.** No GPU processes were run. The release rebuild is **not bit-identical** to any of the four 0093 binaries, nor to the control rebuild. Several concrete causes were identified, including embedded Git versions, source paths and non-reproducible CUDA compiler output; equivalence of the complete executable code is **not proven**. Setup's HIP engine also uses a materially different MMQ option, and its vision helpers use different CPU and OpenMP options. The 0097 safety marker remains in the local archive.

## Binary comparison

Built release `79cdc13c7f` and control `3fb31013b` with the effective 0093 cache options, Ninja and 28 jobs. The control was a temporary worktree at `/tmp/strata-0098-control`, now removed; the requested build folders remain. Entries are SHA-256, with file sizes in bytes.

| Binary | 0093 hash; size | 0098 release hash; size | 0098 control hash; size |
| --- | --- | --- | --- |
| HIP `strata` | `b4bf3b9c2217b0aa0e225f6e2e44ea409ed4a8661ad8c8af5f0c3aae65eb6f5c`; 56,205,056 | `19a07593ad321cc22352759abdbb1582ece3ccfd183c5acaf1c8ea712e1959c1`; 56,205,056 | `247c3aacc996a2a35eb97f93fe2fd6fd78e0181f0886bac69a023951dd3b3f02`; 56,205,056 |
| CUDA `strata` | `8711c7091d56bd6d86e65da735e0b583e40922c004668cc69178876799b85e8d`; 71,630,864 | `6ec65a314e8b5c7f6f8a399488ff09539ca0665b1946a9a0725489307955056d`; 71,626,768 | `0ee7c04633f288f68bc83189df509645d82bb2ca3d2a9e3a103cac870903ab8c`; 71,626,768 |
| HIP vision | `9b2dcf64b2abbb0acfde1c2c64d6d40acb2047c10993262fa3cb533131d0114b`; 78,828,584 | `e180b8b11fc261d804e4ee41b6d4fe2ac182c2c8d97587b9d6360ff1c0ca5cdc`; 78,828,584 | `c68bba60098073ca2cd050343170fec4d21b7857f1a71d9450f190e81a117b22`; 78,820,400 |
| CPU vision | `fdb13aad2a8c13310b5c95a112a8c9d94a9d49dd27e2fe10e5a8cf6e2218c699`; 8,299,384 | `fc4a9bcc255428b3abcdd8242732b27dc9a8778f7124b105768aaa2c1f9adcaf`; 8,299,384 | `cf9a6b67941f4c445f4eb5b93d3358820a3e5ca8b659e659d45fd0aa089f6c9e`; 8,295,288 |

No shared-library files were found beside these 0093 binaries. The 0093 engine timestamps, November 19 at 23:23–23:24, and vision timestamps, 23:16–23:17, are consistent with report 0093 and the later `BUILD_COMMIT` stamps. CMake caches were created at 23:12–23:16. Timestamps alone cannot prove that a file was never replaced.

### Why they differ, and what remains uncertain

- Contrary to the handoff's premise, Git revisions **are embedded**: the 0093 `ggml-version.h` headers say `bc3db47a4`, not `3fb31013b`; release headers say `79cdc13c7`, control headers `3fb31013b`. Vision also embeds the llama commit. The old hash is the revision at initial configure (23:12), before the 0093 final incremental build; it does **not** by itself show that the engine is from that earlier revision. Both 0093 `generate.cpp.o` files are byte-identical to their release counterparts, including the final placement implementation. `BUILD_COMMIT` names `3fb31013`. This is evidence consistent with an incremental rebuild, not independent proof of every input.
- Between control and release, the engine and vision source trees differ only in two CMake comment lines. Control uses a different absolute source directory. The binaries contain source filenames; CUDA's generated anonymous-namespace identifiers also change with the source path. Consequently the control is not a path-controlled bit-for-bit experiment. Control and release still differ after `strip --strip-all`; do not infer executable equivalence from matching source alone.
- For 0093 versus release, 170 of 171 common HIP objects match byte for byte; the remaining `ggml.c.o` embeds the generated version. Both HIP executables have identical `.hip_fatbin` bytes, but their host `.text` differs, so the complete HIP binaries are not proved equivalent. For each vision build, all but `ggml.c.o` of the common objects match; 0093/release `.text` matches for both, and HIP vision `.hip_fatbin` matches. Their `.rodata` and linked binaries differ, consistent with the embedded commit and build ID. Stripping does not make them identical.
- CUDA 0093/release has 60 different objects out of 150 common, including generated nvcc temporary names. Their `.nv_fatbin` and `.text` differ. Disassembling all 2,762 CUDA device functions found seven with changed SASS: six Q4_K/Q5_K `native_mmvq_il_pf_kernel` specializations and one `gr_down_v3_kernel`. The same current nvcc command compiled `native_mmvq.cu` twice and produced **different SASS** between those two invocations, including changed local-stack offsets. Thus at least some code-generation differences are reproducible as build-to-build variability; the exact compiler-stage cause and behavioral equivalence were not established. A small `cvec.cu` object differed in nvcc temporary filename but had identical dumped SASS.
- HIP/control has 98 different common objects out of 171 and different fatbin bytes; vision control also has many differences, with embedded absolute paths. These observations locate differences but do not prove all are merely paths. Section hashes, object lists, compiler logs and SASS samples are retained in the local archive `runs/0098/`.

The 0093 caches recorded CMake 3.28.3, GCC/G++ 13.3.0, AMD clang 24.0.0, CUDA nvcc 13.0.88; the installed versions report the same. Current AMD clang identifies ROCm LLVM revision `d6f6cb691863e9258034ab48c1dfce21689d5606`; current nvcc/ptxas identify CUDA build `r13.0/compiler.36424714_0`. The caches do not record full executable hashes or the original clang revision, so identical version strings do not prove unchanged toolchain binaries.

## Setup options versus 0093

The 0097 fresh-install log records the exact setup HIP and CUDA CMake commands. They were reproduced as **configure-only** caches in `build-0098-setup-hip` and `build-0098-setup-cuda`; optional vision caches were configured from setup's vision definitions. No setup engine was executed. The table marks differences capable of changing generated code or linked behavior **[code]**; path differences can also matter on another installation.

| Setting | 0093 | Setup on this machine |
| --- | --- | --- |
| HIP engine `STRATA_MMQ` | `ON` | `OFF` **[code]** |
| HIP engine `STRATA_PREFILL_MMQ` | `ON` | `ON` (but not the same as enabling `STRATA_MMQ`) |
| Engine `STRATA_BUILD_TESTS`, `STRATA_BUILD_CONVERSATION_TESTS` | `ON`, `ON` | `OFF`, `OFF` (test targets, not a proven engine-code difference) |
| HIP engine and HIP vision toolchain | ROCm core-10.1 paths, empty `CMAKE_HIP_FLAGS`, prefix core-10.1; build RPATH `/opt/rocm/lib` | `/opt/rocm` paths, explicit `--rocm-path` and `--rocm-device-lib-path`, prefix and compiler ROCm root `/opt/rocm`; no explicit build RPATH **[link/path]** |
| CUDA toolkit root | not explicitly cached | explicit `/usr/local/cuda-13.0`; both selected nvcc 13.0 **[link/path]** |
| Both vision helpers `STRATA_PORTABLE` | `ON` | `OFF` **[code]** |
| Both vision helpers `GGML_NATIVE`, `GGML_OPENMP` | `OFF`, `OFF` | `ON`, `ON` **[code/link]** |
| Vision cached `GGML_AVX`, `AVX2`, `BMI2`, `F16C`, `FMA`, `SSE42` | each `ON` | each `OFF` in cache **[code]**; `GGML_NATIVE=ON` lets the native build choose CPU features, so OFF here does not mean those instructions are absent |
| Vision cached `GGML_VXE` | `OFF` | `ON` (architecture-specific; not evidence of an x86 code change) |
| Vision OpenMP C/C++ flags | absent | `-fopenmp`, gomp and pthread **[code/link]** |
| HIP/CUDA architectures | `gfx1201` / `89` | same |
| Build type, engine ISA floor and portable mode | `Release`, empty floor, `STRATA_PORTABLE=OFF` | same |
| Engine mixed, HIP/CUDA backend, Q6K and K-quant MMQ options | mixed ON; appropriate HIP/CUDA backend ON; Q6K ON; `STRATA_MMQ_KQUANTS=ON` | same |
| CUDA engine `STRATA_MMQ`, `STRATA_PREFILL_MMQ` | OFF, OFF | OFF, OFF |

On this machine `/opt/rocm`'s compiler, bitcode, HIP CMake files and HIP runtime resolve to the same core-10.1 files; the different spelling alone is not a different compiler. The original CMake configure environment is not fully recoverable from a cache.

Setup's explicit CMake definitions in the recorded mixed install, excluding source/build directories and `CMAKE_MAKE_PROGRAM`, were:

- Common: `CMAKE_BUILD_TYPE=Release`, Ninja.
- HIP: `STRATA_ENABLE_HIP=ON`, `STRATA_ENABLE_CUDA=OFF`, `STRATA_BUILD_TESTS=OFF`, `STRATA_PREFILL_MMQ=ON`, `STRATA_Q6K_EXPERTS=ON`, `STRATA_MMQ_KQUANTS=ON`, `CMAKE_HIP_ARCHITECTURES=gfx1201`, `STRATA_MMQ=OFF`, `STRATA_MIXED_SPLIT=ON`, plus the compiler, root, prefix and HIP flags in the table.
- CUDA: `STRATA_ENABLE_CUDA=ON`, `STRATA_ENABLE_HIP=OFF`, `STRATA_MIXED_SPLIT=ON`, `STRATA_BUILD_TESTS=OFF`, `STRATA_Q6K_EXPERTS=ON`, `STRATA_MMQ_KQUANTS=ON`, `STRATA_MMQ=OFF`, `CMAKE_CUDA_ARCHITECTURES=89`, `CMAKE_CUDA_COMPILER` and `CUDAToolkit_ROOT` at CUDA 13.0.
- Optional CPU vision: vendored `LLAMA_DIR`, `STRATA_VISION_CUDA=OFF`, `STRATA_PORTABLE=OFF`. Optional HIP vision: the same vendored `LLAMA_DIR`, `STRATA_VISION_HIP=ON`, `STRATA_VISION_HIP_ARCHS=gfx1201`, `STRATA_PORTABLE=OFF`, and the HIP compiler, root, prefix and HIP flags in the table. The 0097 install was text-only, so these two commands are derived from setup and configured here, not claimed as 0097 builds.

Setup sets `HIP_PLATFORM=amd`, `HIP_COMPILER=clang`, `HIP_RUNTIME=rocclr`, `ROCM_PATH`, `HIP_PATH`, toolkit `PATH` and ROCm `LD_LIBRARY_PATH` before its HIP build; it inherits other environment values. `CC`, `CXX`, `CUDAHOSTCXX`, `STRATA_NVCC`, `CUDA_HOME`/`CUDA_PATH`, `STRATA_GGML_DIR` and CPU-floor selection can alter the definitions/toolkit on other systems. The 0097 setup was invoked with CUDA 13.0 selected and `HSA_ENABLE_SDMA=0`; setup used 16 build jobs on this machine. Remaining cached `STRATA_*` and `GGML_*` values did not differ between each 0093 cache and its setup comparison, except the test-related and vision values listed above; discovered paths and CMake's derived variables are not user-selected options. Full configure logs and caches are retained locally.
