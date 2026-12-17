#!/usr/bin/env python3
"""Prompt-chunk sweep for the mixed split: tools/strata_bench.py --long on variants of one run config, in alternating
order (round 1: every variant, round 2: every variant, ...), each run from a fresh server start, with the
abnormal-state check of .ai/PROJECT.md after every run.  Writes the variants' configs, the benchmark folders and a
summary (summary.md, summary.json) under --out.

Variants (`--only` picks some):
  2-auto, 2-auto32k, 2-16k, 2-auto32k-fl12   NVIDIA + the AMD cards of --two: --prefill auto | auto:32768 | 16384 |
                                             auto:32768 with --front-layers 12
  1-auto, 1-8k, 1-16k, 1-auto8k, 1-auto16k   NVIDIA + one AMD card (--one, or --two's first AMD card, no layer split,
                                             --pipeline-windows 0): --prefill auto | 8192 | 16384 | auto:8192 |
                                             auto:16384 (auto:N lends the chunk's buffers from the expert cache, a fixed
                                             N takes them from it for good)
  hip-1                                      the same AMD card alone (the 1-auto config without the front stage)
  hip-2                                      the AMD cards of --two alone (vanilla's layer split, no front stage)

  python3 mixed_split/tools/chunk_sweep.py --two strata-iq3_xxs.json --out out/handoff-0102 [--rounds 3] [--dry-run]
"""
import argparse, copy, datetime, json, os, re, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import mixed_split_common as msc  # noqa: E402

FRONT_OPTS = {"--front-exe": 1, "--front-layers": 1, "--front-arg": 1}
# display-engine timeouts of a monitor output's timing controller: not the compute or memory path (.ai/PROJECT.md)
NOT_ABNORMAL = re.compile(r"REG_WAIT timeout.*(optc|dcn|dce|hubp)|(optc|dcn|dce|hubp).*REG_WAIT timeout")
KERNEL_SCOPE = re.compile(r"(?i)amdgpu|amdkfd|kfd|drm|NVRM|nvidia|Xid|pcieport|AER|PCIe Bus Error|nvme|blk_update|"
                          r"I/O error|BUG:|Oops|general protection|page fault|gfxhub|GCVM|Bad page|rcu.*stall")


def unlike_setup(vs: dict) -> list:
    """The variants a large-RAM setup would not write: --max-context of 64K or more and no --kv-resident (reports
    0102-0106 ran 262K with all of the K/V in VRAM because --max-context raised a smaller config's context)."""
    out = []
    for name, c in vs.items():
        args = [str(x) for x in c.get("args", [])]
        ctx = int(args[args.index("--max-context") + 1]) if "--max-context" in args[:-1] else 0
        if ctx >= 65536 and "--kv-resident" not in args:
            out.append(name)
    return out


def set_opt(args: list, flag: str, value) -> list:
    args = list(args)
    if flag in args:
        args[args.index(flag) + 1] = str(value)
    else:
        args += [flag, str(value)]
    return args


def set_front_opt(args: list, flag: str, value) -> list:
    """--front-arg FLAG --front-arg VALUE: the value set if the pair is there, else the pair added."""
    args = list(args)
    for i in range(len(args) - 3):
        if args[i] == "--front-arg" and args[i + 1] == flag and args[i + 2] == "--front-arg":
            args[i + 3] = str(value)
            return args
    return args + ["--front-arg", flag, "--front-arg", str(value)]


def strip_front(args: list) -> list:
    out, i = [], 0
    while i < len(args):
        n = FRONT_OPTS.get(args[i])
        if n is not None:
            i += 1 + n
            continue
        out.append(args[i])
        i += 1
    return out


def one_card(two: dict) -> dict:
    c = copy.deepcopy(two)
    gpu = c.get("gpu")
    c["gpu"] = gpu[0] if isinstance(gpu, list) else gpu
    c.pop("layer_split", None)
    c["args"] = set_opt([str(x) for x in c["args"]], "--pipeline-windows", 0)
    return c


