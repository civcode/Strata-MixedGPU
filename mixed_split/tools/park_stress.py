#!/usr/bin/env python3
"""Park-and-restore stress under swap pressure: the circumstances of the 19 November host crash (.ai/HARDENING.md),
many times over, with this checkout's code. Two long conversations take turns on one request slot, so every request
parks one conversation (GPU -> host) and restores the other (host -> GPU), while a memory hog makes Linux swap.

    python3 mixed_split/tools/park_stress.py --config CFG --checkout DIR --out out/handoff-NNNN/sdma-off-1 --sdma off
    python3 mixed_split/tools/park_stress.py ... --sdma on --override "<the Human User's instruction, quoted>"

--sdma on runs the engines with HSA_ENABLE_SDMA=1, against the project's first rule: only with --override, the Human
User's explicit instruction, which is written to OUT/override.txt. Every other tool keeps refusing it.

Stops at the first kernel error in scope (mixed_split/tools/after_run.py) or `non-finite logits` line, and when the
switches are done. The server is stopped cooperatively; the memory hog is a separate process that the OOM killer
takes first (oom_score_adj 1000), so it, not the engine, is what gets killed if memory runs out.

Exit codes: 0 clean; 1 a kernel symptom or the after-run check (no further GPU runs this turn); 3 non-finite logits
(a finding, not a safety stop: the checks passed); 2 a tool error. Results: OUT/rows.jsonl, OUT/summary.json/.md,
OUT/server.log, OUT/kernel.log.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import after_run  # noqa: E402
import agent_session as ags  # noqa: E402
import mixed_split_common as msc  # noqa: E402

NONFINITE = re.compile(r"non-finite logits", re.I)
PAUSE = re.compile(r"paused the GPU for (\d+) ms", re.I)

HOG = r"""
import os, sys, time
leave = float(sys.argv[1]) * 2**30
open('/proc/self/oom_score_adj', 'w').write('1000')
chunks, step = [], 256 * 2**20
def avail():
    for ln in open('/proc/meminfo'):
        if ln.startswith('MemAvailable:'):
            return int(ln.split()[1]) * 1024
while True:
    a = avail()
    if a > leave + step:
        b = bytearray(step)
        for i in range(0, step, 4096):
            b[i] = 1
        chunks.append(b)
    elif a < leave - step and chunks:
        chunks.pop()
    for b in chunks[::8]:                 # keep the hog's pages hot, so Linux swaps others' pages out
        for i in range(0, len(b), 65536):
            b[i] = (b[i] + 1) & 255
    time.sleep(0.5)
