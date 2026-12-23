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

Results: OUT/results/NAME/ (the benchmark's README.md and results.json), OUT/kernel-NAME.log, OUT/summary.md (also the
progress while it runs), OUT/finished when the set has ended. It may be started detached (`setsid nohup ... &`); SIGINT
or SIGTERM to it stops the running benchmark cooperatively.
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
ROOT = Path(__file__).resolve().parents[2]            # the tools run from this checkout; engines from the config's paths
PORT = 8099


def python() -> str:
    py = ROOT / ".venv" / "bin" / "python"
    return str(py if py.exists() else sys.executable)


def set_host_arg(args: list, flag: str, value: str) -> list:
    """Set FLAG VALUE among the host's own options, never inside a --front-arg pair."""
    args = [str(x) for x in args]
    for i, x in enumerate(args[:-1]):
        if x == flag and (i == 0 or args[i - 1] != "--front-arg"):
            args[i + 1] = value
            return args
    return args + [flag, value]


def memfd_arena(cfg_path: Path):
    """`--shared-expert-arena memfd` in a config copy: as vanilla's replicas do (serve/replicas.py), one memory object
    this process holds (os.memfd_create), which the host and the front stage open as /proc/<pid>/fd/<n>: not a file on
    a mount, so /dev/shm's size does not limit it. -> (the fd to close after the run, or None)."""
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    args = [str(x) for x in cfg.get("args") or []]
    if "memfd" not in args or "--shared-expert-arena" not in args:
        return None
    i = args.index("--shared-expert-arena")
    if args[i + 1] != "memfd":
        return None
    fd = os.memfd_create("strata-mixed-arena")         # inheritable is not needed: the engines open it by path
    args[i + 1] = f"/proc/{os.getpid()}/fd/{fd}"
    cfg["args"] = args
    cfg_path.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    return fd


def thp_set(off: bool) -> None:
    """Transparent huge pages off (True) or back to the system's setting (False) for the processes this one starts:
    prctl(PR_SET_THP_DISABLE) is inherited by children over fork and exec (Linux; no root)."""
    try:
        import ctypes
        ctypes.CDLL(None, use_errno=True).prctl(41, 1 if off else 0, 0, 0, 0)   # PR_SET_THP_DISABLE
    except (OSError, AttributeError):
        if off:
            raise SystemExit("--no-thp: prctl(PR_SET_THP_DISABLE) is not available here")


def drop_host_flag(args: list, flag: str) -> list:
    """Leave out a host option that takes no value (e.g. --mmap-experts), never one inside a --front-arg pair."""
    args = [str(x) for x in args]
    return [x for i, x in enumerate(args) if not (x == flag and (i == 0 or args[i - 1] != "--front-arg"))]


def front_env_wrapper(args: list, env: dict, checkout: Path, run_dir: Path) -> list:
    """Environment for the front stage alone: --front-exe becomes a small script in the run's folder that sets `env`
    and execs the real front engine with its arguments, so the host keeps its own environment (report 0120 follow-up:
    the CUDA front's arena pin, STRATA_ARENA_PIN_GIB, without touching the AMD host)."""
    args = [str(x) for x in args]
    i = next((k for k, x in enumerate(args[:-1]) if x == "--front-exe" and (k == 0 or args[k - 1] != "--front-arg")), None)
    if i is None:
        raise SystemExit("--front-env: the config has no --front-exe")
    exe = Path(args[i + 1])
    exe = (exe if exe.is_absolute() else checkout / exe).resolve()
    if not exe.exists():
        raise SystemExit(f"--front-env: the front engine {exe} is not there")
    script = run_dir / "front-exe.sh"
    lines = ["#!/bin/sh", "# bench_set.py --front-env: the front stage's own environment"]
    lines += [f"export {k}={shlex.quote(v)}" for k, v in env.items()]
    lines.append(f'exec {shlex.quote(str(exe))} "$@"')
    script.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script.chmod(0o755)
    args[i + 1] = str(script)
    return args