def variants(two: dict, one: dict | None) -> dict:
    one = copy.deepcopy(one) if one else one_card(two)
    two = copy.deepcopy(two)
    v = {}
    for name, prefill, fl in (("2-auto", None, None), ("2-auto32k", "auto:32768", None), ("2-16k", "16384", None),
                              ("2-auto32k-fl12", "auto:32768", 12)):
        c = copy.deepcopy(two)
        if prefill:
            c["args"] = set_opt(c["args"], "--prefill", prefill)
        if fl:
            c["args"] = set_opt(c["args"], "--front-layers", fl)
        v[name] = c
    for name, prefill in (("1-auto", None), ("1-8k", "8192"), ("1-16k", "16384"), ("1-auto8k", "auto:8192"),
                          ("1-auto16k", "auto:16384")):
        c = copy.deepcopy(one)
        if prefill:
            c["args"] = set_opt(c["args"], "--prefill", prefill)
        v[name] = c
    hip = copy.deepcopy(one)
    hip["args"] = strip_front([str(x) for x in hip["args"]])
    v["hip-1"] = hip
    hip2 = copy.deepcopy(two)                          # the AMD cards of --two alone: vanilla's layer split
    hip2["args"] = strip_front([str(x) for x in hip2["args"]])
    v["hip-2"] = hip2
    for c in v.values():
        c["args"] = [str(x) for x in c["args"]]
        msc.force_sdma_off(c.setdefault("env", {}))          # the first rule, in every variant
        c["parallel"] = 1
        c["drafting"] = "mtp"                          # the Human User (2026-12-17): MTP in every benchmark
    return v


def sh(cmd: list) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def devices() -> dict:
    nv = len([ln for ln in sh(["nvidia-smi", "-L"]).splitlines() if ln.startswith("GPU ")])
    amd = len(re.findall(r"(?m)^GPU:\s*\d+", sh(["amd-smi", "list"])))
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return {"nvidia": nv, "amd": amd, "boot_id": boot}


def leftovers() -> list:
    out = [f"engine pid {p}" for p in msc.engine_processes()]
    out += [ln for ln in sh(["pgrep", "-af", "serve/server.py"]).splitlines() if ln.strip()]
    return out


def kernel_errors(since: str) -> list:
    lines = sh(["journalctl", "-k", "-p", "err", "--since", since, "--no-pager", "-o", "short-iso"]).splitlines()
    return [ln for ln in lines if KERNEL_SCOPE.search(ln) and not NOT_ABNORMAL.search(ln)]


def abnormal(before: dict, since: str) -> list:
    """The three checks of .ai/PROJECT.md after a run: the cards still there, nothing left running, no new kernel
    errors from the GPU drivers, the bus or storage since the run started (and no reset: the boot ID)."""
    found = []
    now = devices()
    if now["boot_id"] != before["boot_id"]:
        found.append("the machine restarted during the run (boot ID changed)")
    for k in ("nvidia", "amd"):
        if now[k] < before[k]:
            found.append(f"{k} cards: {now[k]} now, {before[k]} before the run")
    found += [f"still running: {x}" for x in leftovers()]
    found += [f"kernel: {x}" for x in kernel_errors(since)]
    return found


def run_one(cfg_path: Path, out_dir: Path) -> int:
    py = REPO / ".venv" / "bin" / "python"
    cmd = [str(py if py.exists() else sys.executable), str(REPO / "tools" / "strata_bench.py"),
           "--config", str(cfg_path), "--long", "--runs", "1", "--out", str(out_dir)]
    msc.reset_ignored_signals()
    p = subprocess.Popen(cmd, cwd=REPO, env=msc.force_sdma_off(dict(os.environ)))
    try:
        return p.wait()                                  # no timeout: a killing timeout is not allowed
    except KeyboardInterrupt:
        rc = msc.stop_cooperatively(p)
        raise SystemExit(f"interrupted; the benchmark {'ended' if rc is not None else 'is still running: start nothing'}")