"""


def meminfo() -> dict:
    out = {}
    for ln in Path("/proc/meminfo").read_text().splitlines():
        k, v = ln.split(":", 1)
        if k in ("MemAvailable", "SwapTotal", "SwapFree"):
            out[k] = int(v.split()[0]) >> 10          # MiB
    out["swap_used_mib"] = out.get("SwapTotal", 0) - out.get("SwapFree", 0)
    return out


def prepare(a) -> Path:
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8-sig"))
    env = cfg.setdefault("env", {})
    if a.sdma == "on":
        if not (a.override or "").strip():
            raise SystemExit("--sdma on needs --override: the Human User's explicit instruction, quoted")
        env["HSA_ENABLE_SDMA"] = "1"
        (a.out / "override.txt").write_text(a.override.strip() + "\n", encoding="utf-8")
    else:
        msc.force_sdma_off(env)
    cfg["drafting"] = "mtp"
    # the server's silence watchdog SIGKILLs an engine that prints nothing for 300 s (report 0116); a GPU process is
    # never force-killed here: a hung request is the benchmark's own timeout to report, and the run is stopped
    # cooperatively
    cfg["engine_silence_s"] = 0
    cfg["parallel"] = 1
    # the parked conversations must fit the conversation cache, or every switch rereads the whole prompt and nothing is
    # parked or restored (report 0111's first round: 3 GiB cache, two conversations of 150-220K tokens, cached 0)
    args = [str(x) for x in cfg.get("args") or []]
    for flag, value in (("--conversation-cache-mib", a.cache_mib), ("--conversation-cache-min-free-mib", a.cache_min_free_mib)):
        if flag in args[:-1]:
            args[args.index(flag) + 1] = str(value)
        else:
            args += [flag, str(value)]
    cfg["args"] = args
    dst = a.out / "config.json"
    dst.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    return dst.resolve()


def start_server(a, cfg: Path):
    py = a.checkout / ".venv" / "bin" / "python"
    cmd = [str(py if py.exists() else sys.executable), str(a.checkout / "serve" / "server.py"), "--engine", "strata",
           "--config", str(cfg), "--port", str(a.port)]
    env = dict(os.environ)
    env["HSA_ENABLE_SDMA"] = "1" if a.sdma == "on" else "0"
    msc.reset_ignored_signals()
    log = open(a.out / "server.log", "w", encoding="utf-8", errors="replace")
    return subprocess.Popen(cmd, cwd=a.checkout, stdout=log, stderr=subprocess.STDOUT, env=env)


def ready(base: str, proc, timeout: float) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(base + "/health", timeout=5) as r:
                h = json.loads(r.read() or b"{}")
            if h.get("loaded"):
                return True
        except Exception:                               # noqa: BLE001 - not up yet
            pass
        time.sleep(3)
    return False


class _NotReady(Exception):
    pass


class Log:
    """New lines of the server log since the last look."""
    def __init__(self, path: Path):
        self.path, self.pos = path, 0

    def new(self) -> list:
        try:
            with open(self.path, encoding="utf-8", errors="replace") as f:
                f.seek(self.pos)
                text = f.read()
                self.pos = f.tell()
        except OSError:
            return []
        return text.splitlines()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the run config (a copy is used)")
    ap.add_argument("--checkout", type=Path, required=True, help="the checkout whose serve/server.py starts it")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sdma", choices=["off", "on"], required=True)
    ap.add_argument("--override", help="--sdma on: the Human User's instruction, quoted")
    ap.add_argument("--port", type=int, default=8097)
    ap.add_argument("--targets", default="200000,150000", help="the two conversations' sizes before the switches")
    ap.add_argument("--grow-tokens", type=int, default=8000, help="tokens added per growth request")
    ap.add_argument("--switches", type=int, default=120)
    ap.add_argument("--max-prompt", type=int, default=240000,
                    help="a conversation that would pass this many tokens is cut back to its target size")
    ap.add_argument("--turn-tokens", type=int, default=300, help="tokens added per switch request")
    ap.add_argument("--answer-tokens", type=int, default=16)
    ap.add_argument("--leave-gib", type=float, default=6.0,
                    help="memory the hog leaves available (MemAvailable); above --cache-min-free-mib, or nothing is parked")
    ap.add_argument("--cache-mib", type=int, default=12288, help="the engine's conversation cache (default %(default)s)")
    ap.add_argument("--cache-min-free-mib", type=int, default=2048,
                    help="the cache parks only while this much RAM stays free (default %(default)s)")
    ap.add_argument("--check-switches", type=int, default=6,
                    help="after this many switches, stop with exit 2 unless most of them restored (cached > half the prompt)")
    ap.add_argument("--max-min", type=float, default=25, help="end the round after this many minutes (0: no limit)")
    ap.add_argument("--no-pressure", action="store_true", help="no memory hog")
    ap.add_argument("--ready-timeout", type=float, default=1800)
    ap.add_argument("--seed", type=int, default=19)
    a = ap.parse_args()
    a.checkout = a.checkout.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    cfg = prepare(a)
    targets = [int(x) for x in a.targets.split(",")][:2]
    base = f"http://127.0.0.1:{a.port}"
    if not a.no_pressure and meminfo().get("SwapTotal", 0) == 0:
        raise SystemExit("this PC has no swap: the test needs it (the crash happened while Linux swapped)")

    try:
        state = after_run.begin()
    except after_run.CheckError as e:
        print(f"the check before the run could not run: {e}", file=sys.stderr)
        return 2
    rows_f = open(a.out / "rows.jsonl", "w", encoding="utf-8")
    summary = dict(sdma=a.sdma, config=str(cfg), targets=targets, switches_planned=a.switches, requests=0, errors=0,
                   restores=0, nonfinite=[], pauses_ms=[], swap_peak_mib=0, mem_min_avail_mib=None, outcome=None,
                   started=state["since"])
    proc = start_server(a, cfg)
    hog = None
    log = Log(a.out / "server.log")
    rc = 0
    try:
        if not ready(base, proc, a.ready_timeout):
            summary["outcome"] = "the server did not become ready"
            rc = 2
            raise _NotReady
        if not a.no_pressure:
            hog = subprocess.Popen([sys.executable, "-c", HOG, str(a.leave_gib)])
        send = ags.make_sender(base)
        corpus, rng = ags.Corpus(), random.Random(a.seed)
        convs = [[{"role": "system", "content": f"Conversation {k}. Answer in one short sentence."}] for k in "AB"]
        sizes = [0, 0]

        def est(msgs) -> int:
            return int(sum(len(m.get("content") or "") for m in msgs) / 3.3)

        def ask(k: int, add_tokens: int, phase: str) -> bool:
            # the server's own count of the last request (est() undercounts: report 0114 still hit the 262K limit)
            if phase == "switch" and max(sizes[k], est(convs[k])) + add_tokens + a.answer_tokens * 2 > a.max_prompt:
                # near the context limit: drop the oldest turns back to the conversation's target size (the server
                # rejects a prompt over the context with HTTP 400, report 0112). The next request rereads it once.
                ratio = sizes[k] / max(1, est(convs[k])) if sizes[k] else 1.0      # tokens per estimated token
                while len(convs[k]) > 3 and est(convs[k]) * max(1.0, ratio) > targets[k]:
                    del convs[k][1:3]
                summary["trims"] = summary.get("trims", 0) + 1
            convs[k].append({"role": "user", "content": ags.filler(corpus, rng, int(add_tokens * 3.3),
                                                                   f"[{phase} {summary['requests']}] Read this:\n")})
            body = dict(model="strata", messages=convs[k], temperature=0, seed=0, max_tokens=a.answer_tokens,
                        stream=True, stream_options={"include_usage": True},
                        chat_template_kwargs={"enable_thinking": False})
            r = send(json.dumps(body, ensure_ascii=False).encode())
            u = r.get("usage") or {}
            cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
            sizes[k] = u.get("prompt_tokens") or sizes[k]
            convs[k].append({"role": "assistant", "content": r.get("content") or "ok"})
            summary["requests"] += 1
            summary["errors"] += bool(r.get("error"))
            summary["errors_in_a_row"] = summary.get("errors_in_a_row", 0) + 1 if r.get("error") else 0
            if phase == "switch":
                summary["switches"] = summary.get("switches", 0) + 1
                if cached > (sizes[k] or 0) // 2:
                    summary["restores"] += 1
            m = meminfo()
            summary["swap_peak_mib"] = max(summary["swap_peak_mib"], m["swap_used_mib"])
            summary["mem_min_avail_mib"] = min(x for x in (summary["mem_min_avail_mib"], m["MemAvailable"]) if x is not None)
            lines = log.new()
            nf = [x for x in lines if NONFINITE.search(x)]
            summary["nonfinite"] += nf
            summary["pauses_ms"] += [int(p) for x in lines for p in PAUSE.findall(x)]
            kern = after_run.kernel_errors(state["since"])
            rows_f.write(json.dumps(dict(n=summary["requests"], conv="AB"[k], phase=phase, prompt_tokens=sizes[k],
                                         cached=cached, wall_s=r.get("wall_s"), error=r.get("error"),
                                         swap_used_mib=m["swap_used_mib"], mem_avail_mib=m["MemAvailable"],
                                         nonfinite=len(nf), kernel=len(kern))) + "\n")
            rows_f.flush()
            if kern:
                summary["outcome"] = f"kernel error: {kern[0]}"
                return False
            if nf:
                summary["outcome"] = f"non-finite logits at request {summary['requests']}"
                return False
            if summary["errors_in_a_row"] >= 3:
                summary["outcome"] = f"requests failing: {r.get('error')}"
                summary["tool_error"] = True
                return False
            return True

        go = True
        while go and (sizes[0] < targets[0] or sizes[1] < targets[1]):        # grow both, taking turns
            for k in (0, 1):
                if go and sizes[k] < targets[k]:
                    go = ask(k, a.grow_tokens, "grow")
        t_switch = time.time()
        for i in range(a.switches if go else 0):
            if not ask(i % 2, a.turn_tokens, "switch"):
                go = False
                break
            if i + 1 == a.check_switches and summary["restores"] * 2 < a.check_switches:
                summary["outcome"] = (f"restores not happening: {summary['restores']} of {a.check_switches} switches "
                                      "restored (the test would only reread prompts)")
                rc = 2
                go = False
                break
            if a.max_min and time.time() - t_switch > a.max_min * 60:
                summary["outcome"] = f"time limit after {i + 1} switches"
                break
        summary["outcome"] = summary["outcome"] or "clean"
        if summary.get("tool_error"):
            rc = 2
    except after_run.CheckError as e:
        summary["outcome"] = f"check error: {e}"
        rc = 2
    except _NotReady:
        pass
    except KeyboardInterrupt:
        summary["outcome"] = "interrupted"
    finally:
        if hog is not None and hog.poll() is None:
            hog.send_signal(signal.SIGTERM)          # not a GPU process
            try:
                hog.wait(30)
            except subprocess.TimeoutExpired:
                hog.kill()
        if msc.stop_cooperatively(proc) is None and proc.poll() is None:
            summary["server_left_running"] = proc.pid
        rows_f.close()
    try:
        found, kern = after_run.end(state)
    except after_run.CheckError as e:
        found, kern = [f"after-run check could not run: {e}"], []
        rc = rc or 2
    (a.out / "kernel.log").write_text("\n".join(kern) + ("\n" if kern else ""), encoding="utf-8")
    summary["after_run"] = found or "normal"
    if summary["outcome"].startswith("kernel error") or (found and not str(found[0]).startswith("after-run check")):
        rc = 1
    elif summary["outcome"].startswith("non-finite"):
        rc = 3
    summary["pause_count"], summary["pause_max_ms"] = len(summary["pauses_ms"]), max(summary["pauses_ms"] or [0])
    del summary["pauses_ms"]
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (a.out / "summary.md").write_text(
        f"| SDMA | Requests | Restores seen | Errors | Non-finite | GPU pauses (max ms) | Swap peak MiB | Min available MiB | Outcome | After-run |\n"
        f"|---|---:|---:|---:|---:|---|---:|---:|---|---|\n"
        f"| {a.sdma} | {summary['requests']} | {summary['restores']} | {summary['errors']} | {len(summary['nonfinite'])} | "
        f"{summary['pause_count']} ({summary['pause_max_ms']}) | {summary['swap_peak_mib']} | {summary['mem_min_avail_mib']} | "
        f"{summary['outcome']} | {'; '.join(found) if found else 'normal'} |\n", encoding="utf-8")
    print((a.out / "summary.md").read_text())
    return rc


if __name__ == "__main__":
    sys.exit(main())