def prepare(name: str, checkout: Path, src: Path, out: Path, sdma_on: bool = False, sets: list | None = None,
            drops: list | None = None, adds: list | None = None, front_env: dict | None = None) -> Path:
    cfg = json.loads(src.read_text(encoding="utf-8-sig"))
    for flag in drops or []:
        cfg["args"] = drop_host_flag(cfg.get("args") or [], flag)
    for flag in adds or []:                              # a host option without a value, e.g. --mmap-experts
        if flag not in drop_host_flag(cfg.get("args") or [], "__none__"):
            cfg["args"] = [str(x) for x in cfg.get("args") or []] + [flag]
    for flag, value in sets or []:
        cfg["args"] = set_host_arg(cfg.get("args") or [], flag, value)
    if sdma_on:                                         # only with --sdma-on NAME and --override (main checks)
        cfg.setdefault("env", {})["HSA_ENABLE_SDMA"] = "1"
    else:
        msc.force_sdma_off(cfg.setdefault("env", {}))
    cfg["drafting"] = "mtp"
    # the server's silence watchdog SIGKILLs an engine that prints nothing for 300 s (report 0116); a GPU process is
    # never force-killed here: a hung request is the benchmark's own timeout to report, and the run is stopped
    # cooperatively
    cfg["engine_silence_s"] = 0
    exe = Path(cfg.get("exe") or "")
    exe = exe if exe.is_absolute() else checkout / exe
    if not exe.exists():
        raise SystemExit(f"{name}: the engine {exe} is not there (relative paths are taken from {checkout})")
    cfg["exe"] = str(exe.resolve())                     # the tools run from this checkout (report 0115)
    run_dir = (out / "run-state" / name).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg["cwd"] = str(run_dir)
    cfg["log"] = str(run_dir / "engine.log")
    if front_env:
        cfg["args"] = front_env_wrapper(cfg.get("args") or [], front_env, checkout, run_dir)
    dst = out / "configs" / f"{name}.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    return dst.resolve()


def run_env(sdma_on: bool) -> dict:
    env = dict(os.environ)
    if sdma_on:
        env["HSA_ENABLE_SDMA"] = "1"
    else:
        msc.force_sdma_off(env)
    return env


class Interrupted(Exception):
    """SIGINT or SIGTERM during a run: the benchmark was stopped cooperatively; main() still checks the run."""


def wait(p) -> int:
    try:
        return p.wait()                                  # no timeout: a killing timeout is not allowed
    except KeyboardInterrupt:
        rc = msc.stop_cooperatively(p)
        raise Interrupted(f"interrupted; the benchmark {'ended' if rc is not None else 'is still running: start nothing'}")


def bench(cfg: Path, args: list, res: Path, sdma_on: bool = False) -> int:
    """The quick check: tools/strata_bench.py starts and stops the server itself."""
    tool = ROOT / "tools" / "strata_bench.py"
    if COOPERATIVE_MARK not in tool.read_text(encoding="utf-8"):
        raise SystemExit(f"{tool} still stops its server with SIGKILL")
    msc.reset_ignored_signals()
    return wait(subprocess.Popen([python(), str(tool), "--config", str(cfg), *args, "--out", str(res)],
                                 cwd=ROOT, env=run_env(sdma_on)))


def ready(proc, timeout: float = 1800) -> bool:
    import urllib.request
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as r:
                if json.loads(r.read() or b"{}").get("loaded"):
                    return True
        except Exception:                               # noqa: BLE001 - not up yet
            pass
        time.sleep(3)
    return False


def server_of(root: Path) -> tuple:
    """(python, server.py) of a checkout: 0.2.15's serve/server.py or a later release's terminal/serve/server.py, with
    that checkout's own .venv where it has one."""
    for rel in ("serve/server.py", "terminal/serve/server.py"):
        if (root / rel).exists():
            for venv in (root / ".venv", root / "terminal" / ".venv"):
                if (venv / "bin" / "python").exists():
                    return str(venv / "bin" / "python"), root / rel
            return python(), root / rel
    raise SystemExit(f"{root}: no serve/server.py or terminal/serve/server.py")


def save_engine(url: str, path: Path) -> None:
    """The engine's own account of itself (/metrics "engine": drafting, context, arena, ...), so a report can verify
    the drafter of a run whose client does not record it (report 0121: the session driver)."""
    import urllib.request
    try:
        with urllib.request.urlopen(url + "/metrics", timeout=30) as r:
            eng = (json.loads(r.read() or b"{}") or {}).get("engine") or {}
        path.write_text(json.dumps(eng, indent=1, sort_keys=True, default=str) + "\n")
    except Exception as e:                              # noqa: BLE001 - a record, not a reason to stop the run
        path.write_text(json.dumps({"error": str(e)}) + "\n")


