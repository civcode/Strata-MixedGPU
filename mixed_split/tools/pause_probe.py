#!/usr/bin/env python3
"""Why does the AMD driver pause the GPU? Sample once a second what the kernel does with memory (/proc/vmstat) beside
each engine's paused time (the amdgpu driver's /sys/class/kfd/kfd/proc/<pid>/stats_<gpu>/evicted_ms, the counter the
engine reports as a driver pause: KFD stops a process's GPU queues while the kernel moves, reclaims or swaps pages the
GPU maps from host memory). Then line the pauses up with the memory events of the same seconds.

    python3 mixed_split/tools/pause_probe.py sample --out FILE.jsonl   # until SIGINT/SIGTERM; bench_set.py --probe runs it
    python3 mixed_split/tools/pause_probe.py report FILE.jsonl [...]  # the pauses and what moved in those seconds

No GPU work; reads only /proc and /sys. Also records the machine's settings that decide page moves (THP, compaction,
swappiness, memlock limit).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import signal
import sys
import time
from pathlib import Path

KFD = "/sys/class/kfd/kfd/proc"
# the counters that say the kernel moved, collapsed, compacted, swapped or reclaimed pages
VMSTAT_KEYS = ("compact_stall", "compact_success", "compact_fail", "compact_migrate_scanned", "compact_daemon_wake",
               "compact_daemon_migrate_scanned", "pgmigrate_success", "pgmigrate_fail", "thp_collapse_alloc",
               "thp_fault_alloc", "thp_split_page", "thp_migration_success", "pswpin", "pswpout", "pgscan_kswapd",
               "pgscan_direct", "pgsteal_kswapd", "pgsteal_direct", "numa_pages_migrated", "numa_hint_faults",
               "workingset_refault_anon", "workingset_refault_file", "drop_pagecache", "nr_shmem", "nr_mlock")
SETTINGS = ("/sys/kernel/mm/transparent_hugepage/enabled", "/sys/kernel/mm/transparent_hugepage/defrag",
            "/sys/kernel/mm/transparent_hugepage/shmem_enabled",
            "/sys/kernel/mm/transparent_hugepage/khugepaged/defrag", "/proc/sys/vm/compaction_proactiveness",
            "/proc/sys/vm/swappiness", "/proc/sys/vm/watermark_scale_factor", "/proc/sys/kernel/numa_balancing",
            "/proc/sys/vm/extfrag_threshold")


def vmstat() -> dict:
    out = {}
    try:
        for ln in Path("/proc/vmstat").read_text().splitlines():
            k, v = ln.split()
            if k in VMSTAT_KEYS:
                out[k] = int(v)
    except OSError:
        pass
    return out


def engines() -> dict:
    """pid -> summed evicted_ms over its GPUs, for every process the KFD driver knows (the HIP engines)."""
    out = {}
    for d in glob.glob(f"{KFD}/*"):
        pid = os.path.basename(d)
        if not pid.isdigit():
            continue
        total, ok = 0, False
        for f in glob.glob(f"{d}/stats_*/evicted_ms"):
            try:
                total += int(Path(f).read_text().strip())
                ok = True
            except (OSError, ValueError):
                pass
        if ok:
            try:
                name = os.path.basename(os.readlink(f"/proc/{pid}/exe"))
            except OSError:
                name = "?"
            out[pid] = {"evicted_ms": total, "exe": name}
    return out


def settings() -> dict:
    out = {}
    for p in SETTINGS:
        try:
            out[p] = Path(p).read_text().strip()
        except OSError:
            out[p] = None
    try:
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_MEMLOCK)
        out["RLIMIT_MEMLOCK"] = [soft, hard]
    except Exception:                                   # noqa: BLE001
        pass
    return out


def sample(out: Path, interval: float = 1.0) -> int:
    stop = {"now": False}
    signal.signal(signal.SIGINT, lambda *_: stop.update(now=True))
    signal.signal(signal.SIGTERM, lambda *_: stop.update(now=True))
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(json.dumps({"settings": settings(), "t": time.time()}) + "\n")
        while not stop["now"]:
            f.write(json.dumps({"t": round(time.time(), 2), "vm": vmstat(), "kfd": engines()}) + "\n")
            f.flush()
            time.sleep(interval)
    return 0


def report(files: list) -> str:
    lines = []
    for fn in files:
        rows = [json.loads(x) for x in Path(fn).read_text().splitlines() if x.strip()]
        head, rows = (rows[0], rows[1:]) if rows and "settings" in rows[0] else ({}, rows)
        lines.append(f"## {fn}")
        if head:
            lines.append("settings: " + json.dumps(head["settings"]))
        pauses, totals = [], {}
        for a, b in zip(rows, rows[1:]):
            for pid, e in b["kfd"].items():
                prev = a["kfd"].get(pid)
                if prev is None:
                    continue
                d = e["evicted_ms"] - prev["evicted_ms"]
                if d > 0:
                    vm = {k: b["vm"].get(k, 0) - a["vm"].get(k, 0) for k in VMSTAT_KEYS if k in b["vm"]}
                    pauses.append((b["t"], pid, d, {k: v for k, v in vm.items() if v}))
        quiet = [{k: b["vm"].get(k, 0) - a["vm"].get(k, 0) for k in VMSTAT_KEYS if k in b["vm"]}
                 for a, b in zip(rows, rows[1:]) if not any(
                     e["evicted_ms"] > a["kfd"].get(p, e)["evicted_ms"] for p, e in b["kfd"].items())]
        lines.append(f"seconds sampled: {len(rows)}; seconds with a pause: {len(pauses)}; "
                     f"paused ms in all: {sum(p[2] for p in pauses)}")
        for t, pid, d, vm in pauses:
            lines.append(f"- {time.strftime('%H:%M:%S', time.localtime(t))} pid {pid}: +{d} ms; " + json.dumps(vm))
        if quiet:
            share = {k: sum(1 for q in quiet if q.get(k)) / len(quiet) for k in VMSTAT_KEYS}
            lines.append("share of seconds WITHOUT a pause in which each counter moved: " +
                         json.dumps({k: round(v, 3) for k, v in share.items() if v}))
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--interval", type=float, default=1.0)
    r = sub.add_parser("report")
    r.add_argument("files", nargs="+")
    a = ap.parse_args()
    if a.cmd == "sample":
        return sample(a.out, a.interval)
    print(report(a.files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