def facts(run_dir: Path) -> dict | None:
    f = next(run_dir.rglob("results.json"), None)
    if f is None:
        return None
    r = json.loads(f.read_text(encoding="utf-8"))
    res, m = r.get("results") or {}, r.get("machine") or {}
    p = res.get("prompts") or {}
    rows = None
    for ln in m.get("mixedgpu_section") or []:
        mm = re.search(r"([\d,]+) prompt rows", ln)
        if mm:
            rows = int(mm.group(1).replace(",", ""))
    out = {"prompt_rows": rows, "prefill_cap": (m.get("engine_info") or {}).get("prefill_cap"),
           "chat_decode": ((res.get("chat") or {}).get("decode_tps") or {}).get("median"),
           "agent_decode": ((res.get("agent") or {}).get("turn_decode_tps") or {}).get("median")}
    for size in ("4K", "16K", "32K"):
        out[f"prompt_{size}"] = ((p.get(size) or {}).get("prompt_tps") or {}).get("median")
    out["ttft_32K"] = ((p.get("32K") or {}).get("ttft_s") or {}).get("median")
    chat = (res.get("chat") or {}).get("requests") or []
    off, acc = sum(q.get("drafts_offered") or 0 for q in chat), sum(q.get("drafts_accepted") or 0 for q in chat)
    out["chat_accept_pct"] = round(100.0 * acc / off, 1) if off else None
    ei = m.get("engine_info") or {}
    out["expert_slots_host"] = ei.get("expert_slots")
    out["vram_free_mib"] = ei.get("vram_free_mib")
    out["cache_slots"] = [int(x.replace(",", "")) for ln in m.get("mixedgpu_section") or []
                          for x in re.findall(r"expert cache ([\d,]+) slots", ln)]
    failures = res.get("failures") or []
    out["failed_requests"] = len(failures)
    out["failures"] = sorted({str(q.get("error"))[:200] for q in failures})
    return out


COLS = ("prompt_4K", "prompt_16K", "prompt_32K", "ttft_32K", "chat_decode", "agent_decode")


def log_hit_rates(log: Path) -> list:
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [float(x) for x in re.findall(r"decode expert cache hit rate: ([\d.]+)%", text)]


def diagnostics(rows: dict, logs: dict) -> str:
    """Why a decode speed differs: the chat drafts accepted, each card's expert cache, the host's free VRAM after
    loading, and the decode cache hit rate of the variant's server log (all its runs)."""
    md = ["| Variant | Chat drafts accepted % | Expert cache slots per card | Host free VRAM MiB | Decode cache hit % "
          "(median, lowest) |", "|---|---:|---|---:|---:|"]
    for v, runs in rows.items():
        ok = [r for r in runs if r]
        acc = [r["chat_accept_pct"] for r in ok if r.get("chat_accept_pct") is not None]
        slots = sorted({tuple(r.get("cache_slots") or []) for r in ok})
        free = sorted({r.get("vram_free_mib") for r in ok if r.get("vram_free_mib") is not None})
        hits = log_hit_rates(logs[v]) if v in logs else []
        md.append(f"| {v} | {statistics.median(acc) if acc else '-'} | "
                  f"{'; '.join(', '.join(f'{x:,}' for x in t) for t in slots if t) or '-'} | "
                  f"{', '.join(str(x) for x in free) or '-'} | "
                  f"{f'{statistics.median(hits):.1f}, {min(hits):.1f}' if hits else '-'} |")
    return "\n".join(md)


