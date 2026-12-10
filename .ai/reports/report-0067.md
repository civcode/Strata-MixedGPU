# Report 0067

Status: **Completed, with skips and measurement limitations.** The hardening port builds and the requested local checks ran. This does not establish that the earlier host crash is fixed.

## Builds and CPU tests

New Release/Ninja trees `build-0067-host`, `build-0067-hip`, `build-0067-cuda`: all built at -j28 with tests and hetero enabled. HIP used ROCm core-10.1, gfx1201, STRATA_MMQ=ON and STRATA_PREFILL_MMQ=ON; CUDA used 13.0, sm_89. No source compile fixes were needed. HIP configuration initially could not find hip-config.cmake; specifying CMAKE_PREFIX_PATH=/opt/rocm/core-10.1 fixed the build configuration.

Host CTest: 225 passed, 6 skipped, 0 failed (231 total). Skip messages:
- io_priority_test: SKIP (Windows only).
- native_hadamard_test, tq_cpu_parity, tq_cpu_parity_avx2: this ggml has no trellis types; requires the agention fork.
- expert_parity, pool_test: needs pack/full/experts.bin, a Q2_0 expert pack/model file not in this tree.

## GPU tests and reproducer

Tests ran individually using CTest -j1, HIP before CUDA, with the journal and core list checked between test processes. HIP: 95 passed, 0 skipped, 0 failed, including peer_native_* and the listed transfer and ownership families, HSA_ENABLE_SDMA=0. CUDA: 17 passed, 3 skipped, 0 failed (20 total); conversation_prepare_wrong-device, conversation_prepare_second and conversation_prepare_device skip silently with return 77 when fewer than two CUDA devices are present. Only one CUDA card is present. Native HIP-only ownership test targets were not listed in CUDA CTest.

The 0066 QSA reproducer, STRATA_TOPK_PAGEABLE_READBACK=1 and HSA_ENABLE_SDMA=0, passed its complete selftest once each with HIP_VISIBLE_DEVICES=0 and 1. As in report 0066 this exercises blocking pageable QSA readback in isolation, not snapshot async readback under contention, and does not prove the historical issue absent.

## HIP-only server

Used the report 0065 copied configuration with only exe changed to build-0067-hip/strata; original safe worktree log/cwd remained. Native two-R9700 layer split and MTP, with HSA_ENABLE_SDMA=0. Both short greedy requests were identical and succeeded with identical answers. The long request returned normally but reached max_tokens while thinking and had no final answer. The long prompt was 6361 tokens, not the target ~5000, and was not the identical report 0065 prompt; these numbers are not a controlled benchmark. Short prompts also differ from report 0065.

| Request | Prompt tokens (reused/read) | Prefill tok/s | Decode tok/s | Drafts accepted | 0065 baseline (prompt; prefill; decode; drafts) |
|---|---:|---:|---:|---:|---|
| Short | 63 (0/63) | 209.3 | 115.1 | 56/79 | 69; 215.5; 85.0; 105/184 |
| Repeat | 63 (58/5) | 162.9 | 119.8 | 57/76 | 69 (64/5); 171.4; 84.9; 106/186 |
| Long | 6361 (0/6361) | 2830.6 | 122.2 | 27/41 | 5397; 2283.0; 96.1; 25/45 |

Cache reuse: 58 tokens on the repeat. Loaded AMD SMI used/free MB: card 0 26645/5979, card 1 24316/8308. One SIGINT to the server shut down server, engine and vision process cooperatively; none remained. Afterwards card 0 and 1 each reported 57 MB used / 32567 MB free, i.e. residual system use, not literal zero global VRAM.

GPU-process test wall time: approximately 19 seconds summed CTest wall times, 1 second reproducer, and approximately 65 seconds server including startup/shutdown (about 85 seconds total; below both the five-minute standing budget and 15-minute handoff budget).

## Kernel/core safety

Before any GPU process and after the last GPU process, captured matching last-boot kernel lines and the since-boot core list below. Baseline: 314 matching kernel lines, 15 pre-existing core records. Post-run: **no new matching kernel lines or core records**; boot remained 2026-11-17 10:42:15. Checked between GPU test processes and after each request; no fault or new crash detected. The 15 pre-existing cores belong to strata-monitor processes and predate this handoff.

### Baseline kernel lines (post-run identical)

_The kernel log excerpt (the 314 boot-time lines) was removed from the public copy._

### Baseline coredumpctl list (post-run identical)

_The core dump list was removed from the public copy._
