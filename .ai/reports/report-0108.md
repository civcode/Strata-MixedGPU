# Report 0108

**Status: Blocked.** No benchmarks were run. The starting revision was `c0f44abbc` on `release/mixed-split-preview`.

The requested setup must stop before execution under the handoff's read-only-data condition. The existing MTP input has `mtp/tensors/`. For the requested non-Metal setup, `setup.py` calls `mtp_corrupt()` when the existing `mtp/rt/experts.bin` is present; that invokes `tools/mtp_fetch.py verify`. Its `verify()` unconditionally opens `mtp/tensors/verified.json` for writing. This would write into the read-only `Strata-data` large-input location. It is not safe to run setup against that input as requested. Separately, setup normally writes its settings outside the clone unless `STRATA_SETTINGS_FILE` is redirected.

The input assets `model-iq3_xxs`, `pack-iq3_xxs`, and `mtp-rt` from `.ai/DATA.md` are present. No input, user configuration, engine, or checkout was modified. No fresh clones were made. The NVIDIA card and both AMD cards were listed during the preliminary device check with `HSA_ENABLE_SDMA=0`; no model or benchmark was started.

| Configuration | Result |
| --- | --- |
| `2xr9700` | No config or results: setup blocked as above. |
| `4070-ti-super+2xr9700-gpu0` | No config or results: setup blocked as above. |
| `r9700-gpu0` | No config or results: setup blocked as above. |
| `4070-ti-super+1xr9700-gpu0` | No config or results: setup blocked as above. |
| `4070-ti-super` | No config or results: setup blocked as above. |

The five setup-generated configurations, their engine CMake values and PCIe link measurements, throughput ranges, drafter lines, request outcomes and comparisons are therefore unavailable. The MixedGPU engine built without MMQ remains untested. No GPU runtime budget was consumed.

**Next:** arrange a setup path that keeps verification stamps and all other writes outside the read-only inputs, and redirects settings into each clone; then rerun the handoff. This turn did not change setup because the handoff permits source changes only to benchmark reporting hooks.
