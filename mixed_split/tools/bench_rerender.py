#!/usr/bin/env python3
"""Write a benchmark's README.md again from its results.json, with this checkout's report code: for a HIP-only run
measured before 2026-12-17's fix, the report then names the config's AMD cards instead of the NVIDIA card the engine
never used, and the fork's version line. The measurements are not touched. Run it on the machine that measured
(it reads the AMD cards with amd-smi); the old README is kept as README.before-rerender.md. No GPU work.

    python3 mixed_split/tools/bench_rerender.py out/handoff-0109/results/2xr9700 [more result folders ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import strata_bench as sb  # noqa: E402


def rerender(folder: Path) -> str:
    f = next(folder.rglob("results.json"), None)
    if f is None:
        return f"{folder}: no results.json"
    res = json.loads(f.read_text(encoding="utf-8"))
    mc = res["machine"]
    cards = None if mc.get("mixed_split") else sb.hip_cards_machine(mc.get("config"))
    if cards:
        mc.update(gpu=cards["names"], gpu_vram_mib=cards["vram_mib"], gpu_driver=cards["driver"], cuda=None,
                  gpu_detail=[{k: v for k, v in g.items() if k not in ("name", "vram_mib", "driver")} for g in cards["used"]])
    mc.setdefault("mixed_split", False)
    readme = f.parent / "README.md"
    if readme.exists() and not (f.parent / "README.before-rerender.md").exists():
        readme.rename(f.parent / "README.before-rerender.md")
    readme.write_text(sb.render_readme(res), encoding="utf-8")
    return f"{readme}: {', '.join(mc['gpu']) if isinstance(mc.get('gpu'), list) else mc.get('gpu')}"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for a in sys.argv[1:]:
        print(rerender(Path(a)))