def join_value_options(argv: list, names=("--bench",)) -> list:
    """`--bench "--scaled"` as `--bench=--scaled`: argparse takes a value that starts with "--" for an option of its
    own and refuses the line (report 0121)."""
    out, i = [], 0
    while i < len(argv):
        if argv[i] in names and i + 1 < len(argv):
            out.append(f"{argv[i]}={argv[i + 1]}")
            i += 2
        else:
            out.append(argv[i])
            i += 1
    return out


def served(name: str, cfg: Path, res: Path, sdma_on: bool, client: list, root: Path = ROOT) -> int:
    """Start the server of checkout `root` from the config, run `client` (with {url} filled in) against it, stop the
    server cooperatively."""
    env = run_env(sdma_on)
    msc.reset_ignored_signals()
    res.mkdir(parents=True, exist_ok=True)
    log = open(res.parent / f"{name}-server.log", "w", encoding="utf-8", errors="replace")
    py, server = server_of(root)
    srv = subprocess.Popen([py, str(server), "--engine", "strata", "--config", str(cfg),
                            "--port", str(PORT)], cwd=server.parent.parent, stdout=log, stderr=subprocess.STDOUT, env=env)
    try:
        if not ready(srv):
            print(f"{name}: the server did not become ready", file=sys.stderr)
            return 2
        url = f"http://127.0.0.1:{PORT}"
        save_engine(url, res / "engine.json")
        if callable(client):
            return client(url, env)
        return wait(subprocess.Popen([x.replace("{url}", url) for x in client], cwd=ROOT, env=env))
    finally:
        if msc.stop_cooperatively(srv) is None and srv.poll() is None:
            print(f"{name}: the server (pid {srv.pid}) did not stop; start nothing more", file=sys.stderr)


def quick_served(name: str, cfg: Path, args: list, res: Path, sdma_on: bool, root: Path) -> int:
    """The quick check from this checkout's tools/strata_bench.py (--url) against the server of `root`: a release whose
    own bench stops its server with SIGKILL (vanilla after 90 s) is measured with this one, the same client for both."""
    return served(name, cfg, res, sdma_on, [python(), str(ROOT / "tools" / "strata_bench.py"), "--url", "{url}",
                                            "--config", str(cfg), *args, "--out", str(res)], root)


def session(name: str, cfg: Path, args: list, res: Path, sdma_on: bool = False) -> int:
    """The synthetic agent session (mixed_split/tools/agent_session.py run, .ai/RC.md): byte-identical requests for every
    config, the context growing to 248K with pruning and compactions; `args` are its options (e.g. --compactions 1)."""
    return served(name, cfg, res, sdma_on, [python(), str(ROOT / "mixed_split" / "tools" / "agent_session.py"), "run",
                                            str(res / "session"), "--url", "{url}", *args])


def replay(name: str, cfg: Path, args: list, res: Path, sdma_on: bool = False) -> int:
    """A recorded agent session replayed (mixed_split/tools/replay_session.py run): the same requests in the same order
    for every config, greedy by default; `args` are the recording, then its options (e.g. --limit 30)."""
    if not args:
        print(f"{name}: --tool replay needs the recording as the first --bench argument", file=sys.stderr)
        return 2
    return served(name, cfg, res, sdma_on, [python(), str(ROOT / "mixed_split" / "tools" / "replay_session.py"), "run",
                                            args[0], str(res / "replay"), "--url", "{url}", *args[1:]])


def absolute_local_sources(src: Path, settings: Path) -> int:
    """In a copied settings.json, local package, extension, skill, prompt and theme paths written relative to the agent
    folder (`../../workspace/x`) made absolute against the user's own folder SRC: the copy lives elsewhere, where the
    relative paths would point at nothing (report 0156).  A path inside SRC points into the copy (the folder of
    SETTINGS) instead.  npm:, git: and URL sources are left as they are."""
    if not settings.exists():
        return 0
    data = json.loads(settings.read_text(encoding="utf-8"))
    n = 0

    def fix(v):
        nonlocal n
        if isinstance(v, str) and (v.startswith("./") or v.startswith("../") or v in (".", "..")):
            n += 1
            p = (src / v).resolve()
            try:
                return str(settings.parent / p.relative_to(src.resolve()))   # inside the agent folder: the copy's
            except ValueError:
                return str(p)
        return v
    for key in ("packages", "extensions", "skills", "prompts", "themes"):
        items = data.get(key)
        if not isinstance(items, list):
            continue
        for i, e in enumerate(items):
            if isinstance(e, dict) and "source" in e:
                e["source"] = fix(e["source"])
            else:
                items[i] = fix(e)
    if n:
        settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return n


