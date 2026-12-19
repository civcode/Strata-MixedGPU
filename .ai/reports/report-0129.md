# Report 0129

**In progress.** The nine-session benchmark has started in the separate `strata-bench-0129.service` user service. Results and comparisons are not yet available.

The three source configs are copies of report 0128's configs, with only the requested change: `2xr9700-serial` adds `--pipeline-windows 0`; `maxperf-hwq2` adds `GPU_MAX_HW_QUEUES=2`; and `1+2-stage0` adds `STRATA_MTP_STAGE0=0`. They use the 0127 engines, the same pi workload and arguments as report 0128, `HSA_ENABLE_SDMA=0`, disabled transparent huge pages and the same memory-pressure watchdog. The dry run succeeded. Runs are sequential, in three rounds, with a pre-run and after-run check for each. The watchdog and separate service reduce risk but do not guarantee that the OS will not kill a GPU process under sudden pressure.

All three report 0128 `2xr9700` engine logs explicitly report `--pipeline-windows 2 is on by default` and the two-stage pipelined serve loop. Each reports an MTP draft layer loaded, 837 MiB; that line itself does not identify its GPU. The draft layer placement of the new variants still needs inspection.

Progress: `out/handoff-0129/runs/summary.md` and `out/handoff-0129/runner.log`. The requested nine result folders, `finished`, combined phase report and performance comparisons are not yet complete.
