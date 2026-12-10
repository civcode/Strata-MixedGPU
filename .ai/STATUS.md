# Status

Turn holder: **Chat AI** (report 0099 reviewed 2026-12-10; no open handoff).

- **Milestone:** public preview on vanilla 0.2.15, on `release/mixed-split-preview`. Not published (`.ai/release/preview-1.md`).
- **Report 0099:** one NVIDIA + one AMD card works through setup (path b, `single_mixed_host`, guarded; vanilla check
  6/6): correct (greedy, near-tie), restores a parked conversation, two AMD cards unchanged. On one R9700: decode 116.1
  against HIP-only 90.3 tok/s (+29%), prompt 1304.7 against 898.5 tok/s (+45%); serial decode windows.
- **Finding:** vanilla decodes requests with repetition penalties serially even with `--pipeline-windows 2`; pi sends
  `presence_penalty`, so its requests never got pipelined decode on any card count. Pipelined prompt reading applies.
- **Priorities (Human User, 2026-12-10):** (1) release condition: 1 NVIDIA + 1 AMD and 1 NVIDIA + n AMD, with
  overlapping windows; (2) after the release: n NVIDIA + n AMD. Nothing may tie the front stage to one card.
- **Open decision for the Human User:** whether the overlap requirement for 1+1 is met by pipelined prompt reading
  plus +29% serial decode, or needs c2b (pipelined decode, helps only requests without penalties), or c2b plus
  penalties in the pipelined loop (a change to vanilla's speculation code).
- **Last known-good state:** two AMD cards: `build-0093-*`; one AMD card: the setup builds of report 0099.
