# Report 0096

- Tier: 2
- Status: **Stopped (safety)**; completion criteria not met.
- Branch started at `d74be8dd867a2ace9956646ae7cca44f4544828c`.

## Checks

- `mixed_split/tools/check_off_is_vanilla.py`: passed 6 of 6.
- `python3 -m pytest -q mixed_split/tests/test_setup_mixed_split.py`: 16 passed.
- `HSA_ENABLE_SDMA=0 mixed_split/tools/ctest_sdma_off.sh --test-dir build-0093-hip -R '^mixed_split_(tests|cache_drop_test)$' --output-on-failure`: 2 passed. These use the existing 0093 build, whose engine sources were identified as matching the starting commit in the handoff; they were not rebuilt in this turn.

## Safety and remaining work

Preflight kernel review found an `amdgpu` timeout at 15:01:29 on December 10, during boot, before this turn: `REG_WAIT timeout ... optc31_disable_crtc`. This matches the project stop-signal pattern `amdgpu.*timeout`. It is not evidence that this turn caused a fault. Following the stop rule conservatively, no GPU process was started in this turn. Normal AMD initialization and NVIDIA driver-load record signals also appeared at 15:01–15:02. The previous handoff's local STOP file reports non-finite logits; that is a prior-run signal, not a new occurrence in this turn.

Preflight swap was 0 MiB used of 16383 MiB; coredumpctl since boot reported no coredumps. No server or engine process was found. There were no GPU runs and therefore no post-run safety record or new engine signals.

The fresh clone was not created, so no temporary clone needed removal. The install, chat, stop, switch-off and switch-back tests were not run. Documentation deviations and effective launch options remain unverified. No replays ran; TTFT, decode rates, draft acceptance, expert slots, and a same-workload comparison are unavailable. The performance table was not changed: replacing it without measurements would be misleading. Investigate or explicitly resolve the pre-existing timeout under the project's safety procedure before resuming the hardware work.
