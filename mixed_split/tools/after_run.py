#!/usr/bin/env python3
"""The after-run check of .ai/PROJECT.md, as one tool, so no turn writes its own: the cards still there, the machine
not restarted, nothing left running, no new kernel errors from the GPU drivers, the bus or storage since the run began.

    python3 mixed_split/tools/after_run.py begin --state out/handoff-NNNN/run.state
    ... the run ...
    python3 mixed_split/tools/after_run.py end --state out/handoff-NNNN/run.state [--log out/handoff-NNNN/kernel.log]

Exit codes: 0 normal; 1 abnormal (a symptom: no further GPU runs this turn); 2 the check itself could not run (a tool
error, not a symptom: fix the cause and run `end` again; it reads the same state). No GPU.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

KERNEL_SCOPE = re.compile(r"(?i)amdgpu|amdkfd|kfd|drm|NVRM|nvidia|Xid|pcieport|AER|PCIe Bus Error|nvme|blk_update|"
                          r"I/O error|BUG:|Oops|general protection|page fault|gfxhub|GCVM|Bad page|rcu.*stall")
# display-engine register waits on the AMD card that drives the desktop: logged on every mode set, not a fault
NOT_ABNORMAL = re.compile(r"REG_WAIT timeout.*(optc|dcn|dce|hubp)|(optc|dcn|dce|hubp).*REG_WAIT timeout")
SINCE_FMT = "%Y-%m-%d %H:%M:%S"            # the form journalctl --since takes


class CheckError(RuntimeError):
    """A check that could not run: a tool error, not a symptom."""


def run(cmd: list) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise CheckError(f"{cmd[0]}: {e}") from e
    if r.returncode != 0:
        raise CheckError(f"{' '.join(cmd[:3])} ...: exit {r.returncode}: {r.stderr.strip()[:300]}")
    return r.stdout


def devices() -> dict:
    nv = len([ln for ln in run(["nvidia-smi", "-L"]).splitlines() if ln.startswith("GPU ")])
    amd = len(re.findall(r"(?m)^GPU:\s*\d+", run(["amd-smi", "list"])))
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return {"nvidia": nv, "amd": amd, "boot_id": boot}


def own_tree() -> set:
    """This process and its ancestors: a shell whose command line names the server is not a leftover (report 0107)."""
    pids, p = set(), os.getpid()
    while p > 1:
        pids.add(p)
        try:
            p = int(Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return pids


def leftovers() -> list:
    """Engines (the `strata` executables) and servers (python running serve/server.py), by argv, not by a substring
    of a command line."""
    out, mine = [], own_tree()
    for d in os.listdir("/proc"):
        if not d.isdigit() or int(d) in mine:
            continue
        try:
            argv = Path(f"/proc/{d}/cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        argv = [a.decode(errors="replace") for a in argv if a]
        if not argv:
            continue
        exe = os.path.basename(argv[0])
        if exe == "strata" or exe.startswith("strata-vision"):
            out.append(f"engine pid {d}: {argv[0]}")
        elif exe.startswith("python") and any(a.endswith("serve/server.py") for a in argv[1:3]):
            out.append(f"server pid {d}")
    return out


def kernel_errors(since: str) -> list:
    lines = run(["journalctl", "-k", "-p", "err", "--since", since, "--no-pager", "-o", "short-iso"]).splitlines()
    return [ln for ln in lines if KERNEL_SCOPE.search(ln) and not NOT_ABNORMAL.search(ln)]


def begin() -> dict:
    return {"since": datetime.datetime.now().strftime(SINCE_FMT), **devices()}


def stalls(samples: list, min_seconds: float = 10.0) -> list:
    """Stretches of a run where an AMD card shows 95% busy or more at 50-125 W (real work draws 170-390 W) while the NVIDIA cards
    and the CPU idle: a GPU that waits for something that does not come (report 0168: 32 s with SDMA on, no kernel
    line).  `samples`: system_probe.py's, one dict per reading.  -> one line each."""
    out, run = [], []
    for x in [*samples, None]:
        hit = None
        if x and (x.get("cpu") if x.get("cpu") is not None else 100) < 15:
            gpus = x.get("gpu") or []
            if all((g.get("busy") or 0) < 5 for g in gpus if g["name"].startswith("nvidia")):
                hit = next((g for g in gpus if g["name"].startswith("amd") and (g.get("busy") or 0) >= 95
                            and 50 <= (g.get("w") or 0) <= 125), None)
        if hit:
            run.append((x["t"], hit["name"], hit["w"]))
            continue
        if run and run[-1][0] - run[0][0] >= min_seconds:
            at = datetime.datetime.fromtimestamp(run[0][0]).strftime("%H:%M:%S")
            out.append(f"GPU stall: {run[0][1]} busy at {sum(r[2] for r in run) / len(run):.0f} W for "
                       f"{run[-1][0] - run[0][0]:.0f} s from {at}, the other card and the CPU idle")
        run = []
    return out


def end(before: dict) -> tuple[list, list]:
    """(symptoms, every kernel error line in scope)."""
    found, now = [], devices()
    if now["boot_id"] != before["boot_id"]:
        found.append("the machine restarted during the run (boot ID changed)")
    for k in ("nvidia", "amd"):
        if now[k] < before[k]:
            found.append(f"{k} cards: {now[k]} now, {before[k]} before the run")
    found += [f"still running: {x}" for x in leftovers()]
    kern = kernel_errors(before["since"])
    found += [f"kernel: {x}" for x in kern]
    return found, kern


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["begin", "end"])
    ap.add_argument("--state", type=Path, required=True, help="the file begin writes and end reads")
    ap.add_argument("--log", type=Path, help="end: write the kernel lines in scope here")
    a = ap.parse_args()
    try:
        if a.step == "begin":
            st = begin()
            a.state.parent.mkdir(parents=True, exist_ok=True)
            a.state.write_text(json.dumps(st), encoding="utf-8")
            print(f"begin: {st['nvidia']} NVIDIA, {st['amd']} AMD cards, since {st['since']}")
            return 0
        found, kern = end(json.loads(a.state.read_text(encoding="utf-8")))
    except CheckError as e:
        print(f"CHECK ERROR (not a symptom; fix the cause and run `end` again): {e}", file=sys.stderr)
        return 2
    if a.log:
        a.log.parent.mkdir(parents=True, exist_ok=True)
        a.log.write_text("\n".join(kern) + ("\n" if kern else ""), encoding="utf-8")
    if found:
        print("ABNORMAL: no further GPU runs this turn")
        for x in found:
            print("  " + x)
        return 1
    print("normal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
