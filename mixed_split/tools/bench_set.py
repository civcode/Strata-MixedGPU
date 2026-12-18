#!/usr/bin/env python3
"""Run tools/strata_bench.py on a set of run configs, one after the other, with the project's rules built in, so a
turn cannot forget one (reports 0107-0109):

- each config is copied to OUT/configs/NAME.json with "HSA_ENABLE_SDMA": "0" in its "env" (the first rule; another
  value is refused) and "drafting": "mtp" (the Human User, 2026-12-17: MTP in every benchmark);
- each benchmark runs from the checkout that owns its config (its .venv, its tools/strata_bench.py, which must stop
  the server cooperatively), with HSA_ENABLE_SDMA=0 in the environment too;
- before and after each run, mixed_split/tools/after_run.py's check; a symptom stops the set (exit 1); a check that
  cannot run is tried once more and then stops the set as a tool error (exit 2), not as a symptom.

    python3 mixed_split/tools/bench_set.py --out out/handoff-NNNN --bench "--runs 5 --long 64k,128k" \\
        2xr9700=out/handoff-NNNN/hip:out/handoff-NNNN/configs-src/2xr9700.json  [NAME=CHECKOUT:CONFIG ...]

Results: OUT/results/NAME/ (the benchmark's README.md and results.json), OUT/kernel-NAME.log, OUT/summary.md.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import after_run  # noqa: E402
import mixed_split_common as msc  # noqa: E402

COOPERATIVE_MARK = "never SIGKILL a GPU process"     # in a strata_bench.py whose stop_server is cooperative


def prepare(name: str, checkout: Path, src: Path, out: Path, sdma_on: bool = False) -> Path:
    cfg = json.loads(src.read_text(encoding="utf-8-sig"))
    if sdma_on:                                         # only with --sdma-on NAME and --override (main checks)
        cfg.setdefault("env", {})["HSA_ENABLE_SDMA"] = "1"
    else:
        msc.force_sdma_off(cfg.setdefault("env", {}))
    cfg["drafting"] = "mtp"
    exe = Path(cfg.get("exe") or "")
    if not (exe if exe.is_absolute() else checkout / exe).exists():
        raise SystemExit(f"{name}: the engine {exe} is not there (relative paths are taken from {checkout})")
    dst = out / "configs" / f"{name}.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    return dst.resolve()


def bench(checkout: Path, cfg: Path, args: list, res: Path, sdma_on: bool = False) -> int:
    py = checkout / ".venv" / "bin" / "python"
    tool = checkout / "tools" / "strata_bench.py"
    if COOPERATIVE_MARK not in tool.read_text(encoding="utf-8"):
        raise SystemExit(f"{tool} still stops its server with SIGKILL: update that checkout to this commit first")
    cmd = [str(py if py.exists() else sys.executable), str(tool), "--config", str(cfg), *args, "--out", str(res)]
    msc.reset_ignored_signals()
    env = dict(os.environ)
    if sdma_on:
        env["HSA_ENABLE_SDMA"] = "1"
    else:
        msc.force_sdma_off(env)
    p = subprocess.Popen(cmd, cwd=checkout, env=env)
    try:
        return p.wait()                                  # no timeout: a killing timeout is not allowed
    except KeyboardInterrupt:
        rc = msc.stop_cooperatively(p)
        raise SystemExit(f"interrupted; the benchmark {'ended' if rc is not None else 'is still running: start nothing'}")


def check_end(state: dict) -> tuple[list, list]:
    for attempt in (1, 2):
        try:
            return after_run.end(state)
        except after_run.CheckError as e:
            print(f"check error ({attempt}/2): {e}", file=sys.stderr)
            if attempt == 2:
                raise
            time.sleep(10)
    return [], []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--bench", default="--runs 5 --long 64k,128k", help="strata_bench.py's options (default: %(default)s)")
    ap.add_argument("--dry-run", action="store_true", help="write the configs and print the plan; no runs")
    ap.add_argument("--sdma-on", default="", metavar="NAMES",
                    help="comma-separated runs with HSA_ENABLE_SDMA=1, against the first rule: only with --override")
    ap.add_argument("--override", help="--sdma-on: the Human User's instruction, quoted (written to OUT/override.txt)")
    ap.add_argument("runs", nargs="+", metavar="NAME=CHECKOUT:CONFIG")
    a = ap.parse_args()
    args = shlex.split(a.bench)
    on = {x for x in a.sdma_on.split(",") if x}
    if on:
        if not (a.override or "").strip():
            raise SystemExit("--sdma-on needs --override: the Human User's explicit instruction, quoted")
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "override.txt").write_text(a.override.strip() + "\n", encoding="utf-8")
    plan = []
    for spec in a.runs:
        name, rest = spec.split("=", 1)
        checkout, src = rest.split(":", 1)
        plan.append((name, Path(checkout).resolve(), prepare(name, Path(checkout).resolve(), Path(src), a.out, name in on)))
    for name, checkout, cfg in plan:
        print(f"{name}: {cfg} from {checkout}")
    if a.dry_run:
        return 0
    rows = []
    for name, checkout, cfg in plan:
        try:
            state = after_run.begin()
        except after_run.CheckError as e:
            print(f"{name}: the check before the run could not run: {e}; stopping (a tool error, not a symptom)")
            return 2
        res = (a.out / "results" / name).resolve()
        t0 = time.time()
        rc = bench(checkout, cfg, args, res, name in on)
        mins = (time.time() - t0) / 60
        try:
            found, kern = check_end(state)
        except after_run.CheckError as e:
            rows.append((name, rc, mins, f"check could not run: {e}"))
            print(f"{name}: the after-run check could not run twice; stopping (a tool error, not a symptom)")
            break
        (a.out / f"kernel-{name}.log").write_text("\n".join(kern) + ("\n" if kern else ""), encoding="utf-8")
        rows.append((name, rc, mins, "; ".join(found) or "normal"))
        print(f"{name}: exit {rc}, {mins:.1f} min, after-run check: {rows[-1][3]}")
        if found:
            print("ABNORMAL: no further GPU runs this turn")
            break
    md = ["| Run | Benchmark exit | Minutes | After-run check |", "|---|---:|---:|---|"]
    md += [f"| {n} | {rc} | {m:.1f} | {c} |" for n, rc, m, c in rows]
    (a.out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    if rows and rows[-1][3].startswith("check could not run"):
        return 2
    return 1 if rows and rows[-1][3] != "normal" else 0


if __name__ == "__main__":
    sys.exit(main())
