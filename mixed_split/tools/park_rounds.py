#!/usr/bin/env python3
"""Run a list of park_stress.py rounds one after the other, unattended, as ONE process that is started detached, so no
command timeout of the calling agent can end a round (report 0112: the agent's tool timeout ended a round and its
server). It is started once and then only watched:

    setsid nohup python3 mixed_split/tools/park_rounds.py --plan PLAN.json --out out/handoff-NNNN \\
        > out/handoff-NNNN/rounds.out 2>&1 < /dev/null &
    cat out/handoff-NNNN/rounds-status.json            # poll this

PLAN.json: {"common": [options for every round], "rounds": [{"name": "...", "args": [options]}, ...]}. Each round
gets --out OUT/NAME. After each round, park_stress's exit code decides:
  0 clean, or 3 non-finite logits (a finding): next round;
  1 a kernel symptom or the after-run check: stop all rounds (safety stop);
  2 a tool error: stop all rounds (nobody can fix it unattended).
Before the first round, after_run.py's check must find the machine normal (no leftovers). Stop the whole set
cooperatively with SIGINT to this process: it passes SIGINT to the running round and waits for its cleanup.
"""
from __future__ import annotations

import argparse
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import after_run  # noqa: E402
import mixed_split_common as msc  # noqa: E402

MEANING = {0: "clean", 1: "safety stop", 2: "tool error", 3: "non-finite logits (a finding)"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    plan = json.loads(a.plan.read_text(encoding="utf-8"))
    a.out.mkdir(parents=True, exist_ok=True)
    status_f = a.out / "rounds-status.json"
    status = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "rounds": [], "running": None, "finished": None}

    def save():
        status_f.write_text(json.dumps(status, indent=1), encoding="utf-8")

    for name in [r["name"] for r in plan["rounds"]]:
        if (a.out / name).exists():
            raise SystemExit(f"{a.out / name} exists already: rename it first (no round overwrites another)")
    left = after_run.leftovers()
    if left:
        status["finished"] = f"not started: still running before the first round: {left}"
        save()
        return 1
    stop = {"asked": False}
    child = {"p": None}

    def on_int(signum, frame):
        stop["asked"] = True
        if child["p"] is not None and child["p"].poll() is None:
            child["p"].send_signal(signal.SIGINT)        # park_stress stops its server cooperatively
    signal.signal(signal.SIGINT, on_int)
    signal.signal(signal.SIGTERM, on_int)
    msc.reset_ignored_signals()
    rc_all = 0
    for r in plan["rounds"]:
        if stop["asked"]:
            break
        cmd = [sys.executable, str(HERE / "park_stress.py"), *plan.get("common", []), *r.get("args", []),
               "--out", str(a.out / r["name"])]
        status["running"] = {"name": r["name"], "since": time.strftime("%Y-%m-%d %H:%M:%S")}
        save()
        with open(a.out / f"{r['name']}.out", "w", encoding="utf-8") as log:
            child["p"] = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
            while True:
                try:
                    rc = child["p"].wait()
                    break
                except KeyboardInterrupt:
                    continue                               # on_int has passed SIGINT on; keep waiting for its cleanup
        status["rounds"].append({"name": r["name"], "exit": rc, "meaning": MEANING.get(rc, "unexpected"),
                                 "ended": time.strftime("%Y-%m-%d %H:%M:%S")})
        status["running"] = None
        save()
        if rc in (1, 2) or rc not in MEANING:
            rc_all = rc if rc in (1, 2) else 2
            break
    status["finished"] = ("stopped on request" if stop["asked"] else
                          f"stopped: {status['rounds'][-1]['name']}, {status['rounds'][-1]['meaning']}" if rc_all else
                          "all rounds ran")
    save()
    return rc_all


if __name__ == "__main__":
    sys.exit(main())
