#!/usr/bin/env python3
"""MixedGPU facts for a report: the machine, both engines' builds, the run config and what the last server log says.

    python3 mixed_split/tools/mixed_info.py                    # the newest strata-*.json here, its log
    python3 mixed_split/tools/mixed_info.py --config strata-x.json [--log strata-x.log] [--out info.md] [--json]

Works without a running server, so it also describes an install that does not start. Nothing is changed and no GPU
work is started: it reads files and asks nvidia-smi, amd-smi and journalctl. Home folders, user and host names, the
Strata folder, IP addresses and keys are replaced as in tools/strata_bench.py's reports, so the output can go into an
issue as it is. tools/strata_bench.py adds the same facts to its report for a MixedGPU config.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))
import strata_bench as sb  # noqa: E402  redaction, command calls and card detection, as in the benchmark's report

# CMake cache entries that decide what an engine is (the rest is the build's own detail)
BUILD_KEYS = re.compile(r"^(?P<key>CMAKE_BUILD_TYPE|CMAKE_(HIP|CUDA)_ARCHITECTURES|CMAKE_CUDA_COMPILER|CMAKE_HIP_COMPILER_ROCM_ROOT|"
                        r"STRATA_(ENABLE_HIP|ENABLE_CUDA|MIXED_SPLIT|MMQ|PREFILL_MMQ|MMQ_KQUANTS|Q6K_EXPERTS|PORTABLE|"
                        r"ISA_FLOOR|WINDOW_MAX_T|BUILD_TESTS)):[A-Z]+=(?P<value>.*)$")
# server log lines that describe the layout, the pipeline, the caches and failures
LOG_KEEP = re.compile(r"(?i)mixed split|mixedgpu|front stage|layer split|pipeline-windows|two verifiers per stage|"
                      r"decodes serially|expert cache|non-finite|front pipeline host core|shared hand-off|"
                      r"\bERR\b|error|failed|refus|cannot|not supported")
KERNEL_KEEP = re.compile(r"(?i)NVRM|Xid|gfxhub|GCVM|page fault|Bad page|Oops|BUG:|ring .* timeout|"
                         r"amdgpu.*(error|fail|fault|timeout|reset|hang|wedged|lockup)|MES.*(fail|timeout|hang)|"
                         r"restore_userptr_worker|svm_range_restore_work")
CONFIG_OPTS = ("--front-layers", "--pipeline-windows", "--spec", "--mtp-max-t", "--spec-min-p", "--mtp-window",
               "--max-context", "--kv", "--kv-resident", "--vram-reserve-mib", "--layer-split", "--split-device",
               "--prefill", "--expert-cache")
CONFIG_FLAGS = ("--mmap-experts", "--vision", "--shared-expert-arena")


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# ------------------------------------------------------------------------------------------------ the machine
def system_facts() -> dict:
    mem = {}
    for line in read(Path("/proc/meminfo")).splitlines():
        k, _, v = line.partition(":")
        if k in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
            mem[k] = round(int(v.split()[0]) / 1048576, 1)       # GiB
    return {
        "os": f"{platform.system()} {platform.release()}",
        "distribution": next((ln.split("=", 1)[1].strip('"') for ln in read(Path("/etc/os-release")).splitlines()
                              if ln.startswith("PRETTY_NAME=")), None),
        "cpu": sb.cpu_name(), "threads": os.cpu_count(),
        "ram_gib": mem.get("MemTotal"), "ram_available_gib": mem.get("MemAvailable"),
        "swap_gib": mem.get("SwapTotal"),
        "swap_used_gib": round(mem["SwapTotal"] - mem["SwapFree"], 1) if "SwapTotal" in mem and "SwapFree" in mem else None,
        "shell_HSA_ENABLE_SDMA": os.environ.get("HSA_ENABLE_SDMA"),
        "shell_ROCM_PATH": os.environ.get("ROCM_PATH"),
        "shell_HIP_VISIBLE_DEVICES": os.environ.get("HIP_VISIBLE_DEVICES"),
        "shell_CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES"),
    }


def gpu_facts() -> dict:
    nv = sb.gpu_info_local()
    nv_cards = [g for g in nv.get("gpus") or [] if "nvidia" in g.get("name", "").lower() or g.get("pcie")]
    maxgen = sb.run_cmd(["nvidia-smi", "--query-gpu=pcie.link.gen.max,pcie.link.width.max", "--format=csv,noheader,nounits"])
    for g, ln in zip(nv_cards, [x for x in maxgen.splitlines() if x.strip()]):     # an idle card drops to gen1
        gen, width = [x.strip() for x in (ln.split(",") + [""])[:2]]
        if gen.isdigit():
            g["pcie"] = f"gen{gen} x{width or '?'} (at most; {g.get('pcie', '?')} now)"
    return {"nvidia": [{k: v for k, v in g.items() if k not in ("power_draw_w", "temp_c", "pstate")} for g in nv_cards],
            "cuda_driver_supports": nv.get("cuda"), "amd": sb.amd_cards_local()}


def rocm_facts() -> dict:
    root = Path(os.environ.get("ROCM_PATH") or "/opt/rocm")
    version = read(root / ".info" / "version").strip() or None
    if version is None:
        m = re.search(r"ROCm version:\s*(\S+)", sb.run_cmd(["amd-smi", "version"]))
        version = m.group(1) if m else None
    real = root.resolve() if root.exists() else None
    return {"ROCm folder": str(root), **({"which is": str(real)} if real and real != root else {}), "ROCm version": version}


def cuda_toolkits() -> list[str]:
    found = []
    for nvcc in sorted({*Path("/usr/local").glob("cuda*/bin/nvcc"), *(Path(p) / "nvcc" for p in os.environ.get("PATH", "").split(":") if p)}):
        if nvcc.is_file():
            m = re.search(r"release (\S+?),", sb.run_cmd([str(nvcc), "--version"]))
            found.append(f"{nvcc.parent.parent} ({m.group(1) if m else 'version not read'})")
    return list(dict.fromkeys(found))


# ------------------------------------------------------------------------------------------------ the engines
def build_facts(exe: str | None, fallback: Path) -> dict | None:
    """An engine's build: setup's BUILD.json beside it, and the CMake cache of the folder it was built in."""
    if not exe:
        return None
    exe_p = Path(exe)
    out = {"exe": exe, "exists": exe_p.is_file()}
    stamp = exe_p.parent / "BUILD.json"
    if stamp.is_file():
        try:
            meta = json.loads(read(stamp))
            out["setup_stamp"] = {k: meta.get(k) for k in ("backend", "version", "archs", "mixed_split", "isa_floor",
                                                         "vision", "vision_portable", "role") if k in meta}
        except ValueError:
            pass
    for d in (exe_p.parent, exe_p.parent.parent, fallback):
        cache = d / "CMakeCache.txt"
        if cache.is_file():
            out["cmake_cache"] = str(cache)
            out["cmake"] = {m["key"]: m["value"] for m in map(BUILD_KEYS.match, read(cache).splitlines()) if m}
            break
    commit = exe_p.parent / "BUILD_COMMIT"
    if commit.is_file():
        out["build_commit"] = read(commit).strip()
    return out


def config_facts(cfg: dict) -> dict:
    args = [str(a) for a in cfg.get("args") or []]
    opts, front_args, i = {}, [], 0
    while i < len(args):                                     # the front stage's own words are not the host's options
        a = args[i]
        if a == "--front-arg" and i + 1 < len(args):
            front_args.append(args[i + 1])
            i += 2
            continue
        if a in CONFIG_OPTS and i + 1 < len(args):
            opts[a] = args[i + 1]
            i += 2
            continue
        if a in CONFIG_FLAGS:
            opts[a] = True
        i += 1
    return {"model_name": cfg.get("model_name"), "backend": cfg.get("backend"), "gpu": cfg.get("gpu"),
            "layer_split": cfg.get("layer_split"), "parallel": cfg.get("parallel"), "port": cfg.get("port"),
            "mixedgpu": "--front-exe" in args, "options": opts, "front_args": front_args,
            "env": cfg.get("env") or {}, "lib_dirs": cfg.get("lib_dirs")}


def launch_check(cfg: dict) -> str:
    try:
        import check_launch  # noqa: PLC0415  (mixed_split/tools)
        check_launch.check_config(cfg)
        return "passed"
    except ValueError as e:
        return f"refused: {e}"
    except Exception as e:                                  # noqa: BLE001 - the check's own trouble is a fact too
        return f"could not run: {type(e).__name__}: {e}"


# ------------------------------------------------------------------------------------------------ the logs
def log_facts(path: Path | None, tail: int = 40) -> dict | None:
    if path is None or not path.is_file():
        return None
    lines = read(path).splitlines()
    starts_at = [i for i, ln in enumerate(lines) if "engine started:" in ln]
    starts = len(starts_at)
    lines = lines[starts_at[-1]:] if starts_at else lines        # the newest server start only
    serial = {}
    for ln in lines:
        m = re.search(r"a request with (.+?) decodes serially", ln)
        if m:
            serial[m.group(1)] = serial.get(m.group(1), 0) + 1
    return {"path": str(path), "lines": len(lines), "server_starts": starts, "serial_decode_notices": serial,
            "key_lines": [ln for ln in lines if LOG_KEEP.search(ln) and "hit rate" not in ln][-120:],
            "hit_rates": [float(m.group(1)) for m in (re.search(r"decode expert cache hit rate: ([\d.]+)%", ln) for ln in lines) if m], "last_lines": lines[-tail:]}


def kernel_facts(limit: int = 60) -> list[str]:
    out = sb.run_cmd(["journalctl", "-k", "-b", "--no-pager", "-o", "short-iso"], timeout=20)
    lines = [ln for ln in out.splitlines() if KERNEL_KEEP.search(ln)]
    return [re.sub(r"^(\S+)\s+\S+\s+kernel:", r"\1 kernel:", ln) for ln in lines[-limit:]]   # the host name dropped


def git_facts() -> dict:
    def g(*a):
        try:
            r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, timeout=15)
            return r.stdout.strip() if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None
    return {"commit": g("rev-parse", "--short=10", "HEAD"), "branch": g("rev-parse", "--abbrev-ref", "HEAD"),
            "describe": g("describe", "--tags", "--always"), "changed_files": len((g("status", "--porcelain", "--untracked-files=no") or "").splitlines())}


# ------------------------------------------------------------------------------------------------ together
def newest_config() -> Path | None:
    found = sb.find_configs(ROOT)
    return found[0] if found else None


def load_config(config: Path | None) -> dict:
    if config is not None and config.is_file():
        try:
            c = json.loads(read(config))
            return c if isinstance(c, dict) else {}
        except ValueError:
            pass
    return {}


def collect(config: Path | None = None, log: Path | None = None, kernel: bool = True, cfg: dict | None = None) -> dict:
    cfg = cfg if cfg is not None else load_config(config)
    args = [str(a) for a in cfg.get("args") or []]
    front = next((args[i + 1] for i, a in enumerate(args) if a == "--front-exe" and i + 1 < len(args)), None)
    if log is None and cfg.get("log"):
        log = Path(cfg["log"])
        if not log.is_absolute():
            log = Path(cfg.get("cwd") or ROOT) / log
    return {
        "tool": "mixed_split/tools/mixed_info.py", "git": git_facts(), "system": system_facts(), "gpus": gpu_facts(),
        "rocm": rocm_facts(), "cuda_toolkits": cuda_toolkits(),
        "config_file": str(config) if config else None, "config": config_facts(cfg) if cfg else None,
        "launch_check": launch_check(cfg) if cfg else None,
        "host_engine": build_facts(cfg.get("exe"), ROOT / "build-hip") if cfg else None,
        "front_engine": build_facts(front, ROOT / "build-front-cuda"),
        "server_log": log_facts(log), "kernel": kernel_facts() if kernel else None,
    }


def section(title: str, rows) -> list[str]:
    return [f"## {title}", ""] + rows + [""]


def kv(d: dict | None) -> list[str]:
    return [f"- {k}: {v}" for k, v in (d or {}).items() if v not in (None, "", [], {})] or ["- (not found)"]


def render(info: dict) -> str:
    L = ["# MixedGPU info", "",
         f"`{info['tool']}`, commit {info['git'].get('commit')} ({info['git'].get('describe')}, "
         f"changed files: {info['git'].get('changed_files')}). Paths, names and keys are replaced.", ""]
    s = info["system"]
    L += section("System", kv(s))
    g = info["gpus"]
    rows = [f"- NVIDIA: {c.get('name')}, {c.get('vram_mib')} MiB, driver {c.get('driver')}, PCIe {c.get('pcie', '?')}"
            for c in g["nvidia"]] or ["- NVIDIA: none found (nvidia-smi)"]
    rows += [f"- AMD: {c.get('name')}, {c.get('vram_mib')} MiB, driver {c.get('driver')}, PCIe {c.get('pcie', '?')}"
             for c in g["amd"]] or ["- AMD: none found (amd-smi)"]
    rows += [f"- CUDA supported by the driver: {g.get('cuda_driver_supports')}"]
    L += section("Graphics cards", rows)
    L += section("Toolkits", kv(info["rocm"]) + [f"- CUDA toolkit: {t}" for t in info["cuda_toolkits"]])
    if info["config"]:
        c = info["config"]
        L += section(f"Run config ({Path(info['config_file']).name if info.get('config_file') else 'given'})",
                     kv({k: v for k, v in c.items() if k not in ("options", "env")}) +
                     [f"- option {k}: {v}" for k, v in c["options"].items()] +
                     [f"- env {k}={v}" for k, v in c["env"].items()] +
                     [f"- launch check: {info['launch_check']}"])
    for name, key in (("Host engine (HIP)", "host_engine"), ("Front-stage engine (CUDA)", "front_engine")):
        e = info.get(key)
        if e:
            L += section(name, kv({k: v for k, v in e.items() if k not in ("cmake", "setup_stamp")}) +
                         ([f"- setup: {e['setup_stamp']}"] if e.get("setup_stamp") else []) +
                         [f"- {k} = {v}" for k, v in (e.get("cmake") or {}).items()])
    lg = info.get("server_log")
    if lg:
        L += section("Server log", [f"- {lg['server_starts']} server starts in the log; below: the newest start, {lg['lines']} lines",
                                    f"- serial-decode notices (once per server start and reason): {lg['serial_decode_notices'] or 'none'}",
                                    f"- decode expert cache hit rate over {len(lg['hit_rates'])} requests: "
                                    + (f"lowest {min(lg['hit_rates'])}%, median {sorted(lg['hit_rates'])[len(lg['hit_rates']) // 2]}%"
                                       if lg['hit_rates'] else "none logged"),
                                    "", "Layout, pipeline, caches and errors:", "", "```text", *lg["key_lines"], "```",
                                    "", "Last lines:", "", "```text", *lg["last_lines"], "```"])
    if info.get("kernel") is not None:
        L += section("Kernel lines (this boot: GPU faults, timeouts, resets and the amdgpu work-queue warnings)",
                     ["```text", *(info["kernel"] or ["(none, or journalctl not readable)"]), "```"])
    return "\n".join(L).rstrip() + "\n"


def bench_section(cfg: dict) -> list[str]:
    """tools/strata_bench.py's report, for a MixedGPU config: both engines' builds, the toolkits and what the server log
    says about the layout, the pipeline, the caches and serial decoding (the report's own redaction applies)."""
    info = collect(cfg=cfg, kernel=False)
    L = ["## MixedGPU", ""]
    for name, key in (("host engine (HIP)", "host_engine"), ("front-stage engine (CUDA)", "front_engine")):
        e = info.get(key) or {}
        opts = ", ".join(f"{k}={v}" for k, v in (e.get("cmake") or {}).items()) or \
            (str(e.get("setup_stamp")) if e.get("setup_stamp") else "build options not found")
        L.append(f"- {name}: {opts}")
    r = info["rocm"]
    L.append(f"- ROCm {r.get('ROCm version') or 'version not read'}; CUDA toolkits: {', '.join(info['cuda_toolkits']) or 'not found'}")
    c = info.get("config") or {}
    L.append("- options: " + ", ".join(f"{k} {v}" for k, v in c.get("options", {}).items())
             + (f"; front stage: {' '.join(c.get('front_args'))}" if c.get("front_args") else ""))
    lg = info.get("server_log")
    if lg:
        L.append(f"- serial-decode notices: {lg['serial_decode_notices'] or 'none'}")
        summary = layout_summary(lg["key_lines"], cfg, info)
        if summary:
            L += ["", "```text", *summary, "```",
                  "", "From the server log of this start; the full lines are in `engine-log-excerpt.txt`."]
    return L + [""]


def layout_summary(lines: list[str], cfg: dict, info: dict) -> list[str]:
    """Which card runs which layers, each card's expert cache, the hand-off memory and the decode mode, from the newest
    start's log lines.  The HIP process's log calls its own cards CUDA0, CUDA1, ... (Strata's HIP build reuses the CUDA
    code); here they are named as AMD cards."""
    def card(kind: str, i: int) -> str:
        cards = (info.get("gpus") or {}).get(kind) or []
        if kind == "amd":
            sel = cfg.get("gpu")
            sel = sel if isinstance(sel, list) else [sel] if isinstance(sel, int) else list(range(len(cards)))
            i = sel[i] if i < len(sel) else i
        name = cards[i]["name"] if i < len(cards) and cards[i].get("name") else ("NVIDIA card" if kind == "nvidia" else "AMD card")
        return name.replace("NVIDIA GeForce ", "").replace("AMD Radeon ", "Radeon ")
    caches = [(int(m.group(1)), m.group(2)) for m in (re.search(r"expert cache (\d+) slots, ([\d.]+) GiB of VRAM", ln) for ln in lines) if m]
    front = re.search(r"front stage started .*?: layers (\d+)-(\d+) there", "\n".join(lines))
    if not front or not caches:
        return []
    fa, fb = int(front.group(1)), int(front.group(2))
    later = {int(m.group(1)): (m.group(2), int(m.group(3)), m.group(4)) for m in
             (re.search(r"layer split: CUDA(\d+) runs layers (\d+-\d+), expert cache (\d+) slots \(([\d.]+) GiB\)", ln) for ln in lines) if m}
    first = {int(m.group(1)): m.group(2) for m in (re.search(r"layer split: CUDA(\d+) runs layers (\d+-\d+)$", ln) for ln in lines) if m}
    head = re.search(r"session \[\d+, (\d+)\) and the head", "\n".join(lines))
    n_layers = int(head.group(1)) if head else None
    nv_idx = 0
    fargs = [str(x) for x in cfg.get("args") or []]
    for i, x in enumerate(fargs[:-2]):
        if x == "--front-arg" and fargs[i + 1] == "--gpu" and fargs[i + 2] == "--front-arg" and i + 3 < len(fargs):
            nv_idx = int(fargs[i + 3]) if fargs[i + 3].isdigit() else 0
    rows = [(f"layers {fa}-{fb}", f"{card('nvidia', nv_idx)} (CUDA front stage)", caches[0])]
    host_cache = caches[1] if len(caches) > 1 else None
    if later or first:                                          # the AMD cards share the rest (vanilla's layer split)
        for i in sorted({*first, *later}):
            if i in later:
                rng, slots, gib = later[i]
                rows.append((f"layers {rng}", f"{card('amd', i)} #{i + 1} (HIP)", (slots, gib)))
            else:
                rows.append((f"layers {first[i]}", f"{card('amd', i)} #{i + 1} (HIP)", host_cache))
    else:                                                       # one AMD card holds the rest
        rows.append((f"layers {fb + 1}-{(n_layers - 1) if n_layers else 'end'}", f"{card('amd', 0)} (HIP)", host_cache))
    rows[-1] = (rows[-1][0], rows[-1][1] + " + output head", rows[-1][2])
    w1, w2 = max(len(r[0]) for r in rows), max(len(r[1]) for r in rows)
    out = []
    for n, (lay, who, cache) in enumerate(rows):
        c = f"expert cache {cache[0]:,} slots ({float(cache[1]):.1f} GiB)" if cache else "expert cache: not in the log"
        out.append(f"{'Layout:' if n == 0 else '':<10}{lay:<{w1}}  {who:<{w2}}  {c}")
    hand = re.search(r"shared hand-off memory ([\d.]+ MiB) \((\d+) window rows, (\d+) prompt rows\)", "\n".join(lines))
    if hand:
        out.append(f"{'Hand-off:':<10}{hand.group(1)} shared memory ({hand.group(2)} window rows, {int(hand.group(3)):,} prompt rows)")
    pw = (info.get("config") or {}).get("options", {}).get("--pipeline-windows")
    pipelined = any("two verifiers per stage" in ln for ln in lines) or str(pw) not in ("None", "0", "")
    serial = sum(1 for ln in lines if "decodes serially" in ln)
    out.append(f"{'Decode:':<10}" + (f"pipelined windows (--pipeline-windows {pw})" if pipelined else "serial windows (--pipeline-windows 0)")
               + (f"; requests with repetition penalties decode serially ({serial} notice{'s' if serial != 1 else ''})" if pipelined and serial else ""))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", type=Path, help="the run config (default: the newest strata-*.json in this checkout)")
    ap.add_argument("--log", type=Path, help="the server log (default: the config's \"log\")")
    ap.add_argument("--out", type=Path, help="write the report here (default: print it)")
    ap.add_argument("--json", action="store_true", help="JSON instead of Markdown")
    ap.add_argument("--no-kernel", action="store_true", help="leave out the kernel lines")
    a = ap.parse_args()
    config = a.config or newest_config()
    info = collect(config, a.log, kernel=not a.no_kernel)
    red = sb.redactor()
    text = json.dumps(sb.redact_obj(info, red), indent=1) if a.json else red(render(info))
    if a.out:
        a.out.write_text(text, encoding="utf-8")
        print(f"written: {a.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