def pi_agent_dir(src: Path, dst: Path, port: int, full: bool = False) -> Path:
    """A copy of pi's agent folder (~/.pi/agent) for the benchmark: models.json, settings.json and auth.json only (no
    sessions), with every local baseUrl (127.0.0.1 or localhost) pointed at this tool's server port. `full`: the whole
    folder (extensions and their packages, skills, the global AGENTS.md: the setup as the user runs it) but its
    sessions; pi's own installation (install/) is linked, not copied. The user's own folder is not changed."""
    import re
    import shutil
    if full:
        if dst.exists():
            raise SystemExit(f"{dst} exists: every run starts from a fresh agent folder")
        shutil.copytree(src, dst, symlinks=True, ignore_dangling_symlinks=True,
                        ignore=lambda d, names: [n for n in names if Path(d) == src and n in ("sessions", "install")])
        (dst / "sessions").mkdir(exist_ok=True)
        if (src / "install").exists():
            (dst / "install").symlink_to(src / "install", target_is_directory=True)
    dst.mkdir(parents=True, exist_ok=True)
    for f in ("models.json", "settings.json", "auth.json"):
        if (src / f).exists():
            shutil.copy2(src / f, dst / f)
    if full:
        absolute_local_sources(src, dst / "settings.json")
    m = dst / "models.json"
    if not m.exists():
        raise SystemExit(f"--pi-agent-dir: {src} has no models.json (pi's provider for the Strata server)")
    text = m.read_text(encoding="utf-8")
    new, n = re.subn(r"(https?://(?:127\.0\.0\.1|localhost)):\d+", rf"\g<1>:{port}", text)
    if n == 0:
        raise SystemExit(f"{m}: no local baseUrl (127.0.0.1 or localhost with a port) to point at the server")
    m.write_text(new, encoding="utf-8")
    return dst


