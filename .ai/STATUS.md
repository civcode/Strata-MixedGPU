# Status

Turn holder: **Coding Agent (Tier 1)**, handoff 0100 (one NVIDIA + one AMD card with overlapping decode windows, c2b). Up to 120 minutes of GPU time.

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview`. Not published (`.ai/release/preview-1.md`).
- **Report 0099:** one NVIDIA + one AMD card works through setup (path b, `single_mixed_host`, guarded; vanilla check
  6/6): correct (greedy, near-tie), restores a parked conversation, two AMD cards unchanged. On one R9700: decode 116.1
  against HIP-only 90.3 tok/s (+29%), prompt 1304.7 against 898.5 tok/s (+45%); serial decode windows.
- **Finding:** vanilla decodes requests with repetition penalties serially even with `--pipeline-windows 2`; pi sends
  `presence_penalty`, so its requests never got pipelined decode on any card count. Pipelined prompt reading applies.
- **Priorities (Human User, 2026-12-10):** (1) release condition: 1 NVIDIA + 1 AMD and 1 NVIDIA + n AMD, with
  overlapping windows; (2) after the release: n NVIDIA + n AMD. Nothing may tie the front stage to one card.
- **Decided (Human User, 2026-12-10):** overlapping MTP decode for 1+1 is required before the release: handoff 0100
  (c2b). It also counts how often requests decode serially because of repetition penalties.
- **Last known-good state:** two AMD cards: `build-0093-*`; one AMD card: the setup builds of report 0099.
