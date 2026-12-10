# Status

Turn holder: **Coding Agent (Tier 1)**, handoff 0101 (prompt reading of the one-AMD pipelined layout back to the serial
path's speed). Up to 120 minutes of GPU time.

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview`. Not published (`.ai/release/preview-1.md`).
- **Report 0099:** one NVIDIA + one AMD works (single-stage host, serial decode).
- **Report 0100:** one NVIDIA + one AMD overlaps decode windows (c2b: stage 0 of two layers, stage 1 on the same card).
  One R9700: suite decode 146.3 pipelined, 138.4 serial, 114.8 HIP-only; prose decode -10% and prompt reading back to
  the HIP-only level (897 against 1320 tok/s serial): stage 0's small cache limits the auto prompt chunk to 1,024.
- **Penalties:** the recorded pi session sends none (0 of 107); the 45 "repetition penalties" notices in the Human
  User's logs come from the server's reasoning recovery (raises `presence_penalty` to 1.5), so normal pi requests do
  get pipelined decode.
- **Priorities (Human User, 2026-12-10):** (1) release condition: 1 NVIDIA + 1 AMD and 1 NVIDIA + n AMD with
  overlapping windows; (2) after the release: n NVIDIA + n AMD (`.ai/design/cuda-side-split.md`).
- **Next:** after 0101, the Human User compares serial and pipelined one-AMD on a real pi session (phase benchmark);
  the faster becomes setup's default for one AMD card. Then the run-through and publication.