def stop_group(p, name: str) -> None:
    """Stop pi and what it started (builds, scripts; no GPU process): SIGINT, SIGTERM, then SIGKILL of the group."""
    import signal
    for sig, grace in ((signal.SIGINT, 60), (signal.SIGTERM, 30), (signal.SIGKILL, 10)):
        if p.poll() is not None:
            break
        try:
            os.killpg(p.pid, sig)
        except ProcessLookupError:
            break
        try:
            p.wait(grace)
        except subprocess.TimeoutExpired:
            continue
    try:                                                # children pi left behind in its group (a build, a test)
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def pi_session(name: str, cfg: Path, res: Path, sdma_on: bool, prompt: str, template: Path | None, agent_dir: Path,
               minutes: float, pi_args: list, root: Path = ROOT, count: int = 1, record: Path | None = None,
               work_base: Path | None = None, agent_full: bool = False) -> int:
    """The pi coding agent (`pi --mode json -p PROMPT`) in a fresh project folder for `minutes`, against a server
    started from the config, with phase_probe.py sampling the server's telemetry; then pi is stopped (it is a client,
    not a GPU process) and the server cooperatively.  `count` > 1 (the Human User, 2026-12-19): that many pi agents at
    once, each in its own copy of the project (work-1, work-2, ...), so the server serves their conversations in turns
    and parks and restores them; pi-N.jsonl / pi-N.err per agent.  `record`: pi talks to the server through
    record_proxy.py (port PORT + 1), which writes the session into that folder, for replay_session.py.
    The project folders are made under `work_base`, outside the repository: pi reads every AGENTS.md / CLAUDE.md from
    its folder up, and a folder under out/ gave the agent this repository's AGENTS.md (report 0151's recording).  The
    project folders (work, work-1, ...) and the agent copy (pi-agent) have fixed paths under the base, because pi's
    system prompt names them (report 0156); after the run the project folders move into the result folder as work*
    and the agent copy is deleted.  A base with such a file in it or above it is refused."""
    import shutil
    import phase_probe
    names = [""] if count <= 1 else [f"-{i}" for i in range(1, count + 1)]
    base = (work_base or Path.home() / "tmp" / "strata-pi-work").expanduser().resolve()
    for d in [base, *base.parents]:
        for f in ("AGENTS.md", "CLAUDE.md"):
            if (d / f).exists():
                raise SystemExit(f"{name}: {d / f} would be in pi's project instructions; choose --pi-work-base "
                                 "outside every folder with one")
    res.mkdir(parents=True, exist_ok=True)
    # Stable paths (report 0156): pi's system prompt names the project folder and the agent folder (its global AGENTS.md,
    # its skills), so both sit at the same place outside the repository in every run, and recordings of one setup get
    # the same system prompt.  After the run the project folder moves into the result folder and the agent copy is
    # deleted, so the next run starts from fresh folders at the same paths.
    works = [base / f"work{n}" for n in names]
    agent_dst = base / "pi-agent"
    for path in [*works, agent_dst]:
        if path.exists() or path.is_symlink():
            raise SystemExit(f"{path} exists (left by an earlier run?): move it away; every run starts from a fresh "
                             "folder at this path")
    for n, work in zip(names, works):
        if (res / f"work{n}").exists():
            raise SystemExit(f"{res / f'work{n}'} exists: every run starts from a fresh folder")
        if template:
            shutil.copytree(template, work, symlinks=True)
        else:
            work.mkdir(parents=True)
        (res / f"work{n}").symlink_to(work, target_is_directory=True)
    agent = pi_agent_dir(agent_dir, agent_dst, PORT + 1 if record else PORT, agent_full)

    def client(url, env):
        env = dict(env, PI_CODING_AGENT_DIR=str(agent))
        proxy = None
        if record:                                       # not a GPU process: SIGINT, then wait
            import socket
            plog = open(res / "record-proxy.log", "w", encoding="utf-8")
            proxy = subprocess.Popen([sys.executable, str(Path(__file__).resolve().parent / "record_proxy.py"),
                                      "--listen", str(PORT + 1), "--upstream", url, "--out", str(record)],
                                     stdout=plog, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     start_new_session=True)
            listening = False
            for _ in range(100):
                try:
                    socket.create_connection(("127.0.0.1", PORT + 1), timeout=1).close()
                    listening = True
                    break
                except OSError:
                    if proxy.poll() is not None:
                        break
                    time.sleep(0.1)
            if not listening:
                if proxy.poll() is None:
                    proxy.terminate()
                    proxy.wait(timeout=30)
                print(f"{name}: the recording proxy did not start (record-proxy.log)", file=sys.stderr)
                return 2
        smp = phase_probe.Sampler(url, str(res / "phases.jsonl"))
        smp.start()
        t0 = time.time()
        procs, files = [], []
        try:
            for n, work in zip(names, works):
                out = open(res / f"pi{n}.jsonl", "w", encoding="utf-8")
                err = open(res / f"pi{n}.err", "w", encoding="utf-8")
                files += [out, err]
                procs.append(subprocess.Popen(["pi", "--mode", "json", *pi_args, "-p", prompt], cwd=work, stdout=out,
                                              stderr=err, stdin=subprocess.DEVNULL, env=env, start_new_session=True))
            ended = [None] * len(procs)                    # minutes at which each agent ended on its own
            while time.time() - t0 < minutes * 60 and any(p.poll() is None for p in procs):
                for i, p in enumerate(procs):
                    if ended[i] is None and p.poll() is not None:
                        ended[i] = round((time.time() - t0) / 60, 2)
                time.sleep(1)
            for i, p in enumerate(procs):
                if ended[i] is None and p.poll() is not None:
                    ended[i] = round((time.time() - t0) / 60, 2)
        except KeyboardInterrupt:
            for p in procs:
                stop_group(p, name)
            smp.stop()
            raise Interrupted("interrupted; pi stopped, the server is stopped next")
        finally:
            for p in procs:
                stop_group(p, name)
            for f in files:
                f.close()
            if proxy is not None:
                import signal
                proxy.send_signal(signal.SIGINT)
                try:
                    proxy.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proxy.terminate()
                    proxy.wait(timeout=30)
        smp.stop()
        agents = [{"agent": n.lstrip("-") or "1", "pi_exit": p.returncode if ended[i] is not None else None,
                   "ended_on_its_own_min": ended[i]} for i, (n, p) in enumerate(zip(names, procs))]
        timed_out = all(a["ended_on_its_own_min"] is None for a in agents)
        (res / "pi-run.json").write_text(json.dumps({"minutes": round((time.time() - t0) / 60, 2), "agents": agents,
                                                     "time_limit_reached": timed_out,
                                                     "pi_exit": agents[0]["pi_exit"]}) + "\n")
        rcs = [a["pi_exit"] for a in agents if a["pi_exit"] not in (None, 0)]
        return rcs[0] if rcs else 0

    try:
        return served(name, cfg, res, sdma_on, client, root)
    finally:
        for n, work in zip(names, works):                # the project as pi left it, kept with the results
            link = res / f"work{n}"
            try:
                if link.is_symlink():
                    link.unlink()
                shutil.move(str(work), str(link))
            except OSError as e:
                print(f"{name}: could not move {work} to {link}: {e}; move it before the next run", file=sys.stderr)
        try:                                             # this run's own copy (settings, auth): not kept
            shutil.rmtree(agent)
        except OSError as e:
            print(f"{name}: could not delete the agent copy {agent}: {e}; delete it before the next run", file=sys.stderr)