def summarise(rows: dict) -> tuple[dict, str]:
    """rows: variant -> list of facts (one per round).  Median and range per column."""
    summ, md = {}, ["| Variant | Prompt rows | 4K prompt tok/s | 16K prompt tok/s | 32K prompt tok/s | 32K first token s "
                    "| Chat decode tok/s | Agent decode tok/s | Runs | Failed requests |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for v, runs in rows.items():
        ok = [r for r in runs if r]
        s = {"runs": len(ok), "prompt_rows": sorted({r.get("prompt_rows") for r in ok if r.get("prompt_rows")}),
             "failed_requests": sum(r.get("failed_requests") or 0 for r in ok),
             "failures": sorted({f for r in ok for f in r.get("failures") or []})}
        cells = []
        for c in COLS:
            vals = [r[c] for r in ok if r.get(c) is not None]
            s[c] = {"median": statistics.median(vals), "min": min(vals), "max": max(vals)} if vals else None
            cells.append(f"{s[c]['median']:,.1f} ({s[c]['min']:,.1f}-{s[c]['max']:,.1f})" if s[c] else "-")
        summ[v] = s
        md.append(f"| {v} | {', '.join(f'{x:,}' for x in s['prompt_rows']) or '-'} | " + " | ".join(cells) + f" | {s['runs']} | {s['failed_requests']} |")
    return summ, "\n".join(md)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--two", type=Path, required=True, help="the NVIDIA + several AMD cards run config (a copy is used)")
    ap.add_argument("--one", type=Path, help="the NVIDIA + one AMD card config (default: made from --two)")
    ap.add_argument("--out", type=Path, default=REPO / "out" / "handoff-0102")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--only", help="variants, comma-separated (default: all)")
    ap.add_argument("--host-exe", help="the HIP engine for every variant (default: the source's \"exe\")")
    ap.add_argument("--front-exe", help="the CUDA front-stage engine for the mixed variants (default: the source's)")
    ap.add_argument("--max-context", type=int, help="set --max-context in every variant (default: the source's)")
    ap.add_argument("--variant", action="append", default=[], metavar="NAME=BASE:FLAG VALUE[,FLAG VALUE]",
                    help="an extra variant: BASE's config with these engine options set; front:FLAG VALUE sets the front "
                         "stage's --front-arg FLAG --front-arg VALUE, env:NAME VALUE the config's env, del FLAG leaves an "
                         "option out, exe: PATH sets the host engine; e.g. 2-kvr0=2-auto:--kv-resident 0")
    ap.add_argument("--engine", action="append", default=[], metavar="NAME=HOST[,FRONT]",
                    help="a pair of engines; with several, every chosen variant runs on each (name@NAME)")
    ap.add_argument("--context", action="append", type=int, default=[], metavar="N",
                    help="a --max-context; with several, every chosen variant runs at each (name@Nk)")
    ap.add_argument("--allow-resident-kv", action="store_true",
                    help="run variants of 64K context or more without --kv-resident (setup streams the K/V there when "
                         "the RAM holds it, so such a config is not one setup writes on a large-RAM PC)")
    ap.add_argument("--dry-run", action="store_true", help="write the variants' configs and print the plan; no runs")
    a = ap.parse_args()
    two = json.loads(a.two.read_text(encoding="utf-8-sig"))
    one = json.loads(a.one.read_text(encoding="utf-8-sig")) if a.one else None
    vs = variants(two, one)
    for spec in a.variant:
        name, rest = spec.split("=", 1)
        base, opts = rest.split(":", 1)
        if base not in vs:
            raise SystemExit(f"--variant {name}: unknown base {base}")
        c = copy.deepcopy(vs[base])
        for opt in [o.strip() for o in opts.split(",") if o.strip()]:
            flag, value = (opt.split(None, 1) + [""])[:2]
            if flag == "del":                          # del FLAG: the option and its value left out
                if value in c["args"]:
                    j = c["args"].index(value)
                    del c["args"][j:j + 2]
            elif flag.startswith("env:"):              # env:NAME VALUE: the config's "env"
                c.setdefault("env", {})[flag[4:]] = value
            elif flag.startswith("front:"):
                c["args"] = set_front_opt(c["args"], flag[6:], value)
            elif flag == "--front-exe":
                c["args"] = set_opt(c["args"], flag, Path(value).resolve())
            elif flag == "exe:":                       # exe: PATH: this variant's host engine (a global --host-exe overrides it)
                c["exe"] = str(Path(value).resolve())
            else:
                c["args"] = set_opt(c["args"], flag, value)
        msc.force_sdma_off(c.setdefault("env", {}))
        vs[name] = c
    for c in vs.values():
        if a.max_context:
            c["args"] = set_opt(c["args"], "--max-context", a.max_context)
        if a.host_exe:
            c["exe"] = str(Path(a.host_exe).resolve())
        if a.front_exe and "--front-exe" in c["args"]:
            c["args"] = set_opt(c["args"], "--front-exe", Path(a.front_exe).resolve())
    if a.only:
        keep = [x.strip() for x in a.only.split(",")]
        unknown = [x for x in keep if x not in vs]
        if unknown:
            raise SystemExit(f"unknown variants: {', '.join(unknown)} (known: {', '.join(vs)})")
        vs = {k: vs[k] for k in keep}
    if a.engine or a.context:                          # the matrix: engines x contexts, every one in every round
        engines = [(e.split("=", 1)[0], *(e.split("=", 1)[1].split(",") + [None])[:2]) for e in a.engine] or [(None, None, None)]
        contexts = a.context or [None]
        grid = {}
        for name, c in vs.items():
            for ename, host, front in engines:
                for ctx in contexts:
                    d = copy.deepcopy(c)
                    if host:
                        d["exe"] = str(Path(host).resolve())
                    if front and "--front-exe" in d["args"]:
                        d["args"] = set_opt(d["args"], "--front-exe", Path(front).resolve())
                    if ctx:
                        d["args"] = set_opt(d["args"], "--max-context", ctx)
                    grid[name + (f"@{ename}" if ename else "") + (f"@{ctx // 1024}k" if ctx else "")] = d
        vs = grid
    unlike = unlike_setup(vs)
    if unlike and not a.allow_resident_kv:
        raise SystemExit("these variants keep all of the K/V in VRAM at 64K context or more, which setup does not write on "
                         "a PC whose RAM holds the K/V (setup.py kv_streaming_wanted: --kv-resident 32768): "
                         + ", ".join(unlike) + ". Add --kv-resident to them, or pass --allow-resident-kv on purpose.")
    cdir = a.out / "configs"
    cdir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, c in vs.items():
        c["log"] = str((a.out / "logs" / f"{name}.log").resolve())
        (a.out / "logs").mkdir(exist_ok=True)
        paths[name] = cdir / f"{name}.json"
        paths[name].write_text(json.dumps(c, indent=1), encoding="utf-8")
    plan = [(r, v) for r in range(1, a.rounds + 1) for v in vs]
    print(f"{len(plan)} runs in {a.rounds} rounds, alternating: {', '.join(vs)}")
    if a.dry_run:
        for name, p in paths.items():
            print(f"  {name}: {p}")
        return 0
    rows, failed = {v: [] for v in vs}, set()
    for r, v in plan:
        if v in failed:
            continue
        before, since = devices(), datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        run_dir = a.out / "runs" / f"r{r}-{v}"
        print(f"\n=== round {r}: {v} ===", flush=True)
        rc = run_one(paths[v], run_dir)
        bad = abnormal(before, since)
        if bad:
            ev = a.out / f"safety-r{r}-{v}.txt"
            ev.write_text("\n".join(bad) + "\n", encoding="utf-8")
            print(f"Stopped (safety) after round {r}, {v}: {bad[0]} (all: {ev}). No further runs.", file=sys.stderr)
            break
        f = facts(run_dir) if rc == 0 else None
        if f is None:
            print(f"{v}: the benchmark did not finish (exit {rc}); left out of later rounds", file=sys.stderr)
            failed.add(v)
        rows[v].append(f)
    summ, md = summarise(rows)
    md += "\n\n" + diagnostics(rows, {v: Path(vs[v]["log"]) for v in vs})
    (a.out / "summary.json").write_text(json.dumps({"rounds": a.rounds, "failed": sorted(failed), "variants": summ},
                                                   indent=1), encoding="utf-8")
    (a.out / "summary.md").write_text(md + "\n", encoding="utf-8")
    print("\n" + md)
    return 3 if any(a.out.glob("safety-*.txt")) else 0


if __name__ == "__main__":
    raise SystemExit(main())
