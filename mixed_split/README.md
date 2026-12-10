# mixed_split/

The code of the mixed split: one model on an NVIDIA card (the CUDA front stage) and AMD cards (the HIP host).
For users: **[docs/MIXED_SPLIT.md](../docs/MIXED_SPLIT.md)**.

- `include/`, `src/`: the seam library (shared memory region, front link protocol, worker process). Host-only C++,
  no GPU runtime; it builds on its own: `cmake -S mixed_split -B build-ms && cmake --build build-ms && ctest --test-dir build-ms`.
- `tests/`: CPU tests of the seam, and `test_setup_mixed_split.py` for setup's mixed-split option.
- `tools/`: `mixed_info.py` (the facts of an install for a report, without a running server), `make_mixed_config.py`
  (a mixed run config from a vanilla one), `check_launch.py` (refuses an unsafe
  config), `check_off_is_vanilla.py` (the engine with the option off is vanilla), and the replay and benchmark tools
  (`record_proxy.py`, `replay_session.py`, `phase_tps.py`).
- `configs/`: example run configs from the test machine.
- `probe/`: an early probe of the CUDA/HIP hand-off.

The engine's side of the seam is in vanilla's files, inside `#if defined(STRATA_MIXED_SPLIT)`; the list is in
[.ai/DIVERGENCE.md](../.ai/DIVERGENCE.md).