def standard(name: str, cfg: Path, args: list, res: Path, sdma_on: bool = False) -> int:
    """`strata bench run` (docs/BENCHMARK_PROTOCOL.md) against a server this tool starts from the config and stops
    cooperatively; `--config` gives the report the config's cards and options."""
    env = run_env(sdma_on)
    msc.reset_ignored_signals()
    res.mkdir(parents=True, exist_ok=True)
    log = open(res.parent / f"{name}-server.log", "w", encoding="utf-8", errors="replace")
    srv = subprocess.Popen([python(), str(ROOT / "serve" / "server.py"), "--engine", "strata", "--config", str(cfg),
                            "--port", str(PORT)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)
    try:
        if not ready(srv):
            print(f"{name}: the server did not become ready", file=sys.stderr)
            return 2
        out = res / "run"                                # strata bench run wants a new folder
        return wait(subprocess.Popen([python(), str(ROOT / "strata.py"), "bench", "run", "--url", f"http://127.0.0.1:{PORT}",
                                      "--config", str(cfg), "--out", str(out), "--track", "custom",
                                      "--track-notes", name, *args], cwd=ROOT, env=env))
    finally:
        if msc.stop_cooperatively(srv) is None and srv.poll() is None:
            print(f"{name}: the server (pid {srv.pid}) did not stop; start nothing more", file=sys.stderr)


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


def probe_stalls(path: Path) -> list:
    """after_run.stalls over a system probe file; a file that is missing or cut short is no symptom."""
    samples = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                x = json.loads(line)
            except ValueError:
                continue
            if isinstance(x, dict) and "gpu" in x and "t" in x:
                samples.append(x)
    except OSError as e:
        print(f"stall check skipped: {e}", file=sys.stderr)
    return after_run.stalls(samples)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--bench", default="--runs 5 --long 64k,128k",
                    help="options of the benchmark tool (default for the quick check: %(default)s)")
    ap.add_argument("--pi-prompt", type=Path, help="--tool pi: a file with the prompt")
    ap.add_argument("--pi-record", type=Path, default=None, metavar="DIR",
                    help="--tool pi: record the session (mixed_split/tools/record_proxy.py) into DIR, for --tool replay; "
                         "it holds the prompts and tool output, so keep DIR outside the repository")
    ap.add_argument("--pi-template", type=Path, help="--tool pi: a folder copied as each run's fresh project folder")
    ap.add_argument("--pi-agent-dir", type=Path, default=Path.home() / ".pi" / "agent",
                    help="--tool pi: pi's agent folder to copy (models.json, settings.json, auth.json; default "
                         "%(default)s); its local baseUrl is pointed at this tool's server")
    ap.add_argument("--pi-agent-copy", choices=["minimal", "full"], default="minimal",
                    help="--tool pi: minimal (models.json, settings.json, auth.json) or full (the whole agent folder: "
                         "extensions, skills, the global AGENTS.md; run without --no-extensions)")
    ap.add_argument("--pi-minutes", type=float, default=15, help="--tool pi: stop pi after this many minutes")
    ap.add_argument("--pi-count", type=int, default=1,
                    help="--tool pi: this many pi agents at once against one server (each in its own project copy)")
    ap.add_argument("--pi-args", default="", help="--tool pi: more options for pi, e.g. '--thinking high'")
    ap.add_argument("--pi-work-base", type=Path, default=Path.home() / "tmp" / "strata-pi-work",
                    help="--tool pi: where the project folders are made (default %(default)s); never under a folder "
                         "with an AGENTS.md or CLAUDE.md, which pi would read as project instructions")
    ap.add_argument("--tool", choices=["quick", "standard", "session", "replay", "pi"], default="quick",
                    help="quick: tools/strata_bench.py; standard: strata bench run (docs/BENCHMARK_PROTOCOL.md); "
                         "session: the synthetic agent session (mixed_split/tools/agent_session.py run); "
                         "replay: a recorded session (mixed_split/tools/replay_session.py run; --bench \"RECORDING "
                         "[options]\")")
    ap.add_argument("--serve-from-checkout", action="store_true",
                    help="quick check and pi: start each run's server from its own CHECKOUT (serve/server.py or "
                         "terminal/serve/server.py) and measure it with this checkout's tools/strata_bench.py --url; "
                         "for comparing releases")
    ap.add_argument("--add", action="append", default=[], metavar="NAME:FLAG",
                    help="add a host option without a value to one run's config copy, e.g. 'x:--mmap-experts'")
    ap.add_argument("--sysprobe", action="store_true",
                    help="CPU, RAM per process and GPU power four times a second during each run "
                         "(mixed_split/tools/system_probe.py; OUT/system-NAME.jsonl)")
    ap.add_argument("--probe", action="store_true",
                    help="sample /proc/vmstat and the AMD driver's paused time once a second during each run "
                         "(mixed_split/tools/pause_probe.py; OUT/probe-NAME.jsonl)")
    ap.add_argument("--no-thp", default="", metavar="NAMES",
                    help="comma-separated runs whose server and engines start with transparent huge pages off "
                         "(prctl PR_SET_THP_DISABLE, inherited; no root needed)")
    ap.add_argument("--drop", action="append", default=[], metavar="NAME:FLAG",
                    help="leave a host option without a value out of one run's config copy, e.g. 'x:--mmap-experts'")
    ap.add_argument("--set", action="append", default=[], metavar="NAME:FLAG=VALUE",
                    help="set a host option in one run's config copy, e.g. 'x-16GB:--vram-reserve-mib=17000'")
    ap.add_argument("--front-env", action="append", default=[], metavar="NAME:KEY=VALUE",
                    help="an environment variable for one run's front stage only (a wrapper script as --front-exe), "
                         "e.g. 'x:STRATA_ARENA_PIN_GIB=1'")
    ap.add_argument("--dry-run", action="store_true", help="write the configs and print the plan; no runs")
    ap.add_argument("--sdma-on", default="", metavar="NAMES",
                    help="comma-separated runs with HSA_ENABLE_SDMA=1, against the first rule: only with --override")
    ap.add_argument("--override", help="--sdma-on: the Human User's instruction, quoted (written to OUT/override.txt)")
    ap.add_argument("runs", nargs="+", metavar="NAME=CHECKOUT:CONFIG")
    a = ap.parse_args(join_value_options(sys.argv[1:], ("--bench", "--pi-args")))
    if a.tool == "pi" and not (a.pi_prompt and a.pi_prompt.exists()):
        raise SystemExit("--tool pi needs --pi-prompt FILE")
    import signal
    signal.signal(signal.SIGINT, signal.default_int_handler)   # also when started detached (`&` ignores SIGINT)
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    args = shlex.split(a.bench) if (a.tool == "quick" or a.bench != ap.get_default("bench")) else []
    sets = {}
    for item in a.set:
        n, fv = item.split(":", 1)
        f, v = fv.split("=", 1)
        sets.setdefault(n, []).append((f, v))
    drops, adds = {}, {}
    for item in a.drop:
        n, f = item.split(":", 1)
        drops.setdefault(n, []).append(f)
    for item in a.add:
        n, f = item.split(":", 1)
        adds.setdefault(n, []).append(f)
    fenv = {}
    for item in a.front_env:
        n, kv = item.split(":", 1)
        k, v = kv.split("=", 1)
        fenv.setdefault(n, {})[k] = v
    no_thp = {x for x in a.no_thp.split(",") if x}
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
        plan.append((name, Path(checkout).resolve(), prepare(name, Path(checkout).resolve(), Path(src), a.out, name in on, sets.get(name), drops.get(name),
                                                                adds.get(name), fenv.get(name))))
    for name, checkout, cfg in plan:
        print(f"{name}: {cfg} from {checkout}")
    if a.dry_run:
        return 0
    rows = []

    def write_summary(running=None):
        md = ["| Run | Benchmark exit | Minutes | After-run check |", "|---|---:|---:|---|"]
        md += [f"| {n} | {rc} | {m:.1f} | {c} |" for n, rc, m, c in rows]
        if running:
            md.append(f"| {running} | running | | |")
        (a.out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")   # also a progress file
        return md

    for name, checkout, cfg in plan:
        write_summary(name)
        try:
            state = after_run.begin()
        except after_run.CheckError as e:
            print(f"{name}: the check before the run could not run: {e}; stopping (a tool error, not a symptom)")
            return 2
        # kept on disk, so an interrupted run's check can be finished even if this process is gone:
        #   python3 mixed_split/tools/after_run.py end --state OUT/state-NAME.json (report 0117)
        (a.out / f"state-{name}.json").write_text(json.dumps(state), encoding="utf-8")
        res = (a.out / "results" / name).resolve()
        fd = memfd_arena(cfg)                            # freed after the run: a private arena of the next run needs the RAM
        sysprobe = (subprocess.Popen([sys.executable, str(Path(__file__).resolve().parent / "system_probe.py"),
                                      "sample", "--out", str((a.out / f"system-{name}.jsonl").resolve()),
                                      "--root", str(os.getpid())]) if a.sysprobe else None)
        probe = (subprocess.Popen([sys.executable, str(Path(__file__).resolve().parent / "pause_probe.py"), "sample",
                                   "--out", str((a.out / f"probe-{name}.jsonl").resolve())]) if a.probe else None)
        thp_set(name in no_thp)
        t0 = time.time()
        interrupted = None
        try:
            rc = (pi_session(name, cfg, res, name in on, a.pi_prompt.read_text(encoding="utf-8"), a.pi_template,
                             a.pi_agent_dir, a.pi_minutes, shlex.split(a.pi_args),
                             checkout if a.serve_from_checkout else ROOT, a.pi_count,
                             a.pi_record.expanduser().resolve() if a.pi_record else None,
                             a.pi_work_base, a.pi_agent_copy == "full") if a.tool == "pi" else
                  standard(name, cfg, args, res, name in on) if a.tool == "standard" else
                  session(name, cfg, args, res, name in on) if a.tool == "session" else
                  replay(name, cfg, args, res, name in on) if a.tool == "replay" else
                  quick_served(name, cfg, args, res, name in on, checkout) if a.serve_from_checkout else
                  bench(cfg, args, res, name in on))
        except Interrupted as e:
            rc, interrupted = 130, str(e)
        except Exception as e:
            import traceback
            traceback.print_exc()
            rc, interrupted = 2, f"benchmark failed: {e}"
        finally:
            thp_set(False)
            if fd is not None:
                os.close(fd)
            if probe is not None:                        # not a GPU process: SIGTERM, then wait
                probe.terminate()
                probe.wait()
            if sysprobe is not None:                     # not a GPU process either
                sysprobe.terminate()
                sysprobe.wait()
        mins = (time.time() - t0) / 60
        try:
            found, kern = check_end(state)
        except after_run.CheckError as e:
            rows.append((name, rc, mins, f"check could not run: {e}"))
            print(f"{name}: the after-run check could not run twice; stopping (a tool error, not a symptom)")
            break
        if a.sysprobe:                                   # a stall leaves no kernel line (report 0168)
            found = found + probe_stalls(a.out / f"system-{name}.jsonl")
        (a.out / f"kernel-{name}.log").write_text("\n".join(kern) + ("\n" if kern else ""), encoding="utf-8")
        rows.append((name, rc, mins, "; ".join(found) or "normal"))
        print(f"{name}: exit {rc}, {mins:.1f} min, after-run check: {rows[-1][3]}")
        if found:
            print("ABNORMAL: no further GPU runs this turn")
            break
        if interrupted:
            print(f"{name}: {interrupted}; the after-run check ran; no further runs")
            rows[-1] = (name, rc, mins, rows[-1][3] + " (run interrupted)")
            break
    md = write_summary()
    (a.out / "finished").write_text(time.strftime("%Y-%m-%d %H:%M:%S") + "\n", encoding="utf-8")
    print("\n".join(md))
    if rows and rows[-1][3].startswith("check could not run"):
        return 2
    if rows and rows[-1][3] == "normal (run interrupted)":
        return 130                                       # stopped on request, checked, no symptom
    return 1 if rows and rows[-1][3] != "normal" else 0


if __name__ == "__main__":
    sys.exit(main())
